from collections.abc import AsyncGenerator, AsyncIterator, Generator, Iterator

import pytest

from agnara.di import ProviderDefinition, ProviderType, Scope, provider


def test_sync_function_provider():
    @provider(scope=Scope.SINGLETON)
    def provide_int() -> int:
        return 42

    assert provide_int.scope == Scope.SINGLETON
    assert provide_int.provider_type == ProviderType.SYNC_FUNCTION
    assert provide_int.return_type is int


def test_async_function_provider():
    @provider()
    async def provide_str() -> str:
        return "hello"

    assert provide_str.scope == Scope.INVOCATION
    assert provide_str.provider_type == ProviderType.ASYNC_FUNCTION
    assert provide_str.return_type is str


def test_sync_generator_provider():
    @provider()
    def provide_float() -> Iterator[float]:
        yield 3.14

    assert provide_float.provider_type == ProviderType.SYNC_GENERATOR
    assert provide_float.return_type is float


def test_async_generator_provider():
    @provider()
    async def provide_bytes() -> AsyncIterator[bytes]:
        yield b"data"

    assert provide_bytes.provider_type == ProviderType.ASYNC_GENERATOR
    assert provide_bytes.return_type is bytes


def test_generator_class_provider():
    @provider()
    def provide_bool() -> Generator[bool]:
        yield True

    assert provide_bool.provider_type == ProviderType.SYNC_GENERATOR
    assert provide_bool.return_type is bool


def test_async_generator_class_provider():
    @provider()
    async def provide_list() -> AsyncGenerator[list]:
        yield []

    assert provide_list.provider_type == ProviderType.ASYNC_GENERATOR
    assert provide_list.return_type is list


def test_provider_missing_return_type():
    with pytest.raises(TypeError, match="must declare a return type hint"):

        @provider()
        def bad_provider():
            return 1


def _provide_int() -> int:
    return 1


@pytest.mark.parametrize("scope", list(Scope))
def test_string_scope_is_normalized_to_the_enum_member(scope):
    assert provider(scope=scope.value)(_provide_int).scope is scope
    assert ProviderDefinition.from_callable(_provide_int, scope.value).scope is scope


@pytest.mark.parametrize(
    ("value", "error"),
    [("SINGLETON", ValueError), ("invocation ", ValueError), (None, TypeError), (1, TypeError)],
)
def test_invalid_scope_is_rejected_at_declaration(value, error):
    with pytest.raises(error, match="scope"):
        provider(scope=value)
    with pytest.raises(error, match="scope"):
        ProviderDefinition.from_callable(_provide_int, value)
    with pytest.raises(error, match="scope"):
        ProviderDefinition(_provide_int, value, ProviderType.SYNC_FUNCTION, int)


def test_forward_reference_inside_an_iterator_is_resolved():
    def values() -> Iterator[int]:
        yield 1

    values.__annotations__["return"] = Iterator["int"]
    assert provider()(values).return_type is int
