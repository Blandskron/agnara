from collections.abc import Iterable, Mapping
from dataclasses import field
from types import MappingProxyType
from typing import Any

from agnara._frozen import frozen_slots_dataclass
from agnara._json import MAX_DEPTH
from agnara.policy.scopes import _normalize_scopes

__all__: list[str] = []


def _freeze_fact(value: object, depth: int = 0) -> Any:
    """Snapshot the containers a policy can read, including nested claims."""
    if depth > MAX_DEPTH:
        raise ValueError("principal metadata is cyclic or too deeply nested")
    if value is None or type(value) in (str, bytes, bool, int, float):
        return value
    if isinstance(value, Mapping):
        facts = {}
        for key, item in value.items():
            if type(key) is not str:
                raise TypeError("principal metadata keys must be strings")
            facts[key] = _freeze_fact(item, depth + 1)
        return MappingProxyType(facts)
    if isinstance(value, list | tuple):
        return tuple(_freeze_fact(item, depth + 1) for item in value)
    if isinstance(value, set | frozenset):
        return frozenset(_freeze_fact(item, depth + 1) for item in value)
    raise TypeError("principal metadata must contain scalar facts or supported containers")


@frozen_slots_dataclass
class Principal:
    """Represents an authenticated entity invoking a capability.

    The identity string is a stable, unique identifier for the principal.
    Metadata is a detached, read-only snapshot of facts required by policies.
    Scopes are explicit permission labels granted by the authentication boundary.
    """

    identity: str
    metadata: Mapping[str, Any] = field(default_factory=dict)
    scopes: frozenset[str] = field(default_factory=frozenset)

    def __init__(
        self,
        identity: str,
        metadata: Mapping[str, Any] | None = None,
        scopes: Iterable[str] = (),
    ) -> None:
        object.__setattr__(self, "identity", identity)
        object.__setattr__(self, "metadata", metadata)
        object.__setattr__(self, "scopes", scopes)
        Principal.__post_init__(self)

    def __post_init__(self) -> None:
        # A dataclass subclass can generate its own initializer. It calls
        # the inherited post-init hook but does not call the base __init__.
        if not isinstance(self.identity, str):
            raise TypeError("principal identity must be a string")
        if not str.strip(self.identity):
            raise ValueError("principal identity must not be empty or whitespace")
        if self.metadata is not None and not isinstance(self.metadata, Mapping):
            raise TypeError("principal metadata must be a mapping")
        facts = MappingProxyType({}) if self.metadata is None else _freeze_fact(self.metadata)
        object.__setattr__(self, "metadata", facts)
        object.__setattr__(self, "scopes", _normalize_scopes(self.scopes, "principal scopes"))


@frozen_slots_dataclass
class AnonymousPrincipal(Principal):
    """Represents an unauthenticated invocation with no granted scopes."""

    identity: str = "anonymous"

    def __init__(
        self,
        metadata: Mapping[str, Any] | None = None,
    ) -> None:
        Principal.__init__(self, "anonymous", metadata, ())
