"""Validate scaffold names against the formats that share them."""

from __future__ import annotations

import keyword
import ntpath
import re
from collections.abc import Collection
from typing import Literal

from agnara_cli._generate import GenerationError

__all__ = ["validated_identifier"]


def validated_identifier(
    name: str,
    *,
    kind: Literal["project", "app"],
    reserved: Collection[str],
    reserved_because: str,
) -> str:
    """Keep Python identifiers, TOML bare keys and package paths portable."""

    def invalid(reason: str) -> GenerationError:
        return GenerationError(
            f"invalid {kind} name {name!r}: {reason}. "
            "Use a lower_case ASCII name like 'order_service'."
        )

    # App class names drop underscores, so even '_9' would start with a digit.
    if re.fullmatch(r"[a-z][a-z0-9_]*", name) is None:
        raise invalid("start with a letter and use only a-z, digits and underscores")
    if kind == "project" and name.endswith("_"):
        raise invalid("a distribution name must end with a letter or digit")
    if keyword.iskeyword(name):
        raise invalid("it is a Python keyword")
    if ntpath.isreserved(name):
        raise invalid("Windows reserves this device name")
    if name in reserved:
        raise invalid(f"it is reserved because {reserved_because}")
    return name
