"""Immutable descriptors for one compiled Agnara surface.

These are the protocol-neutral counterpart to a protocol contract: what
OpenAPI, MCP discovery and an Agent Card each project a slice of, and what
the CLI and Agnara Explorer read directly (`ARCHITECTURE.md` section 10,
RFC 0003).

Every descriptor holds names, declared metadata and plain JSON data. None of
them holds a handler, a dependency instance, a provider callable, a policy
object or a compiled schema, so no traversal of a snapshot can reach a
runtime object. That is a structural guarantee, not a convention: the
visibility, redaction and authorization controls that decide what a
particular viewer may see are a separate layer (E8.2), and they filter this
model rather than repairing it.
"""

from __future__ import annotations

import json
from enum import StrEnum
from typing import Any, Final

from agnara._frozen import frozen_slots_dataclass
from agnara._json import canonical_json, json_data
from agnara.capability.identity import CapabilityId
from agnara.capability.metadata import Confirmation, Idempotency, Risk
from agnara.errors import DefinitionError

__all__: list[str] = []

#: The snapshot's stable format marker. It names this contract so a consumer
#: can refuse a document that merely looks similar.
INTROSPECTION_FORMAT: Final = "agnara-introspection"

#: The snapshot's own version, deliberately independent of the Agnara release
#: version and of OpenAPI. Revision 2 distinguishes withheld fields from defaults.
INTROSPECTION_VERSION: Final = "2"


class DiscoveryField(StrEnum):
    """One independently publishable part of a described capability.

    Each member is its own decision. Nothing here is implied by anything else,
    because RFC 0003 requires that no single flag grant several publication
    decisions at once.
    """

    #: The capability's human description.
    DESCRIPTION = "description"
    #: Declared effect labels.
    EFFECTS = "effects"
    #: Declared scope labels. These name what a caller would need, not what
    #: this viewer holds.
    SCOPES = "scopes"
    #: Declared risk, confirmation requirement and idempotency.
    SAFETY = "safety"
    #: Input names, whether they are required, and their JSON Schema.
    INPUTS = "inputs"
    #: Dependency parameter names and the types bound to them.
    DEPENDENCIES = "dependencies"
    #: The application's provider graph.
    PROVIDERS = "providers"
    #: The bounded contexts an application mounts, and their descriptions.
    APPS = "apps"
    #: The names of the policy types a capability's plan evaluates.
    POLICIES = "policies"
    #: Exposures, and therefore the derived transport availability: in this
    #: model transport availability *is* the exposure list, so an adapter that
    #: wants coarse availability without route names contributes a coarse
    #: exposure name rather than having one fabricated here.
    EXPOSURES = "exposures"
    #: The namespaced detail an adapter attached to an exposure.
    EXPOSURE_DETAIL = "exposure_detail"
    #: The defining module of a referenced type, which describes internal
    #: package structure rather than the contract.
    TYPE_MODULES = "type_modules"


class IntrospectionError(DefinitionError):
    """A snapshot cannot be built from the supplied compiled surface."""


def _check_withheld(fields: tuple[str, ...]) -> None:
    if (
        not isinstance(fields, tuple)
        or any(type(name) is not str or name not in DiscoveryField for name in fields)
        or tuple(sorted(set(fields))) != fields
    ):
        raise IntrospectionError(
            "withheld_fields must be a sorted tuple of unique discovery fields"
        )


def _text(value: object, *, field: str) -> str:
    if not isinstance(value, str) or not value:
        raise IntrospectionError(f"introspection {field} must be a non-empty string")
    return value


def _optional_text(value: object, *, field: str) -> str | None:
    if value is not None and not isinstance(value, str):
        raise IntrospectionError(
            f"introspection {field} must be a string or None, got {type(value).__name__}"
        )
    return value


def _json_data(value: object, *, field: str) -> Any:
    """Detach plain JSON data under this subsystem's diagnostics."""
    return json_data(value, field=f"introspection {field}", error=IntrospectionError)


def _frozen_json(value: object, *, field: str) -> str:
    """Freeze detached JSON data into its canonical text."""
    return canonical_json(value, field=f"introspection {field}", error=IntrospectionError)


