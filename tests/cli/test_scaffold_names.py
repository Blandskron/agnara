"""Names must survive every format the generator writes them into."""

from __future__ import annotations

import tomllib
from pathlib import Path

import pytest

from agnara_cli import EXIT_FAILED, EXIT_OK, main

INVALID_NAMES = ["café", "ñandu", "東京", "_demo", "_9", "__debug__", "class", "con", "lpt9"]


@pytest.mark.parametrize("flags", [(), ("--dry-run", "--json")])
@pytest.mark.parametrize("name", [*INVALID_NAMES, "agnara", "demo_"])
def test_rejects_invalid_project_before_creating_a_directory(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], name: str, flags: tuple[str, ...]
) -> None:
    args = ["project", "create", name, "--directory", str(tmp_path), *flags]
    assert main(args) == EXIT_FAILED
    output = capsys.readouterr()
    assert output.out == ""
    assert "invalid project name" in output.err
    assert "order_service" in output.err
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("flags", [(), ("--dry-run", "--json")])
@pytest.mark.parametrize("name", [*INVALID_NAMES, "register"])
def test_rejects_invalid_app_before_editing_the_project(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], name: str, flags: tuple[str, ...]
) -> None:
    source = tmp_path / "agnara.toml"
    original = b"# Store\r\n[project]\r\nname = 'store'\r\n"
    source.write_bytes(original)
    args = ["app", "create", name, "--project", str(tmp_path), *flags]
    assert main(args) == EXIT_FAILED
    output = capsys.readouterr()
    assert output.out == ""
    assert "invalid app name" in output.err
    assert "order_service" in output.err
    assert list(tmp_path.iterdir()) == [source]
    assert source.read_bytes() == original
    assert main(["apps", "--project", str(tmp_path), "--json"]) == EXIT_OK


@pytest.mark.parametrize(("project", "app"), [("a", "class_"), ("order_service", "items_2")])
def test_valid_names_are_preserved_in_generated_files(
    tmp_path: Path, project: str, app: str
) -> None:
    root = tmp_path / project
    assert main(["project", "create", project, "--directory", str(tmp_path)]) == EXIT_OK
    assert main(["app", "create", app, "--project", str(root)]) == EXIT_OK
    assert main(["apps", "--project", str(root), "--json"]) == EXIT_OK
    metadata = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    assert metadata["project"]["name"] == project
    manifest = tomllib.loads((root / "agnara.toml").read_text(encoding="utf-8"))
    assert manifest["apps"][app]["module"] == f"{project}.apps.{app}"
    for path in (root / "src").rglob("*.py"):
        compile(path.read_bytes(), path, "exec")
