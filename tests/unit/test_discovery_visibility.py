"""E8.2: what one viewer may see, decided before anything is serialized."""

from __future__ import annotations

import json
from dataclasses import replace
from typing import Any

import pytest

from agnara import Agnara, Confirmation, Risk
from agnara.core.di import DIRegistry, Scope, provider
from agnara.execution import ExecutionPlan
from agnara.introspection import (
    AllCapabilitiesVisible,
    ApplicationDescriptor,
    CapabilityDescriptor,
    DependencyDescriptor,
    DiscoveryField,
    DiscoveryVisibility,
    ExposureDescriptor,
    Hiding,
    IntrospectionError,
    IntrospectionSnapshot,
    NoCapabilityVisible,
    ProviderDescriptor,
    ScopeVisible,
    TypeReference,
    describe_app,
    filter_snapshot,
    snapshot,
)
from agnara.policy import AnonymousPrincipal, Principal


class Ledger:
    """A dependency whose type module is internal package structure."""


def built() -> IntrospectionSnapshot:
    app = Agnara("payments")
    registry = DIRegistry()

    @provider(scope=Scope.INVOCATION)
    def ledger() -> Ledger:
        return Ledger()

    registry.bind(Ledger, ledger)

    @app.capability(
        description="Refund a captured payment.",
        effects={"financial-write"},
        scopes={"payments:write"},
        risk=Risk.HIGH,
        confirmation=Confirmation.NEVER,
        idempotent=False,
    )
    def refund(payment_id: str, ledger: Ledger) -> str:
        return "refunded"

    @app.capability(description="Report service health.")
    def health() -> str:
        return "ok"

    @app.capability(description="Reconcile the internal ledger.")
    def reconcile() -> str:
        return "done"

    plans = [ExecutionPlan.compile(app.capabilities[key], registry) for key in app.capabilities]
    described = describe_app(
        app,
        plans,
        dependencies=registry,
        exposures={
            "payments.refund": [
                ExposureDescriptor.of("http", "POST /refunds", {"method": "POST"}),
            ],
            "payments.health": [ExposureDescriptor.of("http", "GET /health")],
        },
    )
    return snapshot([described], project="billing")


def visible_ids(document: IntrospectionSnapshot) -> list[str]:
    return [capability.id for app in document.applications for capability in app.capabilities]


def only(document: IntrospectionSnapshot, identifier: str) -> CapabilityDescriptor:
    for app in document.applications:
        for capability in app.capabilities:
            if capability.id == identifier:
                return capability
    raise AssertionError(f"{identifier} is not visible")


def test_scope_visibility_matches_the_rule_the_mcp_adapter_already_applies() -> None:
    visibility = DiscoveryVisibility.agent_safe(ScopeVisible())

    anonymous = filter_snapshot(built(), visibility, AnonymousPrincipal())
    authorized = filter_snapshot(built(), visibility, Principal("agent", scopes={"payments:write"}))

    assert visible_ids(anonymous) == ["payments.health", "payments.reconcile"]
    assert visible_ids(authorized) == [
        "payments.refund",
        "payments.health",
        "payments.reconcile",
    ]


def test_hiding_composes_with_a_rule_without_becoming_authorization() -> None:
    visibility = DiscoveryVisibility.agent_safe(Hiding({"payments.reconcile"}, ScopeVisible()))

    document = filter_snapshot(built(), visibility, Principal("agent", scopes={"payments:write"}))

    assert visible_ids(document) == ["payments.refund", "payments.health"]
    # The hidden capability is still registered and still compiled; hiding it
    # from discovery changed nothing about whether it can be invoked.
    assert "payments.reconcile" in visible_ids(
        filter_snapshot(
            built(), DiscoveryVisibility.agent_safe(AllCapabilitiesVisible()), AnonymousPrincipal()
        )
    )


def test_a_surface_can_be_turned_off_without_removing_it() -> None:
    document = filter_snapshot(
        built(),
        DiscoveryVisibility.unrestricted(NoCapabilityVisible()),
        Principal("agent", scopes={"payments:write"}),
    )

    assert document.applications == ()
    # An application name is itself a disclosure, so nothing survives.
    assert document.json_data()["applications"] == []
    assert document.json_data()["project"] is None
    assert document.filtered is True


