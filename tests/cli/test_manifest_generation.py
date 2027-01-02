"""Scaffolding validates the exact manifest it plans to write."""

from __future__ import annotations

from pathlib import Path

import pytest

from agnara_cli import EXIT_FAILED, _templates, main
from agnara_cli._manifest import MANIFEST_FILENAME, load_manifest

MODES = [(), ("--dry-run", "--json"), ("--overwrite",)]


@pytest.mark.parametrize("flags", MODES)
@pytest.mark.parametrize(
    ("text", "reason"),
    [
        (
            "[project]\nname = 'store'\n[apps.old]\n"
            "module = 'store.apps.billing'\npath = 'src/store/apps/old'",
            "apps.billing.module",
        ),
        (
            "[project]\nname = 'store'\n[apps.old]\n"
            "module = 'store.apps.old'\npath = 'src/store/apps/billing'",
            "apps.billing.path",
        ),
        ("apps = {}\n[project]\nname = 'store'", "is not valid TOML"),
    ],
)
def test_invalid_app_append_leaves_the_project_untouched(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    flags: tuple[str, ...],
    text: str,
    reason: str,
) -> None:
    source = tmp_path / MANIFEST_FILENAME
    original = b"# Keep this comment\r\n" + text.replace("\n", "\r\n").encode()
    source.write_bytes(original)
    assert load_manifest(source).name == "store"

    assert main(["app", "create", "billing", "--project", str(tmp_path), *flags]) == EXIT_FAILED

    output = capsys.readouterr()
    assert output.out == ""
    assert reason in output.err
    assert source.read_bytes() == original
    assert list(tmp_path.iterdir()) == [source]


@pytest.mark.parametrize("flags", MODES)
def test_invalid_project_template_is_refused_before_writing(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    flags: tuple[str, ...],
) -> None:
    monkeypatch.setattr(_templates, "_manifest", lambda name: "[project]\n")
    root = tmp_path / "store"
    source = root / MANIFEST_FILENAME
    original = b"# Keep this comment\r\n[project]\r\nname = 'store'\r\n"
    if "--overwrite" in flags:
        root.mkdir()
        source.write_bytes(original)

    args = ["project", "create", "store", "--directory", str(tmp_path), *flags]
    assert main(args) == EXIT_FAILED

    output = capsys.readouterr()
    assert output.out == ""
    assert "project.name: is required" in output.err
    if "--overwrite" in flags:
        assert source.read_bytes() == original
        assert list(root.iterdir()) == [source]
    else:
        assert not root.exists()


@pytest.mark.parametrize("command", ["project", "app"])
def test_failed_manifest_replacement_preserves_original(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    command: str,
) -> None:
    root = tmp_path / "store"
    root.mkdir()
    source = root / MANIFEST_FILENAME
    original = b"# Keep this comment\r\n[project]\r\nname = 'store'\r\n"
    source.write_bytes(original)
    readme = root / "README.md"
    readme.write_bytes(b"# My own README\r\n")

    def refuse_replace(staged: Path, target: Path) -> None:
        assert target == source.resolve()
        assert load_manifest(staged).name == "store"
        raise OSError("replacement failed")

    monkeypatch.setattr(Path, "replace", refuse_replace)
    if command == "project":
        args = ["project", "create", "store", "--directory", str(tmp_path), "--overwrite"]
    else:
        args = ["app", "create", "billing", "--project", str(root)]
    assert main(args) == EXIT_FAILED
    assert "replacement failed" in capsys.readouterr().err
    assert source.read_bytes() == original
    assert readme.read_bytes() == b"# My own README\r\n"
    assert set(root.iterdir()) == {source, readme}


def test_late_conflict_preserves_concurrent_edits(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = tmp_path / "store"
    source = root / MANIFEST_FILENAME
    readme = root / "README.md"
    original_open = Path.open

    def compete(path, mode="r", *args, **kwargs):
        if path == source and mode == "x":
            readme.write_bytes(b"# Edited during generation\n")
            source.write_bytes(b"# Another writer\n")
        return original_open(path, mode, *args, **kwargs)

    monkeypatch.setattr(Path, "open", compete)
    assert main(["project", "create", "store", "--directory", str(tmp_path)]) == EXIT_FAILED
    assert readme.read_bytes() == b"# Edited during generation\n"
    assert source.read_bytes() == b"# Another writer\n"
    assert set(root.iterdir()) == {source, readme}


def test_interrupted_new_manifest_leaves_no_partial_project(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = tmp_path / "store" / MANIFEST_FILENAME
    original_open = Path.open

    def interrupt(path, mode="r", *args, **kwargs):
        stream = original_open(path, mode, *args, **kwargs)
        if path == source and mode == "x":
            write = stream.write

            def write_prefix(text: str) -> None:
                write(text[:12])
                raise OSError("write interrupted")

            stream.write = write_prefix
        return stream

    monkeypatch.setattr(Path, "open", interrupt)
    assert main(["project", "create", "store", "--directory", str(tmp_path)]) == EXIT_FAILED
    assert not list(tmp_path.iterdir())
