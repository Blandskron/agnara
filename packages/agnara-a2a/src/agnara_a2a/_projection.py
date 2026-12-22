"""Numeric domain and JSON shape across the protobuf ``Value`` binding (ADR 0098 D3/D4/D7)."""

from __future__ import annotations

import math
from typing import Any

#: The integer range a protobuf double carries exactly.
SAFE_INTEGER = 2**53 - 1

#: ADR 0098 D7 profile nesting ceilings, enforced explicitly so refusal and
#: redaction do not depend on whether ``google.protobuf`` loaded its native
#: ``upb`` extension (``cp310-abi3``) or its pure-Python ``py3-none-any``
#: implementation (for example on free-threaded CPython 3.15t).
INPUT_MAX_DEPTH = 47
OUTPUT_MAX_DEPTH = 31


class UnrepresentableValue(Exception):
    """A value is outside the profile's numeric or shape domain."""


class DepthLimitExceeded(UnrepresentableValue):
    """A container exceeds the profile's input or output nesting ceiling."""


def normalize_input(value: Any, depth: int = 0) -> Any:
    """Turn protobuf ``Value`` floats back into JSON-shaped capability input.

    ``depth=0`` represents the top-level ``part.data`` parameter mapping, so
    each parameter value may contain up to ``INPUT_MAX_DEPTH`` (47) nested
    JSON containers (dicts or lists). Integral floats within ``±(2**53 - 1)``
    become ``int``; larger integral values may already have been rounded and
    are refused. Everything else passes unchanged, and the compiled input
    contract stays authoritative.
    """
    if value is None or type(value) in (bool, str):
        return value
    if type(value) is float:
        if not math.isfinite(value):
            raise UnrepresentableValue
        if value.is_integer():
            if abs(value) > SAFE_INTEGER:
                raise UnrepresentableValue
            return int(value)
        return value
    if type(value) is int:
        if abs(value) > SAFE_INTEGER:
            raise UnrepresentableValue
        return value
    if type(value) is dict:
        if depth > INPUT_MAX_DEPTH:
            raise DepthLimitExceeded
        return {key: normalize_input(item, depth + 1) for key, item in value.items()}
    if type(value) is list:
        if depth > INPUT_MAX_DEPTH:
            raise DepthLimitExceeded
        return [normalize_input(item, depth + 1) for item in value]
    raise UnrepresentableValue


def project_output(value: Any, depth: int = 0) -> Any:
    """Keep explicit JSON built-ins within ADR 0098's 31-level ceiling; tuples become arrays."""
    if value is None or type(value) in (bool, str):
        return value
    if type(value) is int:
        if abs(value) > SAFE_INTEGER:
            raise UnrepresentableValue
        return value
    if type(value) is float:
        if not math.isfinite(value):
            raise UnrepresentableValue
        return value
    if type(value) is dict:
        if depth >= OUTPUT_MAX_DEPTH:
            raise DepthLimitExceeded
        if not all(type(key) is str for key in value):
            raise UnrepresentableValue
        return {key: project_output(item, depth + 1) for key, item in value.items()}
    if type(value) in (list, tuple):
        if depth >= OUTPUT_MAX_DEPTH:
            raise DepthLimitExceeded
        return [project_output(item, depth + 1) for item in value]
    raise UnrepresentableValue