def test_identity_only_publishes_that_a_capability_exists_and_nothing_more() -> None:
    document = filter_snapshot(
        built(), DiscoveryVisibility.identity_only(AllCapabilitiesVisible()), AnonymousPrincipal()
    )
    refund = only(document, "payments.refund")

    assert refund.description is None
    assert refund.effects == ()
    assert refund.scopes == ()
    assert refund.risk is refund.confirmation is refund.idempotency is None
    assert refund.json_data() == {"id": "payments.refund"}
    assert document.withheld_fields == tuple(sorted(field.value for field in DiscoveryField))
    assert refund.inputs == ()
    assert refund.dependencies == ()
    assert refund.policies == ()
    assert refund.exposures == ()
    assert refund.transports == ()
    assert document.applications[0].providers == ()


def test_agent_safe_publishes_what_a_caller_needs_and_no_implementation_detail() -> None:
    document = filter_snapshot(
        built(), DiscoveryVisibility.agent_safe(AllCapabilitiesVisible()), AnonymousPrincipal()
    )
    refund = only(document, "payments.refund")

    assert refund.description == "Refund a captured payment."
    assert refund.effects == ("financial-write",)
    assert refund.scopes == ("payments:write",)
    assert refund.risk == "high"
    assert refund.idempotency == "no"
    assert [item.name for item in refund.inputs] == ["payment_id"]
    assert [item.name for item in refund.exposures] == ["POST /refunds"]
    # Implementation detail stays unpublished.
    assert refund.dependencies == ()
    assert refund.policies == ()
    assert document.applications[0].providers == ()
    assert "detail" not in refund.exposures[0].json_data()


def test_unrestricted_publishes_every_field() -> None:
    document = filter_snapshot(
        built(), DiscoveryVisibility.unrestricted(AllCapabilitiesVisible()), AnonymousPrincipal()
    )
    refund = only(document, "payments.refund")

    assert [item.parameter for item in refund.dependencies] == ["ledger"]
    assert refund.dependencies[0].type.module == __name__
    assert json.loads(refund.exposures[0].detail) == {"method": "POST"}
    assert [item.provides.name for item in document.applications[0].providers] == ["Ledger"]
    assert document.applications[0].providers[0].requires == ()


def test_type_modules_are_a_separate_decision_from_dependencies() -> None:
    visibility = DiscoveryVisibility(
        AllCapabilitiesVisible(),
        (DiscoveryField.DEPENDENCIES, DiscoveryField.PROVIDERS),
    )

    document = filter_snapshot(built(), visibility, AnonymousPrincipal())
    refund = only(document, "payments.refund")

    assert [item.parameter for item in refund.dependencies] == ["ledger"]
    assert refund.dependencies[0].type.name == "Ledger"
    assert refund.dependencies[0].type.module is None
    assert document.applications[0].providers[0].provides.module is None
    assert __name__ not in json.dumps(document.json_data())


def test_exposure_detail_is_a_separate_decision_from_exposures() -> None:
    visibility = DiscoveryVisibility(AllCapabilitiesVisible(), (DiscoveryField.EXPOSURES,))

    refund = only(filter_snapshot(built(), visibility, AnonymousPrincipal()), "payments.refund")

    assert [item.name for item in refund.exposures] == ["POST /refunds"]
    assert "detail" not in refund.exposures[0].json_data()
    assert refund.transports == ("http",)


def test_hiding_exposures_also_hides_derived_transport_availability() -> None:
    document = filter_snapshot(
        built(), DiscoveryVisibility.identity_only(AllCapabilitiesVisible()), AnonymousPrincipal()
    )

    # Transport availability *is* the exposure list in this model, so it
    # cannot describe a transport the viewer was never shown.
    assert document.transports == ()
    assert document.applications[0].transports == ()


