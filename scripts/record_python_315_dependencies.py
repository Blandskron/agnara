"""Record the installed dependency matrix from an isolated CI workspace."""

from __future__ import annotations

import argparse
import ast
import json
import os
import platform
import re
import sqlite3
import subprocess
import sys
import sysconfig
import tempfile
import tomllib
from collections import defaultdict
from importlib.metadata import Distribution, distributions, packages_distributions
from pathlib import Path
from typing import Any

MODULES = {
    "a2a-sdk": "a2a",
    "google-api-core": "google.api_core",
    "google-auth": "google.auth",
    "googleapis-common-protos": "google.rpc.status_pb2",
    "json-rpc": "jsonrpc",
    "markdown-it-py": "markdown_it",
    "opentelemetry-api": "opentelemetry.trace",
    "opentelemetry-sdk": "opentelemetry.sdk.trace",
    "opentelemetry-semantic-conventions": "opentelemetry.semconv",
    "protobuf": "google.protobuf",
    "pyjwt": "jwt",
    "pywin32": "win32api",
    "pyyaml": "yaml",
    "rpds-py": "rpds",
}
NATIVE_PROBES = {
    "cffi": "_cffi_backend",
    "cryptography": "cryptography.hazmat.bindings._rust",
    "protobuf": "google.protobuf.descriptor",
}
EXCLUDED_TARGETS = frozenset({"httpx2-jsfetch"})
SOURCE_BUILD = re.compile(r"^\s*Built\s+([\w.-]+)==([^\s]+)\s*$", re.MULTILINE)
CONVENTIONAL_IMPORT_PROBE = """
import importlib
import json
import sys

assert sys._is_gil_enabled()
module = importlib.import_module(sys.argv[1])
assert sys._is_gil_enabled()
print(json.dumps(getattr(module, "__file__", None)))
"""
FREE_THREADED_IMPORT_PROBE = """
import importlib
import json
import sys

assert not sys._is_gil_enabled()
module = importlib.import_module(sys.argv[1])
if sys.argv[2]:
    importlib.import_module(sys.argv[2])
libyaml = None
if sys.argv[1] == "yaml":
    libyaml = bool(getattr(module, "__with_libyaml__", False))
print(
    json.dumps(
        {
            "origin": getattr(module, "__file__", None),
            "gil_enabled_after_import": sys._is_gil_enabled(),
            "libyaml": libyaml,
        }
    )
)
"""


