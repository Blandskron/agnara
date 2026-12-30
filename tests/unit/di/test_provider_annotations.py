"""Postponed provider annotations resolve in the callable's defining namespace."""

from __future__ import annotations

from collections.abc import AsyncIterator, Iterator
from functools import partial

import pytest

from agnara.di import provider


class Resource:
    pass


def create(label: str) -> Resource:
    raise AssertionError("declaration must not run the factory")


class Factory:
    def __call__(self, label: str) -> Iterator[Resource]:
        yield Resource()

    async def stream(self) -> AsyncIterator[Resource]:
        yield Resource()


@pytest.mark.parametrize(
    "factory",
    [create, partial(create, "item"), Factory(), partial(Factory(), "item"), Factory().stream],
)
def test_postponed_annotations_identify_the_injected_type(factory):
    assert provider()(factory).return_type is Resource


def test_returned_iterator_is_the_resource_for_an_ordinary_function():
    @provider()
    def make_iterator() -> Iterator[Resource]:
        return iter([Resource()])

    assert make_iterator.return_type == Iterator[Resource]


@pytest.mark.parametrize("annotation", ["UnknownResource", "Iterator[UnknownResource]"])
def test_unresolved_return_fails_at_declaration(annotation):
    def broken() -> Resource:
        raise AssertionError("declaration must not run the factory")

    broken.__annotations__["return"] = annotation
    with pytest.raises(TypeError, match=r"broken.*return.*UnknownResource"):
        provider()(broken)