@pytest.mark.parametrize("field", list(DiscoveryField))
def test_withholding_is_distinct_from_publishing_a_default(field: DiscoveryField) -> None:
    # Keep a real empty detail and a type with no module to exercise both
    # nested decisions even when their values give no clue about publication.
    reference = TypeReference("Store")
    service = CapabilityDescriptor(
        "demo.get",
        dependencies=(DependencyDescriptor("store", reference),),
        exposures=(ExposureDescriptor("http", "GET /"),),
    )
    provider = ProviderDescriptor(reference, "singleton", "sync_function", (reference,))
    source = snapshot([ApplicationDescriptor("demo", (service,), (provider,))])
    viewer = AnonymousPrincipal()
    rule = AllCapabilitiesVisible()
    full = filter_snapshot(source, DiscoveryVisibility.unrestricted(rule), viewer)
    hidden = filter_snapshot(
        source, DiscoveryVisibility(rule, set(DiscoveryField) - {field}), viewer
    )
    assert full.withheld_fields == ()
    assert hidden.withheld_fields == (field.value,)
    assert full != hidden
    document = hidden.json_data()
    assert document["withheld_fields"] == [field.value]
    document["withheld_fields"].clear()
    assert hidden.json_data()["withheld_fields"] == [field.value]
    app = document["applications"][0]
    capability = app["capabilities"][0]
    visible = full.json_data()["applications"][0]["capabilities"][0]
    if field is DiscoveryField.SAFETY:
        assert (visible["risk"], visible["confirmation"], visible["idempotency"]) == (
            "low",
            "never",
            "unknown",
        )
        assert {"risk", "confirmation", "idempotency"}.isdisjoint(capability)
    elif field in (DiscoveryField.APPS, DiscoveryField.PROVIDERS):
        assert field.value not in app
    elif field is DiscoveryField.EXPOSURES:
        assert "exposures" not in capability
        assert all("transports" not in level for level in (document, app, capability))
    elif field is DiscoveryField.EXPOSURE_DETAIL:
        assert visible["exposures"][0]["detail"] == {}
        assert "detail" not in capability["exposures"][0]
        assert only(hidden, service.id).exposures != service.exposures
    elif field is DiscoveryField.TYPE_MODULES:
        redacted = only(hidden, service.id).dependencies[0].type
        assert redacted != reference
        assert reference.json_data() == {"name": "Store", "module": None}
        assert redacted.json_data() == {"name": "Store"}
        assert visible["dependencies"][0]["type"] == reference.json_data()
        assert hidden.applications[0].providers[0].provides != reference
        assert hidden.applications[0].providers[0].requires != (reference,)
        assert '"module"' not in json.dumps(document)
    else:
        assert field.value in visible and field.value not in capability


def test_an_already_filtered_view_cannot_be_reinterpreted_using_missing_scopes() -> None:
    partial = filter_snapshot(
        built(), DiscoveryVisibility.identity_only(AllCapabilitiesVisible()), AnonymousPrincipal()
    )
    with pytest.raises(IntrospectionError, match="unfiltered"):
        filter_snapshot(
            partial, DiscoveryVisibility.unrestricted(ScopeVisible()), AnonymousPrincipal()
        )


def test_scope_rule_does_not_treat_a_withheld_requirement_as_no_requirement() -> None:
    viewer = AnonymousPrincipal()
    source = built()
    partial = filter_snapshot(
        source, DiscoveryVisibility.identity_only(AllCapabilitiesVisible()), viewer
    )
    rule = ScopeVisible()
    assert rule.visible(only(source, "payments.health"), viewer)
    assert not rule.visible(only(partial, "payments.health"), viewer)
    assert not rule.visible(only(partial, "payments.refund"), viewer)


def test_empty_views_record_the_decision_without_revealing_whether_resources_exist() -> None:
    decision = DiscoveryVisibility.identity_only(NoCapabilityVisible())
    viewer = AnonymousPrincipal()
    empty = filter_snapshot(IntrospectionSnapshot(), decision, viewer)
    assert empty == filter_snapshot(built(), decision, viewer)
    assert "transports" not in empty.json_data()
    assert empty.withheld_fields == tuple(sorted(field.value for field in DiscoveryField))


@pytest.mark.parametrize("names", [("bad-field",), ("inputs", "inputs"), ("safety", "apps")])
def test_malformed_publication_markers_are_refused(names: tuple[str, ...]) -> None:
    with pytest.raises(IntrospectionError, match="withheld_fields"):
        IntrospectionSnapshot(filtered=True, withheld_fields=names)


def test_the_snapshot_cannot_mislabel_its_version_or_its_descriptors() -> None:
    source = built()
    with pytest.raises(IntrospectionError, match="version"):
        replace(source, version="1")
    with pytest.raises(IntrospectionError, match="unfiltered"):
        replace(source, withheld_fields=("safety",))
    partial = filter_snapshot(
        source, DiscoveryVisibility.identity_only(AllCapabilitiesVisible()), AnonymousPrincipal()
    )
    with pytest.raises(IntrospectionError, match="disagree"):
        replace(partial, withheld_fields=())
    with pytest.raises(IntrospectionError, match="withheld safety"):
        replace(only(partial, "payments.refund"), risk="low")


