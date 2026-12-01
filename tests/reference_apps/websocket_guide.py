"""Validate the copied WebSocket guide from installed wheels under Python -I."""

from __future__ import annotations

import asyncio
import json
import runpy
import sys
from pathlib import Path
from typing import Any


def decode_events(
    events: list[dict[str, Any]],
) -> tuple[bool, list[Any], dict[str, Any] | None, int | None]:
    """Decode raw ASGI WebSocket events independently of the example's summary."""
    accepted = False
    units: list[Any] = []
    terminal: dict[str, Any] | None = None
    close_code: int | None = None
    for event in events:
        event_type = event.get("type")
        if event_type == "websocket.accept":
            assert not accepted, "duplicate websocket.accept"
            assert close_code is None, "accept after close"
            accepted = True
        elif event_type == "websocket.send":
            assert accepted, "send before websocket.accept"
            assert terminal is None, "frame after terminal"
            assert close_code is None, "send after close"
            frame = json.loads(event["text"])
            assert isinstance(frame, dict)
            if frame.get("type") == "unit":
                units.append(frame["data"])
            elif frame.get("type") in {"terminal", "interrupted"}:
                terminal = frame
            else:
                raise AssertionError(f"unexpected WebSocket frame: {frame!r}")
        elif event_type == "websocket.close":
            assert close_code is None, "duplicate websocket.close"
            close_code = int(event["code"])
        else:
            raise AssertionError(f"unexpected ASGI event: {event!r}")
    return accepted, units, terminal, close_code


def validate(outcomes: dict[str, dict[str, Any]]) -> None:
    expected = {
        "completed": (True, 1000, [{"line": 0}, {"line": 1}], "completed"),
        "empty": (True, 1000, [], "completed"),
        "untrusted_origin": (False, 1008, [], None),
        "denied": (False, 1008, [], None),
        "invalid_input": (False, 1008, [], None),
        "first_failure": (False, 1011, [], None),
        "late_failure": (True, 1011, [{"line": 0}], "interrupted"),
        "disconnect": (True, None, [{"line": 0}], None),
    }
    assert outcomes.keys() == expected.keys()
    for name, (accepted, close_code, units, outcome) in expected.items():
        result = outcomes[name]
        assert result["accepted"] is accepted, name
        assert result["close_code"] == close_code, name
        assert result["units"] == units, name
        assert all(type(unit["line"]) is int for unit in result["units"]), name
        assert "demo-private-diagnostic" not in json.dumps(result["events"]), name

        dec_accepted, dec_units, dec_terminal, dec_close = decode_events(result["events"])
        assert dec_accepted is accepted, name
        assert dec_units == units, name
        assert dec_terminal == result["terminal"], name
        assert dec_close == close_code, name

        terminal = result["terminal"]
        if outcome is None:
            assert terminal is None, name
        elif outcome == "completed":
            assert terminal == {"type": "terminal", "outcome": "completed", "units": len(units)}, (
                name
            )
        else:
            assert terminal is not None
            assert terminal.keys() == {"type", "outcome", "units", "error"}
            assert terminal["type"] == "interrupted"
            assert terminal["outcome"] == "interrupted"
            assert terminal["units"] == 1
            assert terminal["error"]["code"] == "internal_failure"

        if name in {"untrusted_origin", "denied", "invalid_input"}:
            assert result["lifecycle"] == [], name
        else:
            assert result["lifecycle"] == [
                "provider.open",
                "producer.open",
                *(f"produce:{unit['line']}" for unit in units),
                "producer.close",
                "provider.close",
            ], name


async def run_guide(path: Path) -> dict[str, dict[str, Any]]:
    namespace = runpy.run_path(str(path))
    async with asyncio.timeout(20):
        outcomes = await namespace["demonstrate"]()
        outcomes["empty"] = await namespace["run_case"]("completed", count="0")
    assert asyncio.all_tasks() == {asyncio.current_task()}, "ASGI/lifespan tasks survived"
    return outcomes


if __name__ == "__main__":
    validate(asyncio.run(run_guide(Path(sys.argv[1]))))
    print("WEBSOCKET_GUIDE_ARTIFACT_OK")
