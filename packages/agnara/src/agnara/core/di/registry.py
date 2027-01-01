from collections.abc import Callable
from typing import Any

from agnara.errors import DefinitionError

from .provider import ProviderDefinition


class DIRegistry:
    """A registry for dependency providers."""

    def __init__(self) -> None:
        self._providers: dict[type, ProviderDefinition] = {}

    def bind(
        self,
        provides: type,
        provider: ProviderDefinition | Callable[..., Any],
        *,
        replace: bool = False,
    ) -> None:
        """Bind a type before compilation. Replacing a binding requires ``replace=True``."""
        if not isinstance(provider, ProviderDefinition):
            raise TypeError("provider must be a ProviderDefinition created via @provider")
        if not isinstance(replace, bool):
            raise TypeError("replace must be a bool")
        if not replace and provides in self._providers:
            raise DefinitionError(
                f"{provides!r} is already bound. Use replace=True to replace its provider."
            )
        self._providers[provides] = provider

    def get_provider(self, provides: type) -> ProviderDefinition | None:
        """Get the provider for a type."""
        return self._providers.get(provides)

    def is_bound(self, provides: type) -> bool:
        """Check if a type is bound to a provider."""
        return provides in self._providers

    def all_bindings(self) -> dict[type, ProviderDefinition]:
        return self._providers.copy()
