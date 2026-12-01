"""Negative proofs for installed-guide WebSocket wire/outcome/lifecycle validation."""

from __future__ import annotations

import asyncio
import json
from copy import deepcopy

import pytest

from tests.architecture.boundaries import WORKSPACE_ROOT
from tests.reference_apps.websocket_guide import decode_events, run_guide, validate


@pytest.fixture(scope="module")
def demonstrated():
    return asyncio.run(run_guide(WORKSPACE_ROOT / "examples" / "http_websocket.py"))


def test_actual_websocket_guide_frames_and_lifecycle_pass(demonstrated) -> None:
    validate(demonstrated)


@pytest.mark.parametrize(
    ("case", "field", "value"),
    [
        ("completed", "accepted", False),
        ("completed", "close_code", 1011),
        ("completed", "units", [{"line": 9}]),
        ("completed", "units", [{"line": False}, {"line": True}]),
        ("completed", "terminal", {"type": "terminal", "outcome": "completed", "units": 3}),
        ("completed", "lifecycle", ["provider.open", "producer.open"]),
        ("empty", "terminal", None),
        ("empty", "lifecycle", []),
        ("untrusted_origin", "accepted", True),
        ("untrusted_origin", "lifecycle", ["provider.open", "provider.close"]),
        ("denied", "close_code", 1000),
        ("denied", "lifecycle", ["provider.open", "protected.handler", "provider.close"]),
        ("invalid_input", "lifecycle", ["provider.open"]),
        (
            "first_failure",
            "events",
            [{"type": "websocket.close", "code": 1011, "reason": "demo-private-diagnostic"}],
        ),
        ("first_failure", "close_code", 1008),
        (
            "late_failure",
            "terminal",
            {
                "type": "interrupted",
                "outcome": "interrupted",
                "units": 1,
                "error": {"code": "internal_failure", "message": "demo-private-diagnostic"},
            },
        ),
        ("late_failure", "terminal", {"type": "terminal", "outcome": "completed", "units": 1}),
        ("disconnect", "terminal", {"type": "terminal", "outcome": "completed", "units": 1}),
        ("disconnect", "close_code", 1000),
        (
            "disconnect",
            "lifecycle",
            [
                "provider.open",
                "producer.open",
                "produce:0",
                "produce:1",
                "producer.close",
                "provider.close",
            ],
        ),
    ],
)
def test_validate_rejects_corrupted_outcome(demonstrated, case, field, value) -> None:
    corrupted = deepcopy(demonstrated)
    corrupted[case][field] = value
    with pytest.raises(AssertionError):
        validate(corrupted)


def test_decode_events_rejects_send_before_accept_and_frame_after_terminal() -> None:
    with pytest.raises(AssertionError):
        decode_events([{"type": "websocket.send", "text": json.dumps({"type": "unit", "data": 1})}])
    with pytest.raises(AssertionError):
        decode_events(
            [
                {"type": "websocket.accept"},
                {
                    "type": "websocket.send",
                    "text": json.dumps({"type": "terminal", "outcome": "completed", "units": 0}),
                },
                {"type": "websocket.send", "text": json.dumps({"type": "unit", "data": 1})},
            ]
        )
