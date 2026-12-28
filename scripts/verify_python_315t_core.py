"""Validate the stdlib-only ``agnara`` core distribution in a clean-room 3.15t venv (P315-02)."""

from __future__ import annotations

import argparse
import email.parser
import json
import os
import platform
import re
import subprocess
import sys
import sysconfig
import tempfile
import tomllib
import zipfile
from pathlib import Path
from typing import Any

CORE_ONLY_PROBE = """
import importlib
import importlib.metadata
import json
import pathlib
import sys
import sysconfig

assert bool(sysconfig.get_config_var("Py_GIL_DISABLED"))
assert not sys._is_gil_enabled()

workspace = pathlib.Path(sys.argv[1]).resolve()
manifest = json.loads((workspace / "docs" / "public-api.json").read_text(encoding="utf-8"))

installed = sorted(
    f"{dist.metadata['Name']}=={dist.version}"
    for dist in importlib.metadata.distributions()
)
assert len(installed) == 1 and installed[0].startswith("agnara=="), installed

core_dist = next(
    item for item in manifest["distributions"] if item["distribution"] == "agnara"
)
modules = sorted(mod_entry["module"] for mod_entry in core_dist["modules"])
export_count = 0
for mod_entry in core_dist["modules"]:
    module_name = mod_entry["module"]
    mod = importlib.import_module(module_name)
    origin = pathlib.Path(mod.__file__).resolve()
    assert not origin.is_relative_to(workspace), f"imported from workspace checkout: {origin}"
    for export in mod_entry["exports"]:
        assert hasattr(mod, export["name"]), (
            f"missing governed export {module_name}.{export['name']}"
        )
        export_count += 1

assert not sys._is_gil_enabled()
print(
    json.dumps(
        {
            "installed_before_test_tooling": installed,
            "verified_modules": modules,
            "verified_export_count": export_count,
            "gil_enabled_after_core_imports": sys._is_gil_enabled(),
        }
    )
)
"""

PYTEST_PACKAGES = ("pytest", "iniconfig", "packaging", "pluggy", "pygments")
WINDOWS_PYTEST_PACKAGES = ("colorama",)


