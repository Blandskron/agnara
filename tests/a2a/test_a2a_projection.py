"""Unit tests for ADR 0098 D3/D4/D7 value normalization and nesting bounds."""

from __future__ import annotations

from typing import Any

import pytest

from agnara_a2a._projection import (
    INPUT_MAX_DEPTH,
    OUTPUT_MAX_DEPTH,
    DepthLimitExceeded,
    UnrepresentableValue,
    normalize_input,
    project_output,
)


def _nest_dict(levels: int, leaf: Any = 0) -> Any:
    value = leaf
    for _ in range(levels):
        value = {"n": value}
    return value


def _nest_list(levels: int, leaf: Any = 0) -> Any:
    value = leaf
    for _ in range(levels):
        value = [value]
    return value


def _nest_tuple(levels: int, leaf: Any = 0) -> Any:
    value = leaf
    for _ in range(levels):
        value = (value,)
    return value


def test_input_nesting_ceiling_is_enforced_at_47_container_levels() -> None:
    assert INPUT_MAX_DEPTH == 47
    assert normalize_input({"value": _nest_dict(47, 1.0)}) == {"value": _nest_dict(47, 1)}
    assert normalize_input({"value": _nest_list(47, 2.0)}) == {"value": _nest_list(47, 2)}
    assert normalize_input({"value": _nest_dict(46, {})}) == {"value": _nest_dict(46, {})}
    assert normalize_input({"value": _nest_list(46, [])}) == {"value": _nest_list(46, [])}

    for over_limit in (
        {"value": _nest_dict(48, 0)},
        {"value": _nest_list(48, 0)},
        {"value": _nest_dict(47, {})},
        {"value": _nest_list(47, [])},
    ):
        with pytest.raises(DepthLimitExceeded):
            normalize_input(over_limit)


def test_output_nesting_ceiling_is_enforced_at_31_container_levels() -> None:
    assert OUTPUT_MAX_DEPTH == 31
    assert project_output(_nest_dict(31, 7)) == _nest_dict(31, 7)
    assert project_output(_nest_list(31, "ok")) == _nest_list(31, "ok")
    assert project_output(_nest_tuple(31, True)) == _nest_list(31, True)
    assert project_output(_nest_dict(30, {})) == _nest_dict(30, {})
    assert project_output(_nest_list(30, [])) == _nest_list(30, [])

    for over_limit in (
        _nest_dict(32, 0),
        _nest_list(32, 0),
        _nest_tuple(32, 0),
        _nest_dict(31, {}),
        _nest_list(31, []),
    ):
        with pytest.raises(DepthLimitExceeded):
            project_output(over_limit)


def test_reference_cycles_fail_at_the_profile_depth_ceiling() -> None:
    cyclic_dict: dict[str, Any] = {}
    cyclic_dict["self"] = cyclic_dict
    with pytest.raises(DepthLimitExceeded):
        project_output(cyclic_dict)

    cyclic_list: list[Any] = []
    cyclic_list.append(cyclic_list)
    with pytest.raises(DepthLimitExceeded):
        project_output(cyclic_list)


def test_non_string_keys_and_unsafe_numbers_remain_unrepresentable() -> None:
    non_str_key: Any = {1: "x"}
    with pytest.raises(UnrepresentableValue):
        project_output(non_str_key)
    with pytest.raises(UnrepresentableValue):
        project_output(2**53)
    with pytest.raises(UnrepresentableValue):
        normalize_input({"x": float(2**53)})