@frozen_slots_dataclass
class TypeReference:
    """A Python type named without being reachable.

    ``module`` is separate because it exposes internal package structure that
    a deployment may not want published; a filter can drop it without
    rebuilding the reference.
    """

    name: str
    module: str | None = None
    module_withheld: bool = False

    def __post_init__(self) -> None:
        _text(self.name, field="type name")
        _optional_text(self.module, field="type module")
        if not isinstance(self.module_withheld, bool) or (
            self.module_withheld and self.module is not None
        ):
            raise IntrospectionError("a withheld type module must be absent")

    @classmethod
    def of(cls, annotation: type) -> TypeReference:
        """Describe an annotation by name, keeping no reference to it."""
        name = getattr(annotation, "__qualname__", None) or getattr(annotation, "__name__", None)
        if not isinstance(name, str) or not name:
            name = str(annotation)
        module = getattr(annotation, "__module__", None)
        return cls(name, module if isinstance(module, str) and module else None)

    def json_data(self) -> dict[str, Any]:
        document: dict[str, Any] = {"name": self.name}
        if not self.module_withheld:
            document["module"] = self.module
        return document


@frozen_slots_dataclass
class InputDescriptor:
    """One declared capability input and its published JSON Schema."""

    name: str
    required: bool
    schema: str

    def __post_init__(self) -> None:
        _text(self.name, field="input name")
        if not isinstance(self.required, bool):
            raise IntrospectionError("introspection input required must be a boolean")
        _text(self.schema, field="input schema")

    @classmethod
    def of(cls, name: str, *, required: bool, schema: object) -> InputDescriptor:
        return cls(name, required, _frozen_json(schema, field=f"input {name} schema"))

    def json_data(self) -> dict[str, Any]:
        return {"name": self.name, "required": self.required, "schema": json.loads(self.schema)}


@frozen_slots_dataclass
class DependencyDescriptor:
    """One dependency a capability handler declares, named not resolved."""

    parameter: str
    type: TypeReference

    def __post_init__(self) -> None:
        _text(self.parameter, field="dependency parameter")
        if not isinstance(self.type, TypeReference):
            raise IntrospectionError("introspection dependency type must be a TypeReference")

    def json_data(self) -> dict[str, Any]:
        return {"parameter": self.parameter, "type": self.type.json_data()}


@frozen_slots_dataclass
class ProviderDescriptor:
    """One bound dependency provider, as a graph node without its callable.

    ``requires`` lists the provider's own bound dependencies, so a relationship
    view (E8.5) can be drawn from the snapshot alone rather than by walking the
    DI registry a second time.
    """

    provides: TypeReference
    scope: str
    kind: str
    requires: tuple[TypeReference, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.provides, TypeReference):
            raise IntrospectionError("introspection provider provides must be a TypeReference")
        _text(self.scope, field="provider scope")
        _text(self.kind, field="provider kind")
        if not isinstance(self.requires, tuple) or any(
            not isinstance(item, TypeReference) for item in self.requires
        ):
            raise IntrospectionError(
                "introspection provider requires must be a tuple of TypeReference values"
            )

    def json_data(self) -> dict[str, Any]:
        return {
            "provides": self.provides.json_data(),
            "scope": self.scope,
            "kind": self.kind,
            "requires": [item.json_data() for item in self.requires],
        }


@frozen_slots_dataclass
class PolicyDescriptor:
    """One policy attached to a compiled plan, named not carried.

    Only the policy type's name is recorded. A policy's configuration is its
    own internal state, and publishing it would describe how authorization can
    be satisfied rather than that it applies.
    """

    kind: str

    def __post_init__(self) -> None:
        _text(self.kind, field="policy kind")

    def json_data(self) -> dict[str, Any]:
        return {"kind": self.kind}