def normalize(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def venv_python(venv_dir: Path) -> Path:
    if os.name == "nt":
        return venv_dir / "Scripts" / "python.exe"
    return venv_dir / "bin" / "python"


def wheel_requires_dist(wheel_path: Path) -> list[str]:
    with zipfile.ZipFile(wheel_path) as archive:
        metadata_name = next(
            name for name in archive.namelist() if name.endswith(".dist-info/METADATA")
        )
        raw = archive.read(metadata_name).decode("utf-8")
    parsed = email.parser.Parser().parsestr(raw)
    return list(parsed.get_all("Requires-Dist") or [])


def locked_test_tooling(lockfile: Path) -> list[str]:
    lock = tomllib.loads(lockfile.read_text(encoding="utf-8"))
    versions = {normalize(pkg["name"]): pkg["version"] for pkg in lock["package"]}
    wanted = list(PYTEST_PACKAGES)
    if sys.platform == "win32":
        wanted.extend(WINDOWS_PYTEST_PACKAGES)
    return [f"{name}=={versions[name]}" for name in wanted]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--workspace", type=Path, default=Path("."))
    args = parser.parse_args()

    if (
        platform.python_implementation() != "CPython"
        or sys.version_info[:2] != (3, 15)
        or sys.version_info.releaselevel != "final"
        or not sysconfig.get_config_var("Py_GIL_DISABLED")
        or sys._is_gil_enabled()
    ):
        parser.error("a final free-threaded CPython 3.15 build with the GIL disabled is required")

    workspace = args.workspace.resolve()
    lockfile = workspace / "uv.lock"
    tooling_pins = locked_test_tooling(lockfile)

    with tempfile.TemporaryDirectory(prefix="agnara-315t-core-") as tmp:
        tmp_root = Path(tmp)
        wheel_dir = tmp_root / "wheels"
        clean_venv = tmp_root / "venv"
        cache_dir = tmp_root / "uv-cache"

        subprocess.run(
            [
                "uv",
                "build",
                "--python",
                sys.executable,
                "--package",
                "agnara",
                "--wheel",
                "--out-dir",
                str(wheel_dir),
            ],
            cwd=workspace,
            check=True,
        )
        wheels = sorted(wheel_dir.glob("agnara-*.whl"))
        if len(wheels) != 1:
            raise RuntimeError(f"expected exactly one agnara wheel, found {wheels}")
        core_wheel = wheels[0]
        requires_dist = wheel_requires_dist(core_wheel)
        if requires_dist:
            raise RuntimeError(
                f"agnara core wheel declared third-party dependencies: {requires_dist}"
            )

        subprocess.run(
            ["uv", "venv", "--python", sys.executable, str(clean_venv)],
            check=True,
        )
        clean_py = venv_python(clean_venv)

        subprocess.run(
            [
                "uv",
                "pip",
                "install",
                "--python",
                str(clean_py),
                "--no-index",
                "--no-deps",
                "--find-links",
                str(wheel_dir),
                str(core_wheel),
            ],
            check=True,
        )

        probe_completed = subprocess.run(
            [str(clean_py), "-I", "-X", "gil=0", "-c", CORE_ONLY_PROBE, str(workspace)],
            check=False,
            capture_output=True,
            encoding="utf-8",
            timeout=60,
        )
        if probe_completed.returncode != 0:
            print(probe_completed.stdout)
            print(probe_completed.stderr, file=sys.stderr)
            return probe_completed.returncode
        core_probe: dict[str, Any] = json.loads(probe_completed.stdout.splitlines()[-1])

        subprocess.run(
            [
                "uv",
                "pip",
                "install",
                "--cache-dir",
                str(cache_dir),
                "--no-deps",
                "--python",
                str(clean_py),
                *tooling_pins,
            ],
            check=True,
        )

        clean_env = {
            key: value
            for key, value in os.environ.items()
            if key not in {"PYTHONPATH", "VIRTUAL_ENV"}
        }
        clean_env["AGNARA_REQUIRE_GIL_DISABLED"] = "1"

        pytest_targets = [
            "tests/unit",
            "tests/architecture/test_agent_attribution.py",
            "tests/architecture/test_ci_workflow.py",
            "tests/architecture/test_current_documentation.py",
            "tests/architecture/test_decision_record_numbering.py",
            "tests/architecture/test_embedding_contract.py",
            "tests/architecture/test_introspection_contract.py",
            "tests/architecture/test_introspection_metadata.py",
            "tests/architecture/test_nested_invocation_contract.py",
            "tests/architecture/test_package_boundaries.py",
            "tests/architecture/test_repository_encoding.py",
            "tests/architecture/test_streaming_boundaries.py",
        ]
        suite = subprocess.run(
            [
                str(clean_py),
                "-X",
                "gil=0",
                "-m",
                "pytest",
                "-q",
                *pytest_targets,
            ],
            cwd=workspace,
            env=clean_env,
            check=False,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=300,
        )
        summary_line = (
            suite.stdout.strip().splitlines()[-1] if suite.stdout.strip() else "no pytest output"
        )
        report = {
            "platform": platform.platform(),
            "machine": platform.machine(),
            "python": sys.version,
            "abi": sysconfig.get_config_var("SOABI") or sysconfig.get_config_var("EXT_SUFFIX"),
            "py_gil_disabled": bool(sysconfig.get_config_var("Py_GIL_DISABLED")),
            "gil_enabled_before": False,
            "gil_enabled_after": sys._is_gil_enabled(),
            "core_wheel": core_wheel.name,
            "core_requires_dist": requires_dist,
            "clean_room_core_probe": core_probe,
            "accounted_test_tooling": tooling_pins,
            "pytest_targets": pytest_targets,
            "pytest_exit_code": suite.returncode,
            "pytest_summary": summary_line,
        }
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(
            json.dumps(report, indent=2) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        print(suite.stdout, end="")
        if suite.stderr:
            print(suite.stderr, file=sys.stderr, end="")
        print(f"Recorded P315-02 core validation -> {args.output} (rc={suite.returncode})")
        return suite.returncode


if __name__ == "__main__":
    raise SystemExit(main())
