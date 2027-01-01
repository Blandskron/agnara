import asyncio
from collections.abc import AsyncIterator, Iterator

import pytest

from agnara.di import DIContainer, DIRegistry, Scope, compile_dag, provider
from agnara.errors import InvocationError


def consume(value: int) -> None:
    pass


@pytest.mark.parametrize("fail", [False, True])
def test_shutdown_is_final_even_if_teardown_fails(fail):
    events = []
    error = RuntimeError("teardown failed")

    @provider(scope="singleton")
    def resource() -> Iterator[int]:
        events.append("open")
        yield 1
        events.append("close")
        if fail:
            raise error

    async def run():
        registry = DIRegistry()
        registry.bind(int, resource)
        dag = compile_dag(registry, [consume])
        container = DIContainer(registry)
        for _ in range(2):
            async with container.resolve_dependencies(consume, dag) as kwargs:
                assert kwargs == {"value": 1}
        assert events == ["open"]

        if fail:
            with pytest.raises(RuntimeError) as caught:
                await container.aclose()
            assert caught.value is error
        else:
            await container.aclose()
        assert container.singleton_cache == {}
        await container.aclose()
        for dependencies in (dag, {}):
            with pytest.raises(InvocationError, match="closed"):
                async with container.resolve_dependencies(consume, dependencies):
                    pytest.fail("entered a closed container")
        assert events == ["open", "close"]

    asyncio.run(run())


def test_shutdown_isolates_teardowns_and_reports_all_errors_in_reverse_order():
    events = []
    errors = (ValueError("outer"), RuntimeError("inner"))

    @provider(scope=Scope.SINGLETON)
    def base() -> Iterator[str]:
        yield "base"
        events.append("base")

    @provider(scope=Scope.SINGLETON)
    async def middle(name: str) -> AsyncIterator[bytes]:
        yield name.encode()
        events.append("middle")
        raise errors[1]

    @provider(scope=Scope.SINGLETON)
    def outer(data: bytes) -> Iterator[int]:
        yield len(data)
        events.append("outer")
        raise errors[0]

    async def run():
        registry = DIRegistry()
        registry.bind(str, base)
        registry.bind(bytes, middle)
        registry.bind(int, outer)
        container = DIContainer(registry)
        dag = compile_dag(registry, [consume])
        async with container.resolve_dependencies(consume, dag) as kwargs:
            assert kwargs["value"] == 4

        with pytest.raises(ExceptionGroup) as caught:
            await container.aclose()
        assert caught.value.exceptions == errors
        assert not container.singleton_cache
        await container.aclose()
        assert events == ["outer", "middle", "base"]

    asyncio.run(run())


def test_close_requires_drained_calls_including_construction_and_invocation_cleanup():
    async def run():
        registry = DIRegistry()
        container = DIContainer(registry)
        opening = asyncio.Event()
        resume = asyncio.Event()
        events = []

        @provider(scope=Scope.SINGLETON)
        async def resource() -> AsyncIterator[str]:
            opening.set()
            await resume.wait()
            yield "pool"
            events.append("closed")

        @provider()
        async def session(pool: str) -> AsyncIterator[int]:
            yield len(pool)
            with pytest.raises(InvocationError, match="active"):
                await container.aclose()
            events.append("released")

        registry.bind(str, resource)
        registry.bind(int, session)
        dag = compile_dag(registry, [consume])

        async def use():
            async with container.resolve_dependencies(consume, dag) as kwargs:
                assert kwargs["value"] == 4
                with pytest.raises(InvocationError, match="active"):
                    await container.aclose()

        async with asyncio.TaskGroup() as tasks:
            tasks.create_task(use())
            await opening.wait()
            with pytest.raises(InvocationError, match="active"):
                await container.aclose()
            resume.set()
        await container.aclose()
        assert events == ["released", "closed"]

    asyncio.run(asyncio.wait_for(run(), timeout=5))


@pytest.mark.parametrize("pool_fails", [False, True])
def test_cancelled_shutdown_stays_closed_and_finishes_remaining_teardowns(pool_fails):
    async def run():
        closing = asyncio.Event()
        events = []
        failure = RuntimeError("pool teardown failed")

        @provider(scope=Scope.SINGLETON)
        def pool() -> Iterator[str]:
            yield "pool"
            events.append("pool")
            if pool_fails:
                raise failure

        @provider(scope=Scope.SINGLETON)
        async def resource(name: str) -> AsyncIterator[int]:
            yield len(name)
            events.append("resource")
            closing.set()
            await asyncio.Event().wait()

        registry = DIRegistry()
        registry.bind(str, pool)
        registry.bind(int, resource)
        container = DIContainer(registry)
        dag = compile_dag(registry, [consume])
        async with container.resolve_dependencies(consume, dag):
            pass

        async with asyncio.TaskGroup() as tasks:
            shutdown = tasks.create_task(container.aclose())
            await closing.wait()
            with pytest.raises(InvocationError, match="in progress"):
                await container.aclose()
            with pytest.raises(InvocationError, match="closed"):
                async with container.resolve_dependencies(consume, dag):
                    pytest.fail("resolved a resource during teardown")
            shutdown.cancel()
            with pytest.raises(asyncio.CancelledError) as cancelled:
                await shutdown
            if pool_fails:
                cause = cancelled.value.__cause__
                assert isinstance(cause, ExceptionGroup)
                assert cause.exceptions == (failure,)
        assert not container.singleton_cache
        await container.aclose()
        assert events == ["resource", "pool"]
        with pytest.raises(InvocationError, match="closed"):
            async with container.resolve_dependencies(consume, dag):
                pytest.fail("reopened after cancellation")

    asyncio.run(asyncio.wait_for(run(), timeout=5))
