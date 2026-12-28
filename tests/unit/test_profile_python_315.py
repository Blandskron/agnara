"""Check profiler fixtures without requiring Tachyon or a timing threshold."""

import asyncio
import gc

import pytest
from scripts.profile_python_315 import WORKLOADS, collect, measure


@pytest.mark.parametrize("name", WORKLOADS)
def test_profile_batch(name: str) -> None:
    enabled = gc.isenabled()
    samples = asyncio.run(collect(name, 3, 2))
    assert len(samples) == 2
    assert all(value >= 0 for value in samples)
    assert gc.isenabled() == enabled


@pytest.mark.parametrize(("name", "count"), [("unknown", 1), ("stream_open", 0)])
def test_invalid_profile_request(name: str, count: int) -> None:
    with pytest.raises(ValueError):
        asyncio.run(measure(name, count))
