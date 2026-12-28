"""Exercise profiler workloads that need installed HTTP and MCP adapters."""

import asyncio
import gc

import pytest
from scripts.profile_python_315 import collect


@pytest.mark.parametrize("name", ("http", "binding", "mcp"))
def test_adapter_profile_batch(name: str) -> None:
    enabled = gc.isenabled()
    samples = asyncio.run(collect(name, 3, 2))
    assert len(samples) == 2
    assert all(value >= 0 for value in samples)
    assert gc.isenabled() == enabled
