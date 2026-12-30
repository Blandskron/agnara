from dataclasses import dataclass
from typing import Any, cast

import pytest

from agnara._frozen import FrozenInstanceError
from agnara.policy.principal import AnonymousPrincipal, Principal


@pytest.mark.parametrize("identity", [None, 5, False, b"service"])
def test_principal_requires_a_string_identity(identity: Any) -> None:
    with pytest.raises(TypeError, match="identity must be a string"):
        Principal(identity)


@pytest.mark.parametrize("identity", ["", "  ", "\t\n", "\u2003"])
def test_principal_requires_a_nonblank_identity(identity: str) -> None:
    with pytest.raises(ValueError, match="identity must not be empty or whitespace"):
        Principal(identity)


def test_identity_is_opaque_and_is_not_silently_trimmed() -> None:
    assert Principal(" actor ").identity == " actor "


def test_dataclass_subclass_inherits_validation_and_fact_snapshot() -> None:
    @dataclass(frozen=True)
    class Resolved(Principal):
        region: str = "local"

    with pytest.raises(ValueError, match="identity"):
        Resolved(" ")
    facts = {"tenant": "a"}
    scopes = {"read"}
    actor = Resolved("service", facts, cast(Any, scopes))
    facts.clear()
    scopes.clear()
    assert actor.metadata == {"tenant": "a"}
    assert actor.scopes == frozenset({"read"})
    assert isinstance(actor.scopes, frozenset)
    assert actor.region == "local"


@pytest.mark.parametrize("anonymous", [True, False])
def test_metadata_is_a_detached_read_only_snapshot(anonymous: bool) -> None:
    roles = ["reader"]
    regions = {"north"}
    facts: dict[str, Any] = {"tenant": {"roles": roles, "regions": regions}}
    actor = AnonymousPrincipal(facts) if anonymous else Principal("service", facts)
    roles.append("writer")
    regions.clear()
    facts.clear()

    with pytest.raises(TypeError):
        cast(Any, actor.metadata)["other"] = True
    with pytest.raises(TypeError):
        actor.metadata["tenant"]["roles"] = ("writer",)
    assert actor.metadata["tenant"]["roles"] == ("reader",)
    assert actor.metadata["tenant"]["regions"] == frozenset({"north"})
    assert actor.scopes == frozenset()


def test_principal_refuses_cyclic_or_unsupported_facts_without_echoing_them() -> None:
    recursive: list[Any] = []
    recursive.append(recursive)
    with pytest.raises(ValueError, match="metadata"):
        Principal("svc", {"loop": recursive})
    with pytest.raises(TypeError, match="metadata") as error:
        Principal("svc", {"private-key": object()})
    assert "private-key" not in str(error.value)
    with pytest.raises(TypeError, match="metadata keys"):
        Principal("svc", {"nested": {1: "value"}})
    with pytest.raises(TypeError, match="metadata must be a mapping"):
        Principal("svc", cast(Any, [("fact", "value")]))


def test_principal_immutability():
    principal = Principal(identity="user_123", metadata={"role": "admin"})

    assert principal.identity == "user_123"
    assert principal.metadata == {"role": "admin"}

    with pytest.raises(FrozenInstanceError):
        principal.identity = "user_456"  # type: ignore


def test_anonymous_principal():
    principal = AnonymousPrincipal()
    assert principal.identity == "anonymous"
    assert principal.metadata == {}
    assert principal.scopes == frozenset()


def test_principal_copies_granted_scopes() -> None:
    source = {"users:read"}
    principal = Principal("user_123", scopes=source)
    source.add("users:write")

    assert principal.scopes == frozenset({"users:read"})


def test_anonymous_principal_never_grants_scopes() -> None:
    principal = AnonymousPrincipal(metadata={"source": "public"})

    assert principal.identity == "anonymous"
    assert principal.scopes == frozenset()
