"""Functional contracts for the observational runtime probe, independent of host speed."""

import asyncio

import pytest
from scripts.research.runtime_probe import percentiles, warm_calls


def test_nearest_rank_uses_individual_samples() -> None:
    assert percentiles(list(range(100, 0, -1))) == {"p50": 50, "p95": 95, "p99": 99}
    assert percentiles([42]) == {"p50": 42, "p95": 42, "p99": 42}
    with pytest.raises(ValueError, match="sample"):
        percentiles([])


def test_warmup_excluded_and_outcomes_checked() -> None:
    records = asyncio.run(warm_calls(count=4, warmup=2))
    assert set(records) == {"schema", "success", "failure_then_success"}
    for record in records.values():
        assert isinstance(record, dict)
        assert len(record["samples_ns"]) == 4
        assert record["nearest_rank_ns"] == percentiles(record["samples_ns"])
        assert record["wall_ns"] >= sum(record["samples_ns"])
        assert record["cpu_ns"] >= 0
