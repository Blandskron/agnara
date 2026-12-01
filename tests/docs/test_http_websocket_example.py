"""The runnable WebSocket guide preserves wire outcomes and resource ownership."""

from __future__ import annotations

import asyncio
import json
import subprocess
import sys
from pathlib import Path

from examples.http_websocket import demonstrate, run_case


def test_http_websocket_example_outcomes_and_cleanup() -> None:
    async def run():
        results = await demonstrate()
        assert asyncio.all_tasks() == {asyncio.current_task()}
        return results

    results = asyncio.run(run())

    complete = results["completed"]
    assert complete["accepted"] is True
    assert complete["units"] == [{"line": 0}, {"line": 1}]
    assert complete["terminal"] == {"type": "terminal", "outcome": "completed", "units": 2}
    assert complete["close_code"] == 1000

    for name in ("untrusted_origin", "denied", "invalid_input"):
        result = results[name]
        assert result["accepted"] is False
        assert result["close_code"] == 1008
        assert result["units"] == []
        assert result["terminal"] is None
        assert result["lifecycle"] == []

    first = results["first_failure"]
    assert first["accepted"] is False
    assert first["close_code"] == 1011
    assert first["units"] == []
    assert first["terminal"] is None

    late = results["late_failure"]
    assert late["accepted"] is True
    assert late["units"] == [{"line": 0}]
    assert late["terminal"]["type"] == "interrupted"
    assert late["terminal"]["outcome"] == "interrupted"
    assert late["terminal"]["units"] == 1
    assert late["terminal"]["error"]["code"] == "internal_failure"
    assert late["close_code"] == 1011
    for result in (first, late):
        serialized = json.dumps(result["events"])
        assert "demo-private-diagnostic" not in serialized

    disconnected = results["disconnect"]
    assert disconnected["accepted"] is True
    assert disconnected["units"] == [{"line": 0}]
    assert disconnected["terminal"] is None
    assert disconnected["close_code"] is None
    assert "produce:1" not in disconnected["lifecycle"]

    for name in ("completed", "first_failure", "late_failure", "disconnect"):
        lifecycle = results[name]["lifecycle"]
        assert lifecycle[0:2] == ["provider.open", "producer.open"]
        assert lifecycle[-2:] == ["producer.close", "provider.close"]
        assert lifecycle.count("provider.open") == lifecycle.count("provider.close") == 1


def test_http_websocket_example_empty_stream_has_terminal_and_closes_resources() -> None:
    result = asyncio.run(run_case("completed", count="0"))
    assert result["accepted"] is True
    assert result["units"] == []
    assert result["terminal"] == {"type": "terminal", "outcome": "completed", "units": 0}
    assert result["close_code"] == 1000
    assert result["lifecycle"] == [
        "provider.open",
        "producer.open",
        "producer.close",
        "provider.close",
    ]


def test_http_websocket_example_runs_outside_checkout(tmp_path: Path) -> None:
    example = Path(__file__).resolve().parents[2] / "examples" / "http_websocket.py"
    completed = subprocess.run(
        [sys.executable, str(example)],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert completed.returncode == 0, completed.stderr
    assert completed.stdout.splitlines() == [
        "completed: accepted=True units=2 close=1000 outcome=completed closed=1",
        "untrusted_origin: accepted=False units=0 close=1008 outcome=rejected closed=0",
        "denied: accepted=False units=0 close=1008 outcome=rejected closed=0",
        "invalid_input: accepted=False units=0 close=1008 outcome=rejected closed=0",
        "first_failure: accepted=False units=0 close=1011 outcome=rejected closed=1",
        "late_failure: accepted=True units=1 close=1011 outcome=interrupted closed=1",
        "disconnect: accepted=True units=1 close=None outcome=disconnected closed=1",
    ]