@frozen_slots_dataclass
class ExposureDescriptor:
    """One transport exposure, contributed by an adapter as plain data.

    Core defines this contract but never fills it in: it imports no adapter,
    so ``transport`` and ``detail`` are whatever the adapter that owns the
    exposure chooses to publish. ``detail`` is namespaced by ``transport`` and
    must be JSON data, which is what keeps an adapter from smuggling a route
    object, a server or a client into the snapshot.
    """

    transport: str
    name: str
    detail: str = "{}"
    detail_withheld: bool = False

    def __post_init__(self) -> None:
        _text(self.transport, field="exposure transport")
        _text(self.name, field="exposure name")
        _text(self.detail, field="exposure detail")
        if not isinstance(self.detail_withheld, bool) or (
            self.detail_withheld and self.detail != "{}"
        ):
            raise IntrospectionError("a withheld exposure must not carry detail")

    @classmethod
    def of(cls, transport: str, name: str, detail: object = None) -> ExposureDescriptor:
        return cls(
            transport,
            name,
            _frozen_json({} if detail is None else detail, field=f"{transport} exposure detail"),
        )

    def json_data(self) -> dict[str, Any]:
        document: dict[str, Any] = {"transport": self.transport, "name": self.name}
        if not self.detail_withheld:
            document["detail"] = json.loads(self.detail)
        return document


@frozen_slots_dataclass
class CapabilityDescriptor:
    """One compiled capability, described without its handler.

    Metadata is reported as declared. Effects, scopes, risk, idempotency and
    confirmation describe what invoking this capability does; none of them
    authorizes anything (ADR 0008), and a viewer seeing this descriptor has
    not thereby been allowed to invoke it.
    """

    id: str
    description: str | None = None
    effects: tuple[str, ...] = ()
    scopes: tuple[str, ...] = ()
    risk: str | None = Risk.LOW.value
    confirmation: str | None = Confirmation.NEVER.value
    idempotency: str | None = Idempotency.UNKNOWN.value
    inputs: tuple[InputDescriptor, ...] = ()
    dependencies: tuple[DependencyDescriptor, ...] = ()
    policies: tuple[PolicyDescriptor, ...] = ()
    exposures: tuple[ExposureDescriptor, ...] = ()
    #: The snapshot's publication decision travels with a detached descriptor.
    withheld_fields: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        _check_withheld(self.withheld_fields)
        _text(self.id, field="capability id")
        try:
            CapabilityId.parse(self.id)
        except DefinitionError as error:
            raise IntrospectionError(
                f"introspection capability id {self.id!r} is not a valid capability identity"
            ) from error
        _optional_text(self.description, field="capability description")
        if DiscoveryField.DESCRIPTION in self.withheld_fields and self.description is not None:
            raise IntrospectionError("a withheld description must be absent")
        for field, values, expected in (
            ("effects", self.effects, str),
            ("scopes", self.scopes, str),
            ("inputs", self.inputs, InputDescriptor),
            ("dependencies", self.dependencies, DependencyDescriptor),
            ("policies", self.policies, PolicyDescriptor),
            ("exposures", self.exposures, ExposureDescriptor),
        ):
            if field in self.withheld_fields and values:
                raise IntrospectionError(f"a withheld {field} collection must be empty")
            if not isinstance(values, tuple) or any(
                not isinstance(item, expected) for item in values
            ):
                raise IntrospectionError(
                    f"introspection capability {field} must be a tuple of "
                    f"{expected.__name__} values"
                )
        hide_detail = DiscoveryField.EXPOSURE_DETAIL in self.withheld_fields
        if any(item.detail_withheld != hide_detail for item in self.exposures):
            raise IntrospectionError("exposure detail disagrees with the publication decision")
        hide_modules = DiscoveryField.TYPE_MODULES in self.withheld_fields
        if any(item.type.module_withheld != hide_modules for item in self.dependencies):
            raise IntrospectionError("dependency module disagrees with the publication decision")
        for field, value, enumeration in (
            ("risk", self.risk, Risk),
            ("confirmation", self.confirmation, Confirmation),
            ("idempotency", self.idempotency, Idempotency),
        ):
            if DiscoveryField.SAFETY in self.withheld_fields:
                if value is not None:
                    raise IntrospectionError(f"withheld safety cannot include {field}")
            elif value not in {member.value for member in enumeration}:
                raise IntrospectionError(
                    f"introspection capability {field} must be one of "
                    f"{sorted(member.value for member in enumeration)}"
                )

    @property
    def transports(self) -> tuple[str, ...]:
        """Transports this capability is exposed through, in first-seen order."""
        return tuple(dict.fromkeys(exposure.transport for exposure in self.exposures))

    def json_data(self) -> dict[str, Any]:
        document: dict[str, Any] = {"id": self.id}
        if DiscoveryField.DESCRIPTION not in self.withheld_fields:
            document["description"] = self.description
        if DiscoveryField.EFFECTS not in self.withheld_fields:
            document["effects"] = list(self.effects)
        if DiscoveryField.SCOPES not in self.withheld_fields:
            document["scopes"] = list(self.scopes)
        if DiscoveryField.SAFETY not in self.withheld_fields:
            document.update(
                risk=self.risk, confirmation=self.confirmation, idempotency=self.idempotency
            )
        if DiscoveryField.INPUTS not in self.withheld_fields:
            document["inputs"] = [item.json_data() for item in self.inputs]
        if DiscoveryField.DEPENDENCIES not in self.withheld_fields:
            document["dependencies"] = [item.json_data() for item in self.dependencies]
        if DiscoveryField.POLICIES not in self.withheld_fields:
            document["policies"] = [item.json_data() for item in self.policies]
        if DiscoveryField.EXPOSURES not in self.withheld_fields:
            document["exposures"] = [item.json_data() for item in self.exposures]
            document["transports"] = list(self.transports)
        return document


