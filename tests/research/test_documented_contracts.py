"""Check the published shape and the distinction between released and checkout APIs."""

import json
import re
from pathlib import Path

from agnara import AnonymousPrincipal
from agnara.introspection import (
    DiscoveryVisibility,
    NoCapabilityVisible,
    filter_snapshot,
    snapshot,
)

ROOT = Path(__file__).resolve().parents[2]


def test_architecture_snapshot_is_the_actual_filtered_wire_document() -> None:
    raw = (ROOT / "ARCHITECTURE.md").read_text(encoding="utf-8")
    documents = [json.loads(block) for block in re.findall(r"```json\n(.*?)\n```", raw, re.S)]
    actual = filter_snapshot(
        snapshot([]), DiscoveryVisibility.identity_only(NoCapabilityVisible()), AnonymousPrincipal()
    )
    assert actual.json_data() in documents


def test_checkout_manifest_does_not_promise_stability_for_every_export() -> None:
    index = json.loads((ROOT / "docs/index.json").read_text(encoding="utf-8"))
    entries = {doc["path"]: doc for doc in index["documents"]}
    manifest = json.loads((ROOT / "docs/public-api.json").read_text(encoding="utf-8"))
    classes = {
        export["stability"]
        for dist in manifest["distributions"]
        for module in dist["modules"]
        for export in module["exports"]
    }
    if classes != {"stable"}:
        embedded = {source for section in index["corpus"] for source in section["additional"]}
        for path in ("docs/public-api.json", "docs/API_REFERENCE.md"):
            assert entries[path]["stability"] == "current-repository"
            assert entries[path]["id"] not in embedded
