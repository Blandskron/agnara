"""Record the installed dependency matrix from an isolated CI workspace."""

from __future__ import annotations

import argparse
import json
import platform
import re
import sqlite3
import subprocess
import sys
import sysconfig
from collections import defaultdict
from importlib.metadata import Distribution, distributions, packages_distributions
from pathlib import Path

MODULES = {
    "google-api-core": "google.api_core",
    "google-auth": "google.auth",
    "googleapis-common-protos": "google.rpc.status_pb2",
    "opentelemetry-api": "opentelemetry.trace",
    "opentelemetry-sdk": "opentelemetry.sdk.trace",
    "opentelemetry-semantic-conventions": "opentelemetry.semconv",
    "protobuf": "google.protobuf",
    "pywin32": "win32api",
    "pyyaml": "yaml",
}
SOURCE_BUILD = re.compile(r"^\s*Built\s+([\w.-]+)==([^\s]+)\s*$", re.MULTILINE)
IMPORT_PROBE = """
import importlib
import json
import sys

assert sys._is_gil_enabled()
module = importlib.import_module(sys.argv[1])
assert sys._is_gil_enabled()
print(json.dumps(getattr(module, "__file__", None)))
"""


def normalize(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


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


def probe_import(distribution: Distribution, target: str, *, editable: bool) -> dict[str, str]:
    result = subprocess.run(
        [sys.executable, "-I", "-c", IMPORT_PROBE, target],
        check=False,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=45,
    )
    if result.returncode != 0:
        return {"module": target, "result": "FAIL", "detail": result.stderr.strip()}

    origin = json.loads(result.stdout.splitlines()[-1])
    if origin is None:
        return {"module": target, "result": "NAMESPACE ONLY"}
    if not editable:
        resolved_origin = Path(origin).resolve()
        owns_origin = any(
            Path(distribution.locate_file(entry)).resolve() == resolved_origin
            for entry in distribution.files or ()
            if entry.name == resolved_origin.name
        )
        if not owns_origin:
            # Multiple distributions can provide the same import path.
            return {"module": target, "result": "SHADOWED", "detail": str(origin)}
    return {"module": target, "result": "PASS"}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sync_log", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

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
        for name, version in SOURCE_BUILD.findall(args.sync_log.read_text(encoding="utf-8"))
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
            probe_import(distribution, target, editable=editable)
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
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Recorded {len(rows)} installed distributions; failed imports: {failures}")
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
