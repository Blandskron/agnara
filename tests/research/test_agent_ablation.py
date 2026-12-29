"""Tests for the offline documentation experiment, independent of any model or tokenizer."""

import pytest
from scripts.research.agent_ablation import GUIDE, TASKS, packets, reach, read, select


def test_selector_ignores_non_public_fields_and_abstains_on_ambiguity() -> None:
    items = [
        {"id": "items.read", "description": "Find a record", "internal": "hidden"},
        {"id": "items.count"},
    ]
    assert select(items, "Find record") == "items.read"
    assert select(items, "count") == "items.count"
    assert select(items, "hidden") is None
    assert select(items, "items") is None
    assert select(items, "") is None


def test_one_hop_ablation_handles_duplicates_overlaps_fragments_and_unknown_links() -> None:
    routes = {
        "a/index.md": (
            "[one](../examples/http_mcp.py) [two](../examples/http_mcp.py#heading)"
            " [outside](https://example.com/examples/http_mcp.py)"
        ),
        "b.md": "[overlap](examples/http_mcp.py) [unique](examples/mcp_tools.py)",
        "c.md": "[other](examples/unknown.py)",
    }
    result = reach(routes)
    assert result["total"] == 2
    assert result["per_source"]["a/index.md"]["lost_without"] == []
    assert result["per_source"]["b.md"]["lost_without"] == ["examples/mcp_tools.py"]
    assert result["per_source"]["c.md"]["hits"] == []
    assert reach({})["total"] == 0


@pytest.mark.parametrize("task", TASKS)
def test_experimental_packet_keeps_example_ownership_and_policy_text(task: str) -> None:
    guide = read(GUIDE)
    pair = packets(guide, task)
    assert pair == packets(guide, task)
    short = pair["sections"]
    assert len(short.encode()) < len(pair["whole"].encode())
    skill, example, headings = TASKS[task]
    assert read(skill) in short
    assert read(f"examples/{example}.py") in short
    for title in (
        "Policies and authorization",
        "Lifecycle",
        "Security model",
        "Testing",
        *headings,
    ):
        assert f"## {title}\n" in short
    with pytest.raises(ValueError, match="missing or ambiguous heading"):
        packets(guide + "\n## Security model\n", task)