def test_the_model_rejects_nested_data_that_contradicts_the_publication_decision() -> None:
    source = built()
    decision = DiscoveryVisibility(
        AllCapabilitiesVisible(),
        (DiscoveryField.DEPENDENCIES, DiscoveryField.EXPOSURES, DiscoveryField.PROVIDERS),
    )
    view = filter_snapshot(source, decision, AnonymousPrincipal())
    hidden = only(view, "payments.refund")
    original = only(source, "payments.refund")
    with pytest.raises(IntrospectionError, match="exposure detail"):
        replace(hidden, exposures=original.exposures)
    with pytest.raises(IntrospectionError, match="dependency module"):
        replace(hidden, dependencies=original.dependencies)
    with pytest.raises(IntrospectionError, match="provider module"):
        replace(view.applications[0], providers=source.applications[0].providers)


def test_a_built_snapshot_is_not_marked_filtered() -> None:
    document = built()

    assert document.filtered is False
    assert document.json_data()["filtered"] is False


def test_filtering_leaves_the_source_snapshot_untouched() -> None:
    source = built()
    before = json.dumps(source.json_data(), sort_keys=True)

    filter_snapshot(
        source, DiscoveryVisibility.identity_only(NoCapabilityVisible()), AnonymousPrincipal()
    )

    assert json.dumps(source.json_data(), sort_keys=True) == before


def test_one_visibility_serves_concurrent_viewers_without_sharing_a_result() -> None:
    visibility = DiscoveryVisibility.agent_safe(ScopeVisible())
    source = built()

    first = filter_snapshot(source, visibility, AnonymousPrincipal())
    second = filter_snapshot(source, visibility, Principal("agent", scopes={"payments:write"}))
    third = filter_snapshot(source, visibility, AnonymousPrincipal())

    assert visible_ids(first) == visible_ids(third)
    assert "payments.refund" not in visible_ids(first)
    assert "payments.refund" in visible_ids(second)


def test_the_publication_decision_has_no_default() -> None:
    with pytest.raises(TypeError):
        DiscoveryVisibility(AllCapabilitiesVisible())  # type: ignore


@pytest.mark.parametrize(
    ("rule", "published"),
    [
        ("not a rule", ()),
        (AllCapabilitiesVisible(), "description"),
        (AllCapabilitiesVisible(), ("not-a-field",)),
    ],
)
def test_an_invalid_visibility_decision_is_refused(rule: Any, published: Any) -> None:
    with pytest.raises(IntrospectionError):
        DiscoveryVisibility(rule, published)


def test_hiding_refuses_an_invalid_rule_or_identifier() -> None:
    with pytest.raises(IntrospectionError):
        Hiding({"payments.refund"}, "not a rule")  # type: ignore
    with pytest.raises(IntrospectionError):
        Hiding({""}, AllCapabilitiesVisible())


@pytest.mark.parametrize(
    ("document", "visibility", "principal"),
    [
        ("not a snapshot", DiscoveryVisibility.identity_only(ScopeVisible()), AnonymousPrincipal()),
        (IntrospectionSnapshot(), "not a visibility", AnonymousPrincipal()),
        (IntrospectionSnapshot(), DiscoveryVisibility.identity_only(ScopeVisible()), "anonymous"),
    ],
)
def test_filtering_refuses_arguments_of_the_wrong_type(
    document: Any, visibility: Any, principal: Any
) -> None:
    with pytest.raises(IntrospectionError):
        filter_snapshot(document, visibility, principal)


def test_every_published_field_is_reachable_through_a_named_decision() -> None:
    """No field may be publishable only by accident of another one."""
    unrestricted = DiscoveryVisibility.unrestricted(AllCapabilitiesVisible())

    assert unrestricted.published == frozenset(DiscoveryField)
    assert DiscoveryVisibility.identity_only(AllCapabilitiesVisible()).published == frozenset()
    for field in DiscoveryField:
        single = DiscoveryVisibility(AllCapabilitiesVisible(), (field,))
        assert single.publishes(field)
        assert not any(single.publishes(other) for other in DiscoveryField if other is not field)