def normalize(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def venv_executable(venv_dir: Path) -> Path:
    if os.name == "nt":
        return venv_dir / "Scripts" / "python.exe"
    return venv_dir / "bin" / "python"


def module_names() -> dict[str, list[str]]:
    names: dict[str, list[str]] = defaultdict(list)
    for module, projects in packages_distributions().items():
        for project in projects:
            names[normalize(project)].append(module)
    return names


def import_target(name: str, modules: dict[str, list[str]]) -> str | None:
    if name in MODULES:
        return MODULES[name]
    nominal = name.replace("-", "_")
    if name == "agnara" or name.startswith("agnara-"):
        return nominal
    targets = sorted(modules.get(name, ()))
    if nominal in targets:
        return nominal
    return targets[0] if targets else None


def nominal_import_target(name: str) -> str:
    return MODULES.get(name, name.replace("-", "_"))


def verify_origin(distribution: Distribution, origin: str | None, *, editable: bool) -> str | None:
    if origin is None:
        return "NAMESPACE ONLY"
    if not editable:
        resolved_origin = Path(origin).resolve()
        owns_origin = any(
            Path(distribution.locate_file(entry)).resolve() == resolved_origin
            for entry in distribution.files or ()
            if entry.name == resolved_origin.name
        )
        if not owns_origin:
            return "SHADOWED"
    return None


def probe_conventional_import(
    distribution: Distribution,
    target: str,
    *,
    editable: bool,
) -> dict[str, str]:
    result = subprocess.run(
        [sys.executable, "-I", "-c", CONVENTIONAL_IMPORT_PROBE, target],
        check=False,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=45,
    )
    if result.returncode != 0:
        return {"module": target, "result": "FAIL", "detail": result.stderr.strip()}

    origin = json.loads(result.stdout.splitlines()[-1])
    special = verify_origin(distribution, origin, editable=editable)
    if special == "NAMESPACE ONLY":
        return {"module": target, "result": "NAMESPACE ONLY"}
    if special == "SHADOWED":
        return {"module": target, "result": "SHADOWED", "detail": str(origin)}
    return {"module": target, "result": "PASS"}


def probe_free_threaded_import(
    distribution: Distribution,
    name: str,
    target: str,
    *,
    editable: bool,
) -> dict[str, Any]:
    extra = NATIVE_PROBES.get(name, "")
    result = subprocess.run(
        [sys.executable, "-I", "-c", FREE_THREADED_IMPORT_PROBE, target, extra],
        check=False,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=45,
    )
    if result.returncode != 0:
        return {
            "module": target,
            "native_probe": extra or None,
            "result": "FAIL",
            "gil_enabled_after_import": None,
            "detail": result.stderr.strip(),
        }

    payload = json.loads(result.stdout.splitlines()[-1])
    origin = payload["origin"]
    gil_after = bool(payload["gil_enabled_after_import"])
    special = verify_origin(distribution, origin, editable=editable)
    outcome = "GIL RE-ENABLED" if gil_after else (special or "PASS")
    record: dict[str, Any] = {
        "module": target,
        "result": outcome,
        "gil_enabled_after_import": gil_after,
    }
    if extra:
        record["native_probe"] = extra
    if payload["libyaml"] is not None:
        record["libyaml"] = payload["libyaml"]
    if special == "SHADOWED":
        record["detail"] = str(origin)
    if result.stderr.strip():
        record["warnings"] = result.stderr.strip()
    return record


def evaluate_marker(marker: str) -> bool:
    environment = {
        "sys_platform": sys.platform,
        "platform_machine": platform.machine(),
        "implementation_name": sys.implementation.name,
        "platform_python_implementation": platform.python_implementation(),
        "python_full_version": platform.python_version(),
    }
    tree = ast.parse(marker, mode="eval")

    def _eval(node: ast.AST) -> Any:
        if isinstance(node, ast.Expression):
            return _eval(node.body)
        if isinstance(node, ast.BoolOp):
            values = [_eval(item) for item in node.values]
            return all(values) if isinstance(node.op, ast.And) else any(values)
        if isinstance(node, ast.Compare):
            left = _eval(node.left)
            for op, comparator in zip(node.ops, node.comparators, strict=True):
                right = _eval(comparator)
                matched = (
                    (left == right)
                    if isinstance(op, ast.Eq)
                    else (left != right)
                    if isinstance(op, ast.NotEq)
                    else (left < right)
                    if isinstance(op, ast.Lt)
                    else (left <= right)
                    if isinstance(op, ast.LtE)
                    else (left > right)
                    if isinstance(op, ast.Gt)
                    else (left >= right)
                    if isinstance(op, ast.GtE)
                    else False
                )
                if not matched:
                    return False
                left = right
            return True
        if isinstance(node, ast.Name):
            return environment[node.id]
        if isinstance(node, ast.Constant):
            return node.value
        raise ValueError(f"Unsupported marker expression: {marker}")

    return bool(_eval(tree))


def active_lock_graph(
    lock_packages: dict[str, dict[str, Any]],
    pyproject: dict[str, Any],
) -> tuple[list[str], dict[str, list[str]]]:
    raw_roots = pyproject.get("dependency-groups", {}).get("dev", [])
    roots = [
        normalize(re.split(r"[><=!~\[\s]", requirement, maxsplit=1)[0]) for requirement in raw_roots
    ]
    active: set[str] = set()
    active_deps: dict[str, list[str]] = {}
    queue = [root for root in roots if root in lock_packages]
    while queue:
        current = queue.pop(0)
        if current in active:
            continue
        active.add(current)
        deps: list[str] = []
        for dep in lock_packages[current].get("dependencies", []):
            dep_name = normalize(dep["name"])
            if dep_name in EXCLUDED_TARGETS or dep_name not in lock_packages:
                continue
            if "marker" in dep and not evaluate_marker(dep["marker"]):
                continue
            deps.append(dep_name)
            if dep_name not in active:
                queue.append(dep_name)
        active_deps[current] = sorted(set(deps))

    # Topological install order: dependencies before dependents.
    remaining = set(active)
    ordered: list[str] = []
    while remaining:
        ready = sorted(
            pkg for pkg in remaining if all(dep not in remaining for dep in active_deps[pkg])
        )
        if not ready:
            ready = [min(remaining)]
        for pkg in ready:
            ordered.append(pkg)
            remaining.remove(pkg)
    return ordered, active_deps


def summarize_failure(output: str) -> str:
    lines = [line.strip() for line in output.splitlines() if line.strip()]
    if not lines:
        return "installer exited non-zero"
    salient = [
        line
        for line in lines
        if any(
            token in line.lower()
            for token in (
                "error:",
                "could not find",
                "openssl",
                "no solution found",
                "because ",
                "failed to build",
            )
        )
    ]
    selected = salient[-6:] + [line for line in lines[-4:] if line not in salient[-6:]]
    return " | ".join(selected)


def populate_fallback_venv(
    fallback_venv: Path,
    ordered_active: list[str],
    active_deps: dict[str, list[str]],
    lock_packages: dict[str, dict[str, Any]],
) -> tuple[Path, set[tuple[str, str]], dict[str, dict[str, Any]]]:
    subprocess.run(
        ["uv", "venv", "--python", sys.executable, str(fallback_venv)],
        check=True,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
    )
    target_python = venv_executable(fallback_venv)
    cache_dir = fallback_venv.parent / f"{fallback_venv.name}-uv-cache"
    source_builds: set[tuple[str, str]] = set()
    blocked: dict[str, dict[str, Any]] = {}

    for name in ordered_active:
        entry = lock_packages[name]
        version = entry["version"]
        missing_deps = [dep for dep in active_deps[name] if dep in blocked]
        if missing_deps:
            blocked[name] = {
                "artifact": "DEPENDENCY BLOCKED",
                "blocked_by": missing_deps,
                "detail": f"blocked by {', '.join(missing_deps)}",
            }
            continue

        editable_path = entry.get("source", {}).get("editable")
        if editable_path:
            cmd = [
                "uv",
                "pip",
                "install",
                "--cache-dir",
                str(cache_dir),
                "--no-deps",
                "--python",
                str(target_python),
                "-e",
                str(editable_path),
            ]
        else:
            cmd = [
                "uv",
                "pip",
                "install",
                "--cache-dir",
                str(cache_dir),
                "--verbose",
                "--no-deps",
                "--python",
                str(target_python),
                f"{name}=={version}",
            ]
        completed = subprocess.run(
            cmd,
            check=False,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=600,
        )
        combined = f"{completed.stdout}\n{completed.stderr}"
        if completed.returncode != 0:
            lowered = combined.lower()
            no_artifact = (
                "no wheels with a matching" in lowered
                or "has no wheels" in lowered
                or "no solution found" in lowered
            )
            blocked[name] = {
                "artifact": "NO ARTIFACT" if no_artifact else "BUILD FAIL",
                "detail": summarize_failure(combined),
            }
            continue

        for built_name, built_version in SOURCE_BUILD.findall(combined):
            source_builds.add((normalize(built_name), built_version))

    return target_python, source_builds, blocked


def inspect_installed_free_threaded(source_builds_path: Path, output_path: Path) -> int:
    raw_builds = json.loads(source_builds_path.read_text(encoding="utf-8"))
    source_builds = {(item[0], item[1]) for item in raw_builds}
    modules = module_names()
    installed_rows: dict[str, dict[str, Any]] = {}
    for distribution in sorted(distributions(), key=lambda item: normalize(item.name)):
        name = normalize(distribution.name)
        version = distribution.version
        target = import_target(name, modules)
        direct_url = json.loads(distribution.read_text("direct_url.json") or "{}")
        editable = direct_url.get("dir_info", {}).get("editable", False)
        artifact = "EDITABLE" if editable else "WHEEL"
        if (name, version) in source_builds:
            artifact = "SDIST BUILD"
        wheel_tags = [
            line.removeprefix("Tag: ")
            for line in (distribution.read_text("WHEEL") or "").splitlines()
            if line.startswith("Tag: ")
        ]
        imported = (
            probe_free_threaded_import(distribution, name, target, editable=editable)
            if target
            else {"result": "NO MODULE", "gil_enabled_after_import": False}
        )
        installed_rows[name] = {
            "name": name,
            "version": version,
            "artifact": artifact,
            "wheel_tags": wheel_tags,
            "import": imported,
        }
    output_path.write_text(
        json.dumps(installed_rows, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return 0


def run_conventional(sync_log: Path, output: Path, parser: argparse.ArgumentParser) -> int:
    if (
        platform.python_implementation() != "CPython"
        or sys.version_info[:2] != (3, 15)
        or sys.version_info.releaselevel != "final"
        or sysconfig.get_config_var("Py_GIL_DISABLED")
        or not sys._is_gil_enabled()
    ):
        parser.error("a final conventional CPython 3.15 build is required")

    source_builds = {
        (normalize(name), version)
        for name, version in SOURCE_BUILD.findall(sync_log.read_text(encoding="utf-8"))
    }
    modules = module_names()
    rows = []
    failures = []
    for distribution in sorted(distributions(), key=lambda item: normalize(item.name)):
        name = normalize(distribution.name)
        version = distribution.version
        target = import_target(name, modules)
        direct_url = json.loads(distribution.read_text("direct_url.json") or "{}")
        editable = direct_url.get("dir_info", {}).get("editable", False)
        artifact = "EDITABLE" if editable else "WHEEL"
        if (name, version) in source_builds:
            artifact = "SDIST BUILD"
        wheel_tags = [
            line.removeprefix("Tag: ")
            for line in (distribution.read_text("WHEEL") or "").splitlines()
            if line.startswith("Tag: ")
        ]
        imported = (
            probe_conventional_import(distribution, target, editable=editable)
            if target
            else {"result": "NO MODULE"}
        )
        if imported["result"] == "FAIL":
            failures.append(name)
        rows.append(
            {
                "name": name,
                "version": version,
                "artifact": artifact,
                "wheel_tags": wheel_tags,
                "import": imported,
            }
        )

    report = {
        "platform": platform.platform(),
        "machine": platform.machine(),
        "python": sys.version,
        "abi": sysconfig.get_config_var("SOABI") or sysconfig.get_config_var("EXT_SUFFIX"),
        "gil_enabled": sys._is_gil_enabled(),
        "sqlite": sqlite3.sqlite_version,
        "dependencies": rows,
    }
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"Recorded {len(rows)} installed distributions; failed imports: {failures}")
    return int(bool(failures))


def run_freethreaded(args: argparse.Namespace, parser: argparse.ArgumentParser) -> int:
    if (
        platform.python_implementation() != "CPython"
        or sys.version_info[:2] != (3, 15)
        or sys.version_info.releaselevel != "final"
        or not sysconfig.get_config_var("Py_GIL_DISABLED")
        or sys._is_gil_enabled()
    ):
        parser.error("a final free-threaded CPython 3.15 build with the GIL disabled is required")

    lock_data = tomllib.loads(args.lockfile.read_text(encoding="utf-8"))
    pyproject_data = tomllib.loads(args.pyproject.read_text(encoding="utf-8"))
    lock_packages = {
        normalize(pkg["name"]): pkg
        for pkg in lock_data["package"]
        if normalize(pkg["name"]) not in EXCLUDED_TARGETS
    }
    ordered_active, active_deps = active_lock_graph(lock_packages, pyproject_data)
    active_set = set(ordered_active)

    sync_text = args.sync_log.read_text(encoding="utf-8") if args.sync_log.exists() else ""
    blocked_entries: dict[str, dict[str, Any]] = {}
    if args.sync_exit_code == 0:
        target_python = (
            Path(sys.executable)
            if sys.prefix != sys.base_prefix
            else venv_executable(Path(".venv"))
        )
        source_builds = {
            (normalize(name), version) for name, version in SOURCE_BUILD.findall(sync_text)
        }
        locked_sync: dict[str, Any] = {"result": "PASS", "exit_code": 0}
    else:
        if args.fallback_venv is None:
            parser.error("--fallback-venv is required when --sync-exit-code is non-zero")
        locked_sync = {
            "result": "BLOCKED",
            "exit_code": args.sync_exit_code,
            "detail": summarize_failure(sync_text),
        }
        target_python, source_builds, blocked_entries = populate_fallback_venv(
            args.fallback_venv,
            ordered_active,
            active_deps,
            lock_packages,
        )

    if args.active_python_out is not None:
        # Preserve venv symlink paths on POSIX so Python locates pyvenv.cfg.
        args.active_python_out.write_text(
            os.path.abspath(target_python) + "\n",
            encoding="utf-8",
            newline="\n",
        )

    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_root = Path(tmp_dir)
        builds_json = tmp_root / "source_builds.json"
        installed_json = tmp_root / "installed.json"
        builds_json.write_text(
            json.dumps(sorted(source_builds)) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        subprocess.run(
            [
                str(target_python),
                str(Path(__file__).resolve()),
                "--probe-installed-json",
                str(installed_json),
                "--source-builds-json",
                str(builds_json),
            ],
            check=True,
        )
        installed_map: dict[str, dict[str, Any]] = json.loads(
            installed_json.read_text(encoding="utf-8")
        )

    rows: list[dict[str, Any]] = []
    unexpected_failures: list[str] = []
    gil_reenabled: list[str] = []
    passed_gil_disabled = 0
    platform_excluded = 0

    for name in sorted(lock_packages):
        version = lock_packages[name]["version"]
        if name not in active_set:
            platform_excluded += 1
            rows.append(
                {
                    "name": name,
                    "version": version,
                    "resolution": "PLATFORM EXCLUDED",
                    "artifact": "PLATFORM EXCLUDED",
                    "wheel_tags": [],
                    "import": {
                        "module": nominal_import_target(name),
                        "result": "PLATFORM EXCLUDED",
                        "gil_enabled_after_import": None,
                    },
                }
            )
            continue

        if name in blocked_entries:
            info = blocked_entries[name]
            row: dict[str, Any] = {
                "name": name,
                "version": version,
                "resolution": "BLOCKED",
                "artifact": info["artifact"],
                "wheel_tags": [],
                "import": {
                    "module": nominal_import_target(name),
                    "result": "BLOCKED",
                    "gil_enabled_after_import": None,
                    "detail": info["detail"],
                },
            }
            if "blocked_by" in info:
                row["blocked_by"] = info["blocked_by"]
            rows.append(row)
            continue

        installed = installed_map.get(name)
        if installed is None:
            unexpected_failures.append(name)
            rows.append(
                {
                    "name": name,
                    "version": version,
                    "resolution": "MISSING",
                    "artifact": "MISSING",
                    "wheel_tags": [],
                    "import": {
                        "module": nominal_import_target(name),
                        "result": "FAIL",
                        "gil_enabled_after_import": None,
                        "detail": "distribution missing after install",
                    },
                }
            )
            continue

        resolution = "LOCKED" if args.sync_exit_code == 0 else "LOCKED PIN (ISOLATED)"
        imp = installed["import"]
        if imp["result"] == "FAIL":
            unexpected_failures.append(name)
        elif imp["result"] == "GIL RE-ENABLED":
            gil_reenabled.append(name)
        else:
            passed_gil_disabled += 1
        rows.append(
            {
                "name": name,
                "version": installed["version"],
                "resolution": resolution,
                "artifact": installed["artifact"],
                "wheel_tags": installed["wheel_tags"],
                "import": imp,
            }
        )

    report = {
        "platform": platform.platform(),
        "machine": platform.machine(),
        "python": sys.version,
        "abi": sysconfig.get_config_var("SOABI") or sysconfig.get_config_var("EXT_SUFFIX"),
        "py_gil_disabled": bool(sysconfig.get_config_var("Py_GIL_DISABLED")),
        "gil_enabled": sys._is_gil_enabled(),
        "sqlite": sqlite3.sqlite_version,
        "locked_sync": locked_sync,
        "summary": {
            "total_matrix_rows": len(rows),
            "platform_active": len(active_set),
            "platform_excluded": platform_excluded,
            "installed": len(installed_map),
            "passed_gil_disabled": passed_gil_disabled,
            "gil_reenabled": gil_reenabled,
            "blocked": sorted(blocked_entries),
            "unexpected_import_failures": unexpected_failures,
        },
        "dependencies": rows,
    }
    args.output.write_text(
        json.dumps(report, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(
        f"Recorded {len(rows)} free-threaded rows "
        f"(active={len(active_set)}, passed_gil_disabled={passed_gil_disabled}, "
        f"gil_reenabled={gil_reenabled}, blocked={sorted(blocked_entries)}, "
        f"unexpected_failures={unexpected_failures})"
    )
    return int(bool(unexpected_failures))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sync_log", nargs="?", type=Path)
    parser.add_argument("output", nargs="?", type=Path)
    parser.add_argument(
        "--mode",
        choices=("conventional", "freethreaded"),
        default="conventional",
    )
    parser.add_argument("--sync-exit-code", type=int, default=0)
    parser.add_argument("--lockfile", type=Path, default=Path("uv.lock"))
    parser.add_argument("--pyproject", type=Path, default=Path("pyproject.toml"))
    parser.add_argument("--fallback-venv", type=Path, default=None)
    parser.add_argument("--active-python-out", type=Path, default=None)
    parser.add_argument("--probe-installed-json", type=Path, default=None)
    parser.add_argument("--source-builds-json", type=Path, default=None)
    args = parser.parse_args()

    if args.probe_installed_json is not None:
        if args.source_builds_json is None:
            parser.error("--source-builds-json is required with --probe-installed-json")
        return inspect_installed_free_threaded(args.source_builds_json, args.probe_installed_json)

    if args.sync_log is None or args.output is None:
        parser.error("sync_log and output are required")

    if args.mode == "conventional":
        return run_conventional(args.sync_log, args.output, parser)
    return run_freethreaded(args, parser)


if __name__ == "__main__":
    raise SystemExit(main())
