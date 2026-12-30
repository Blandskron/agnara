"""Process-local coordination for direct invocations sharing one store (ADR 0105)."""

from __future__ import annotations

from threading import RLock
from weakref import ReferenceType, ref

from agnara.capability.identity import CapabilityId
from agnara.execution.idempotency import (
    IdempotencyConflictError,
    IdempotencyInvocation,
    IdempotencyStorageError,
    IdempotencyStore,
    InMemoryIdempotencyStore,
    _selector,
)

__all__: list[str] = []

_MAX_EXTERNAL_SELECTORS = 1024
_MAX_RETAINED_STORES = 1024


class _Pending:
    """Selectors currently executing or awaiting reconciliation, never receipts."""

    def __init__(self, store: IdempotencyStore) -> None:
        self.limit = (
            store._max_entries
            if isinstance(store, InMemoryIdempotencyStore)
            else _MAX_EXTERNAL_SELECTORS
        )
        self.selectors: dict[tuple[CapabilityId, str, str], bytes] = {}
        identity = id(store)

        def discard(owner: ReferenceType[IdempotencyStore]) -> None:
            with _lock:
                current = _pending.get(identity)
                if current is not None and current.owner is owner:
                    del _pending[identity]

        # Store equality and hashing are application-defined. Track object identity
        # even for unhashable stores. A slots-only owner without weak references
        # must remain alive while unresolved to prevent reuse of its identity.
        self.owner: ReferenceType[IdempotencyStore] | IdempotencyStore
        try:
            self.owner = ref(store, discard)
        except TypeError:
            if len(_pending) >= _MAX_RETAINED_STORES:
                raise IdempotencyStorageError(
                    "direct idempotency owner capacity exhausted"
                ) from None
            self.owner = store

    def belongs_to(self, store: IdempotencyStore) -> bool:
        return self.owner is store or (
            isinstance(self.owner, ReferenceType) and self.owner() is store
        )


# One short critical section for each acquire/release and store finalization.
# No application callback, await, serialization or store operation runs inside.
_lock = RLock()
_pending: dict[int, _Pending] = {}


class DirectAttempt:
    """Hold exclusion across claim, telemetry, handler work and publication."""

    def __init__(self, configured: IdempotencyInvocation) -> None:
        self._store = configured.store
        self._scope = configured.scope
        self._acquired = False
        self.unconfirmed = False

    def acquire(self) -> bool:
        """Return False for a matching competitor, who may still read a receipt."""
        identity = id(self._store)
        selector = _selector(self._scope)
        with _lock:
            pending = _pending.get(identity)
            if pending is None or not pending.belongs_to(self._store):
                pending = _pending[identity] = _Pending(self._store)
            previous = pending.selectors.get(selector)
            if previous is not None:
                if previous != self._scope.fingerprint:
                    raise IdempotencyConflictError()
                return False
            if len(pending.selectors) >= pending.limit:
                raise IdempotencyStorageError("direct idempotency capacity exhausted")
            pending.selectors[selector] = self._scope.fingerprint
            self._acquired = True
            return True

    def release(self) -> None:
        if not self._acquired or self.unconfirmed:
            return
        identity = id(self._store)
        with _lock:
            pending = _pending[identity]
            del pending.selectors[_selector(self._scope)]
            if not pending.selectors:
                del _pending[identity]
            self._acquired = False
