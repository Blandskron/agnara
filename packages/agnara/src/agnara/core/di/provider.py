import enum
import inspect
from annotationlib import Format, ForwardRef
from collections.abc import AsyncGenerator, AsyncIterator, Callable, Generator, Iterator
from functools import partial
from types import SimpleNamespace
from typing import Any, get_args, get_origin, get_type_hints

from agnara._frozen import frozen_slots_dataclass


class Scope(enum.Enum):
    """Execution scope for a dependency provider."""

    SINGLETON = "singleton"
    INVOCATION = "invocation"


def _scope(value: Scope | str) -> Scope:
    if isinstance(value, Scope):
        return value
    if type(value) is not str:
        raise TypeError("Provider scope must be a Scope member or its string value.")
    try:
        return Scope(value)
    except ValueError:
        raise ValueError("Provider scope must be 'singleton' or 'invocation'.") from None


def _return_annotation(func: Callable[..., Any], target: Callable[..., Any], name: str) -> Any:
    # Parameter contracts belong to graph compilation. Isolate the return
    # annotation so an unrelated parameter need not resolve at decoration.
    try:
        annotation = inspect.signature(func, annotation_format=Format.FORWARDREF).return_annotation
        if annotation is not inspect.Signature.empty:
            if inspect.isclass(target):
                target = target.__new__ if target.__new__ is not object.__new__ else target.__init__
            elif not inspect.isroutine(target):
                target = target.__call__
            owner = inspect.unwrap(target)
            hints = SimpleNamespace(
                __annotations__={"return": annotation},
                __type_params__=getattr(owner, "__type_params__", ()),
            )
            return get_type_hints(
                hints, globalns=getattr(owner, "__globals__", {}), include_extras=True
            )["return"]
    except Exception as error:
        raise TypeError(f"Provider {name} cannot resolve its return annotation: {error}") from error
    raise TypeError(f"Provider {name} must declare a return type hint.")


class ProviderType(enum.Enum):
    """The type of the provider callable."""

    SYNC_FUNCTION = "sync_function"
    ASYNC_FUNCTION = "async_function"
    SYNC_GENERATOR = "sync_generator"
    ASYNC_GENERATOR = "async_generator"


@frozen_slots_dataclass
class ProviderDefinition:
    """Immutable definition of a provider and its scope."""

    func: Callable[..., Any]
    scope: Scope
    provider_type: ProviderType
    return_type: type

    def __post_init__(self) -> None:
        if not isinstance(self.scope, Scope):
            object.__setattr__(self, "scope", _scope(self.scope))
        if isinstance(self.return_type, (str, ForwardRef)):
            raise TypeError("Provider return annotation must resolve to a type.")

    @classmethod
    def from_callable(cls, func: Callable[..., Any], scope: Scope | str) -> ProviderDefinition:
        scope = _scope(scope)
        # Partials preserve the wrapped callable's execution kind. Calling an
        # instance dispatches to its type's __call__; inspect that implementation
        # without replacing the registered callable or its bound arguments.
        # A class is a constructor here, not a call to one of its instances.
        target = func
        while isinstance(target, partial):
            target = target.func
        call_method = None
        if not inspect.isclass(target) and callable(target):
            call_method = type(target).__call__
        if inspect.isasyncgenfunction(target) or inspect.isasyncgenfunction(call_method):
            provider_type = ProviderType.ASYNC_GENERATOR
        elif inspect.isgeneratorfunction(target) or inspect.isgeneratorfunction(call_method):
            provider_type = ProviderType.SYNC_GENERATOR
        elif inspect.iscoroutinefunction(target) or inspect.iscoroutinefunction(call_method):
            provider_type = ProviderType.ASYNC_FUNCTION
        else:
            provider_type = ProviderType.SYNC_FUNCTION

        func_name = getattr(func, "__name__", repr(func))
        return_type = _return_annotation(func, target, func_name)
        # Only a generator provider injects its yielded type. An ordinary
        # function can return the iterator itself as the dependency.
        is_generator = provider_type in (ProviderType.SYNC_GENERATOR, ProviderType.ASYNC_GENERATOR)
        origin = get_origin(return_type) or return_type
        if is_generator and origin in (Iterator, AsyncIterator, Generator, AsyncGenerator):
            args = get_args(return_type)
            if not args:
                raise TypeError(f"Provider {func_name} generator annotation must be parameterized.")
            return_type = args[0]

        return cls(
            func=func,
            scope=scope,
            provider_type=provider_type,
            return_type=return_type,
        )


def provider(
    *, scope: Scope | str = Scope.INVOCATION
) -> Callable[[Callable[..., Any]], ProviderDefinition]:
    """
    Decorator to mark a function or generator as a dependency provider.

    Use a Scope member or its exact string value, "singleton" or "invocation".
    Returns a ProviderDefinition which is statically compiled into the DI graph.
    """
    scope = _scope(scope)

    def decorator(func: Callable[..., Any]) -> ProviderDefinition:
        return ProviderDefinition.from_callable(func, scope)

    return decorator