@frozen_slots_dataclass
class BoundedContextDescriptor:
    """One app an application mounts: a bounded context, by ADR 0011.

    Named for what ADR 0011 calls it, rather than `AppDescriptor`, because
    that name belongs to the core type this projects and two public types
    sharing one name is what #259 removed.

    `AppDescriptor.module` is deliberately not projected. It is source layout,
    and an authorized discovery endpoint publishing it would tell a viewer who
    asked what a context offers where its files live instead.

    Which capabilities this context owns is not carried either: a capability id
    is ``<app>.<name>`` by ADR 0065, so the answer is already in the ids and
    duplicating it would mean keeping two answers consistent through filtering.
    """

    name: str
    description: str | None = None

    def __post_init__(self) -> None:
        _text(self.name, field="bounded context name")
        _optional_text(self.description, field="bounded context description")

    def json_data(self) -> dict[str, Any]:
        return {"name": self.name, "description": self.description}


@frozen_slots_dataclass
class ApplicationDescriptor:
    """One compiled application: its namespace, capabilities and providers."""

    name: str
    capabilities: tuple[CapabilityDescriptor, ...] = ()
    providers: tuple[ProviderDescriptor, ...] = ()
    apps: tuple[BoundedContextDescriptor, ...] = ()
    withheld_fields: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        _check_withheld(self.withheld_fields)
        _text(self.name, field="app name")
        if not isinstance(self.capabilities, tuple) or any(
            not isinstance(item, CapabilityDescriptor) for item in self.capabilities
        ):
            raise IntrospectionError(
                "introspection app capabilities must be a tuple of CapabilityDescriptor values"
            )
        if not isinstance(self.providers, tuple) or any(
            not isinstance(item, ProviderDescriptor) for item in self.providers
        ):
            raise IntrospectionError(
                "introspection app providers must be a tuple of ProviderDescriptor values"
            )
        if not isinstance(self.apps, tuple) or any(
            not isinstance(item, BoundedContextDescriptor) for item in self.apps
        ):
            raise IntrospectionError(
                "introspection apps must be a tuple of BoundedContextDescriptor values"
            )
        if any(item.withheld_fields != self.withheld_fields for item in self.capabilities):
            raise IntrospectionError("application and capability publication decisions disagree")
        if DiscoveryField.APPS in self.withheld_fields and self.apps:
            raise IntrospectionError("withheld apps must be absent")
        if DiscoveryField.PROVIDERS in self.withheld_fields and self.providers:
            raise IntrospectionError("withheld providers must be absent")
        hide_modules = DiscoveryField.TYPE_MODULES in self.withheld_fields
        for provider in self.providers:
            if any(
                ref.module_withheld != hide_modules
                for ref in (provider.provides, *provider.requires)
            ):
                raise IntrospectionError("provider module disagrees with the publication decision")
        identifiers = [capability.id for capability in self.capabilities]
        if len(identifiers) != len(set(identifiers)):
            raise IntrospectionError(f"introspection app {self.name!r} repeats a capability id")
        contexts = [context.name for context in self.apps]
        if len(contexts) != len(set(contexts)):
            raise IntrospectionError(f"introspection app {self.name!r} repeats a bounded context")

    @property
    def transports(self) -> tuple[str, ...]:
        """Transports any capability in this app is exposed through."""
        return tuple(
            dict.fromkeys(
                transport for capability in self.capabilities for transport in capability.transports
            )
        )

    def json_data(self) -> dict[str, Any]:
        document: dict[str, Any] = {
            "name": self.name,
            "capabilities": [item.json_data() for item in self.capabilities],
        }
        if DiscoveryField.EXPOSURES not in self.withheld_fields:
            document["transports"] = list(self.transports)
        if DiscoveryField.APPS not in self.withheld_fields:
            document["apps"] = [item.json_data() for item in self.apps]
        if DiscoveryField.PROVIDERS not in self.withheld_fields:
            document["providers"] = [item.json_data() for item in self.providers]
        return document


