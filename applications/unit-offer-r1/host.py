"""Local, synchronous host for approved unit-offer lookups. See HOST.md."""

import json
import sqlite3
from contextlib import closing
from copy import copy
from dataclasses import dataclass, field
from os import fspath
from pathlib import Path
from threading import RLock
from typing import Callable

import offers


class Unavailable(Exception):
    """A lookup, delivery or control update could not be accepted."""

    def __init__(self):
        super().__init__("facts unavailable")


@dataclass
class _Checkpoint:
    head: list | None = None
    now: int = 0
    quarantined: bool = False
    map_until: int = 0
    binding: bytes = b""
    body: bytes = b""

    def observe(self, head, now):
        # Reader validated the route, complete head and time before this call.
        if now < self.now:
            raise Unavailable()
        self.now = now
        previous = self.head
        if previous and now >= previous[7]:
            self.body = b""
        if now >= self.map_until:
            self.binding, self.map_until = b"", 0
        if previous and head[3] < previous[3]:
            raise Unavailable()
        if previous and head[3] == previous[3]:
            if head != previous or self.quarantined:
                self.quarantined = True
                self.binding, self.map_until, self.body = b"", 0, b""
                raise Unavailable()
            return
        self.head, self.quarantined, self.body = head.copy(), False, b""
        if not previous or head[5] != previous[5] or head[7] > self.map_until:
            self.binding, self.map_until = b"", 0


@dataclass(frozen=True)
class Host:
    """Bind a trusted local database and current(owner, issuer, zone) callback."""

    path: str | Path
    owner: str
    issuer: str
    zone: str
    current: Callable
    codec: object = None
    _memo: tuple | None = field(default=None, init=False, repr=False, compare=False)
    _lock: RLock = field(default_factory=RLock, init=False, repr=False, compare=False)

    def __post_init__(self):
        if fspath(self.path) in ("", ":memory:") or not callable(self.current):
            raise ValueError("expected a persistent path and an approval provider")
        object.__setattr__(self, "path", Path(self.path).resolve())
        if self.codec is None:
            object.__setattr__(self, "codec", offers.DGT)
        offers.Reader(self.owner, self.issuer, self.zone, self.codec)

    def advance(self):
        """Observe the current approval even without a delivery."""
        return self._run("advance")

    def install(self, binding, body):
        """Accept a complete delivery only under independent host approval."""
        return self._run("install", binding, body)

    def read(self, sku, variant, cap):
        """Read a single reviewed item for a reader-facing tool."""
        return self._run("read", sku, variant, cap)

    def read_many(self, queries):
        """Read 1..24 distinct [sku, variant, cap] queries as one local snapshot."""
        return self._run("read_many", queries)

    def _consult(self, state):
        try:
            head, now = self.current(self.owner, self.issuer, self.zone)
        except Exception:
            raise Unavailable() from None
        reader = offers.Reader(self.owner, self.issuer, self.zone, self.codec)
        status = reader.advance(head, now)
        state.observe(head, now)
        return reader, status

    def _key(self, state):
        return (self.owner, self.issuer, self.zone, self.codec.format, tuple(state.head),
                state.map_until, state.binding, state.body)

    @staticmethod
    def _batch(reader, head, now, queries):
        if type(queries) is not list or not 1 <= len(queries) <= 24:
            raise Unavailable()
        rows, seen = [], set()
        for query in queries:
            if type(query) is not list or len(query) != 3:
                raise Unavailable()
            sku, variant, cap = query
            row = reader.read(head, now, sku, variant, cap)
            if (sku, variant) in seen:
                raise Unavailable()
            seen.add((sku, variant))
            rows.append(row)
        return rows

    def _apply(self, state, action, args, memo):
        reader, status = self._consult(state)
        head, now = state.head, state.now
        if action == "install":
            binding, body = args
            if state.body or type(binding) is not bytes or (state.binding and binding):
                raise Unavailable()
            wire = state.binding or binding
            count = reader.install(head, now, wire, body)
            if binding:
                state.map_until, _ = self.codec.decode(binding, self.owner, self.issuer, now, head[5])
            state.binding, state.body = wire, body
            return count, reader

        # The private snapshot is read-only. Advance a copy's clock so the
        # committed memo stays unchanged until this operation also commits.
        if state.body:
            if memo and memo[0] == self._key(state):
                reader = copy(memo[1])
            else:
                reader.install(head, now, state.binding, state.body)
        if action == "advance":
            return (reader.advance(head, now) if state.body else status), reader
        if action == "read_many":
            result = self._batch(reader, head, now, args[0])
        else:
            result = reader.read(head, now, *args)
        self._consult(state)
        if state.head != head or not state.body:
            raise Unavailable()
        return result, reader

    def _run(self, action, *args):
        # A failed operation leaves no memo. Serialize through the SQLite
        # commit, including publication to other threads sharing this Host.
        with self._lock:
            memo = self._memo
            object.__setattr__(self, "_memo", None)
            result, approved = self._transaction(action, args, memo)
            object.__setattr__(self, "_memo", approved)
            return result

    def _transaction(self, action, args, memo):
        route = (self.owner, self.issuer, self.zone, self.codec.format)
        try:
            with closing(sqlite3.connect(self.path, isolation_level=None)) as db, db:
                db.execute("PRAGMA synchronous = FULL")
                db.execute("BEGIN IMMEDIATE")
                db.execute("""CREATE TABLE IF NOT EXISTS unit_offer_r1 (
                    owner TEXT, issuer TEXT, zone TEXT, format TEXT,
                    head TEXT, clock INTEGER, quarantined INTEGER,
                    map_until INTEGER, binding BLOB, body BLOB,
                    PRIMARY KEY (owner, issuer, zone, format))""")
                row = db.execute("""SELECT head, clock, quarantined, map_until, binding, body
                    FROM unit_offer_r1 WHERE owner=? AND issuer=? AND zone=? AND format=?""",
                    route).fetchone()
                state = _Checkpoint(json.loads(row[0]), *row[1:]) if row else _Checkpoint()
                try:
                    result, reader = self._apply(state, action, args, memo)
                except (ValueError, Unavailable):
                    # Commit the observed head and clock even when delivery,
                    # authorization recheck or lookup failed.
                    result = None
                if state.head is not None:
                    saved = (json.dumps(state.head), state.now, state.quarantined,
                             state.map_until, state.binding, state.body)
                    if saved != row:
                        db.execute("""INSERT OR REPLACE INTO unit_offer_r1
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""", (*route, *saved))
        except (sqlite3.Error, ValueError):
            raise Unavailable() from None
        if result is None:
            raise Unavailable()
        return result, (self._key(state), reader) if state.body else None
