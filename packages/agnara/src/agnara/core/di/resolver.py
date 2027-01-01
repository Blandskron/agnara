import asyncio
import contextlib
from collections.abc import AsyncGenerator, Callable, Mapping, Sequence
from typing import Any

from agnara.errors import InvocationError

from .compiler import _get_dependencies
from .provider import ProviderDefinition, ProviderType, Scope
from .registry import DIRegistry

#: The bound parameters of one callable: ``(parameter name, dependency type)``
#: in signature order, keeping only parameters whose type the registry binds.
type _Bindings = tuple[tuple[str, type], ...]


class DIContainer:
    """Application-owned dependencies and singleton lifetimes on one event loop."""

    def __init__(self, registry: DIRegistry) -> None:
        self.registry = registry
        self.singleton_cache: dict[type, Any] = {}
        # Admission and shutdown change state without suspending on the owning
        # loop (ADR 0094). Only first construction needs a lock across awaits.
        self._active_resolutions = 0
        self._closed = False
        self._closing = False
        self.exit_stack = contextlib.AsyncExitStack()
        self._teardown_errors: list[BaseException] = []
        self._lock = asyncio.Lock()
        # Callable -> its bound parameters. Type hints are resolved through
        # ``typing.get_type_hints``, which evaluates annotations and costs a
        # few microseconds per callable; resolving them on every invocation
        # dominated dependency resolution. The answer for one callable never
        # changes while the registry it was computed against is in use.
        self._bindings: dict[Callable[..., Any], _Bindings] = {}

    async def aclose(self) -> None:
        """After draining calls, permanently close and unwind all singletons."""
        if self._active_resolutions:
            raise InvocationError("Cannot close DIContainer with active resolutions")
        if self._closing:
            raise InvocationError("DIContainer shutdown is already in progress")
        if self._closed:
            return

        self._closed = self._closing = True
        self.singleton_cache.clear()
        self._bindings.clear()
        try:
            await self.exit_stack.aclose()
        finally:
            self._closing = False
            errors, self._teardown_errors = self._teardown_errors, []
        if len(errors) == 1:
            raise errors[0]
        if errors:
            # Keep task cancellation visible even when another teardown failed.
            for index, error in enumerate(errors):
                if isinstance(error, asyncio.CancelledError):
                    errors.pop(index)
                    raise error from BaseExceptionGroup("Singleton teardown failed", errors)
            raise BaseExceptionGroup("Singleton teardown failed", errors)

    async def _close_singleton(self, stack: contextlib.AsyncExitStack) -> None:
        # Passing one provider's exception into another at its yield could
        # skip cleanup or let that provider suppress the original failure.
        try:
            await stack.aclose()
        except BaseException as error:
            self._teardown_errors.append(error)

    def _bound_parameters(self, func: Callable[..., Any]) -> _Bindings:
        bindings = self._bindings.get(func)
        if bindings is None:
            bindings = tuple(
                (name, typ)
                for name, typ in _get_dependencies(func).items()
                if self.registry.is_bound(typ)
            )
            self._bindings[func] = bindings
        return bindings

    @contextlib.asynccontextmanager
    async def resolve_dependencies(
        self,
        target_func: Callable[..., Any],
        target_deps: Mapping[Callable[..., Any], Sequence[type]],
    ) -> AsyncGenerator[dict[str, Any]]:
        """
        Resolve dependencies for a target function.

        Uses a local AsyncExitStack to ensure generator providers are safely torn down
        after the target function executes.
        Caches INVOCATION scoped providers locally.

        Yields a dictionary of kwargs to pass to the target function.
        """
        if self._closed:
            raise InvocationError("DIContainer is closed")
        self._active_resolutions += 1
        try:
            deps_required = target_deps.get(target_func, ())
            if not deps_required:
                yield {}
                return

            async with contextlib.AsyncExitStack() as invocation_stack:
                invocation_cache: dict[type, Any] = {}
                resolved_kwargs: dict[str, Any] = {}
                for name, typ in self._bound_parameters(target_func):
                    if typ in deps_required:
                        resolved_kwargs[name] = await self._resolve(
                            typ, invocation_cache, invocation_stack
                        )
                yield resolved_kwargs
        finally:
            self._active_resolutions -= 1

    async def _resolve(
        self,
        typ: type,
        invocation_cache: dict[type, Any],
        invocation_stack: contextlib.AsyncExitStack,
    ) -> Any:
        provider = self.registry.get_provider(typ)
        if provider is None:
            # Should be caught by DAG compiler
            raise RuntimeError(f"Provider not found for {typ}")

        singleton = provider.scope is Scope.SINGLETON
        if singleton:
            # On the owning loop a cached singleton remains valid throughout
            # this resolution. Only concurrent first callers need the lock.
            cached = self.singleton_cache.get(typ, _MISSING)
            if cached is not _MISSING:
                return cached
        elif typ in invocation_cache:
            return invocation_cache[typ]

        # Resolve sub-dependencies outside the lock
        sub_kwargs: dict[str, Any] = {}
        for name, sub_typ in self._bound_parameters(provider.func):
            sub_kwargs[name] = await self._resolve(sub_typ, invocation_cache, invocation_stack)

        if singleton:
            async with self._lock:
                # Double-check inside lock
                cached = self.singleton_cache.get(typ, _MISSING)
                if cached is not _MISSING:
                    return cached
                stack = contextlib.AsyncExitStack()
                instance = await self._instantiate(provider, sub_kwargs, stack)
                if provider.provider_type in (
                    ProviderType.SYNC_GENERATOR,
                    ProviderType.ASYNC_GENERATOR,
                ):
                    self.exit_stack.push_async_callback(self._close_singleton, stack)
                self.singleton_cache[typ] = instance
                return instance

        instance = await self._instantiate(provider, sub_kwargs, invocation_stack)
        invocation_cache[typ] = instance
        return instance

    @staticmethod
    async def _instantiate(
        provider: ProviderDefinition,
        kwargs: dict[str, Any],
        stack: contextlib.AsyncExitStack,
    ) -> Any:
        provider_type = provider.provider_type
        if provider_type is ProviderType.SYNC_FUNCTION:
            return provider.func(**kwargs)
        if provider_type is ProviderType.ASYNC_FUNCTION:
            return await provider.func(**kwargs)
        if provider_type is ProviderType.SYNC_GENERATOR:
            return stack.enter_context(contextlib.contextmanager(provider.func)(**kwargs))
        if provider_type is ProviderType.ASYNC_GENERATOR:
            return await stack.enter_async_context(
                contextlib.asynccontextmanager(provider.func)(**kwargs)
            )
        raise RuntimeError(f"Unknown provider type {provider_type}")


_MISSING: Any = object()