@frozen_slots_dataclass
class IntrospectionSnapshot:
    """An immutable, versioned view of one compiled project.

    ``project`` is optional because a project is not yet a runtime concept
    (EPIC 0A and EPIC 1A); a snapshot of one standalone application says so by
    leaving it unset rather than by inventing a name.
    """

    applications: tuple[ApplicationDescriptor, ...] = ()
    project: str | None = None
    format: str = INTROSPECTION_FORMAT
    version: str = INTROSPECTION_VERSION
    #: Whether a visibility decision has already been applied. A consumer that
    #: serves a snapshot to anyone should refuse an unfiltered one; a builder
    #: cannot set this, because building is not deciding.
    filtered: bool = False
    #: Sorted DiscoveryField values withheld for this entire view, including
    #: fields for which no data was declared. This reveals no hidden counts.
    withheld_fields: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        _check_withheld(self.withheld_fields)
        if not isinstance(self.applications, tuple) or any(
            not isinstance(item, ApplicationDescriptor) for item in self.applications
        ):
            raise IntrospectionError(
                "introspection snapshot applications must be a tuple of "
                "ApplicationDescriptor values"
            )
        names = [app.name for app in self.applications]
        if len(names) != len(set(names)):
            raise IntrospectionError("introspection snapshot repeats an app name")
        _optional_text(self.project, field="project")
        if self.project is not None and not self.project:
            raise IntrospectionError("introspection project must be a non-empty string or None")
        _text(self.format, field="format")
        _text(self.version, field="version")
        if not isinstance(self.filtered, bool):
            raise IntrospectionError("introspection snapshot filtered must be a boolean")
        if self.version != INTROSPECTION_VERSION:
            raise IntrospectionError("unsupported introspection snapshot version")
        if self.withheld_fields and not self.filtered:
            raise IntrospectionError("an unfiltered snapshot cannot withhold fields")
        if any(app.withheld_fields != self.withheld_fields for app in self.applications):
            raise IntrospectionError("snapshot and application publication decisions disagree")

    @property
    def transports(self) -> tuple[str, ...]:
        """Transports any app in this snapshot is exposed through."""
        return tuple(
            dict.fromkeys(transport for app in self.applications for transport in app.transports)
        )

    def json_data(self) -> dict[str, Any]:
        """Return the snapshot's stable JSON data form.

        Serializing is not publishing. A snapshot reaching this method is
        already whatever the caller decided a viewer may see; the visibility,
        redaction and authorization decisions belong upstream (E8.2), because
        filtering a serialized document leaves references and counts behind.
        """
        document: dict[str, Any] = {
            "format": self.format,
            "version": self.version,
            "filtered": self.filtered,
            "withheld_fields": list(self.withheld_fields),
            "project": self.project,
            "applications": [app.json_data() for app in self.applications],
        }
        if DiscoveryField.EXPOSURES not in self.withheld_fields:
            document["transports"] = list(self.transports)
        return document
