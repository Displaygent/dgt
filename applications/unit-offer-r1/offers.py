"""Read-only single-offer exchange. The host supplies authenticated heads and time."""

import hashlib
import json
import re
from pathlib import Path

from standard import shared_meanings


PIN = "da41443e842cce56cefd5db131925abfb70f564be1d1bb1e98a26cdd645dbd62"
_DOMAIN = "unit-offer.field"
_BOOK = Path(__file__).with_name("book.json").read_bytes()
_CODES = ("t", "v", "c", "p", "f", "s")
_CURRENCY = {"gb": "GBP", "jp": "JPY", "au": "AUD"}
_ATOM = re.compile(r"[A-Za-z0-9][A-Za-z0-9._/-]{0,47}")
_HEX = re.compile(r"[0-9a-f]{64}")
_FORBIDDEN = re.compile(r"[\x00-\x1f\x7f-\x9f\u2028\u2029\ud800-\udfff|]")


def _require(ok):
    if not ok:
        raise ValueError("invalid offer exchange")


def _book():
    # Keep only immutable bytes between calls. The standard takes nested lists.
    return json.loads(_BOOK.decode("utf-8"))


_require(shared_meanings.pin(_book()) == PIN)


def _array(value, size):
    _require(type(value) is list and len(value) == size)
    return value


def _uint(value, minimum=0):
    _require(type(value) is int and minimum <= value <= 4294967295)


def _atom(value):
    _require(type(value) is str and _ATOM.fullmatch(value))


def _text(value, limit):
    _require(type(value) is str and 0 < len(value) <= limit)
    _require(value == value.strip(" ") and not _FORBIDDEN.search(value))
    _require(len(value.encode("utf-8")) <= limit)


def _route(issuer, zone):
    _atom(issuer)
    _require(type(zone) is str and zone in _CURRENCY)


def _hex(value):
    _require(type(value) is str and _HEX.fullmatch(value))


def _codec(codec):
    _require(type(codec.format) is str and codec.format in ("D", "J"))
    _hex(codec.bookPin)


def _canonical(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def _hash(wire):
    return hashlib.sha256(wire).hexdigest()


def _wire(data):
    _require(type(data) is bytes and 0 < len(data) <= 65536)


def _parse(data):
    _wire(data)
    try:
        return json.loads(data.decode("utf-8"))
    except (ValueError, RecursionError):
        raise ValueError("invalid offer encoding") from None


def _receipt(issuer, name, code):
    return _hash(_canonical([issuer, _DOMAIN, name, code]))


class DGT:
    """DGT shared-meanings binding for the fixed offer book."""

    format = "D"
    bookPin = PIN

    @staticmethod
    def encode(issuer, mapUntil, columns):
        terms = [["zxx", name, code, issuer, _receipt(issuer, name, code)]
                 for name, code in columns]
        return shared_meanings.issue(_book(), issuer, _DOMAIN, mapUntil, terms)

    @staticmethod
    def decode(bindingBytes, owner, issuer, now, approvedMapHash):
        binding = _parse(bindingBytes)
        _require(type(binding) is dict)
        expires = binding.get("until")
        _uint(expires, 1)
        context = {
            "owner": owner, "issuer": issuer, "domain": _DOMAIN, "book": PIN,
            "version": "r1", "at": now, "until": expires, "hash": approvedMapHash,
            "sources": {issuer: ["zxx"]}, "known": [], "seen": [],
        }
        triples = shared_meanings.check(bindingBytes, _book(), context)
        columns = []
        for (_, name, code), term in zip(triples, binding["terms"], strict=True):
            _require(term[4] == _receipt(issuer, name, code))
            columns.append([name, code])
        return [expires, columns]


def _order(columns):
    """For each local position, give its canonical index."""
    _array(columns, 6)
    names, order = set(), []
    for pair in columns:
        name, code = _array(pair, 2)
        _atom(name)
        _require(name not in names and type(code) is str and code in _CODES)
        names.add(name)
        order.append(_CODES.index(code))
    _require(len(set(order)) == 6)
    return tuple(order)


def _values(values, zone):
    title, variant, currency, price, fee, stock = _array(values, 6)
    _text(title, 256)
    _atom(variant)
    _require(type(currency) is str and currency == _CURRENCY[zone])
    for value in (price, fee, stock):
        if type(value) is str:
            _require(value in ("_", "?", "~", "!"))
        else:
            _uint(value)
    _require(type(stock) is str or stock <= 1)


def _snapshot(body, zone, until, order, *, sending):
    issued, shipping, items = _array(body, 3)
    _uint(issued)
    _require(issued < until <= issued + 86400)
    _text(shipping, 512)
    _require(type(items) is list and 1 <= len(items) <= 24)
    seen, rows = set(), []
    for item in items:
        sku, observed, source, details, values = _array(item, 5)
        _atom(sku)
        _require(sku not in seen)
        seen.add(sku)
        _uint(observed)
        _require(observed <= issued and until <= observed + 86400)
        _text(source, 512)
        _require(type(details) is list and len(details) <= 8)
        for detail in details:
            _text(detail, 256)
        _require(len(set(details)) == len(details))
        _array(values, 6)
        if sending:
            _values(values, zone)
            converted = [values[index] for index in order]
        else:
            converted = [None] * 6
            for index, value in zip(order, values):
                converted[index] = value
            _values(converted, zone)
        rows.append([sku, observed, source, details, converted])
    return [issued, shipping, rows]


def _body_hash(head, body):
    return _hash(_canonical([*head[:6], *head[7:], body]))


def tombstone(issuer, zone, revision, codec=DGT):
    _codec(codec)
    _route(issuer, zone)
    _uint(revision, 1)
    return [codec.format, issuer, zone, revision, codec.bookPin, "", "", 0, 0]


def publish(input, codec=DGT):
    issuer, zone, revision, issued, until, expires, columns, items, shipping = _array(input, 9)
    head = tombstone(issuer, zone, revision, codec)
    _uint(until, 1)
    _uint(expires)
    _require(type(columns) is list)
    if columns:
        _require(until <= expires)
        order = _order(columns)
        binding = codec.encode(issuer, expires, columns)
        _wire(binding)
        head[5] = _hash(binding)
    else:
        _require(expires == 0)
        order, binding = range(6), b""
    body = _snapshot([issued, shipping, items], zone, until, order, sending=True)
    wire = _canonical(body)
    _wire(wire)
    head[7] = until
    head[6] = _body_hash(head, body)
    return {"head": head, "binding": binding, "body": wire}


class Reader:
    """Single-writer in-memory view. Authentication and restart recovery are external."""

    __slots__ = ("__owner", "__issuer", "__zone", "__codec", "_head", "_clock",
                 "_quarantine", "_mapping", "_snapshot")

    def __init__(self, owner, issuer, zone, codec=DGT):
        _codec(codec)
        _route(issuer, zone)
        _atom(owner)
        _require(owner != issuer)
        self.__owner, self.__issuer, self.__zone, self.__codec = owner, issuer, zone, codec
        self._clock = 0
        self._head = self._mapping = self._snapshot = None
        self._quarantine = False

    def advance(self, head, now):
        fmt, issuer, zone, rev, pin, mapping, digest, until, auth = _array(head, 9)
        _require(type(fmt) is str and fmt == self.__codec.format)
        _require(type(issuer) is str and issuer == self.__issuer)
        _require(type(zone) is str and zone == self.__zone)
        _require(type(pin) is str and pin == self.__codec.bookPin)
        _uint(rev, 1)
        _uint(until)
        _require(type(auth) is int and auth == 0)
        _require(type(mapping) is str and type(digest) is str)
        if until:
            _hex(digest)
            if mapping:
                _hex(mapping)
        else:
            _require(mapping == digest == "")
        _uint(now)
        _require(now >= self._clock)
        self._clock = now
        previous = self._head
        if previous is not None:
            if now >= previous[7]:
                self._snapshot = None
            if self._mapping and now >= self._mapping[0]:
                self._mapping = None
            _require(rev >= previous[3])
            if rev == previous[3] and (self._quarantine or tuple(head) != previous):
                self._quarantine = True
                self._mapping = self._snapshot = None
                raise ValueError("conflicting offer revision")
        if previous is None or rev > previous[3]:
            self._snapshot = None
            if self._mapping and (mapping != previous[5] or until > self._mapping[0]):
                self._mapping = None
            self._head = tuple(head)
            self._quarantine = False
        if not until:
            return "revoked"
        if now >= until:
            return "expired"
        return "active" if self._snapshot else "pending"

    def install(self, head, now, binding, body):
        _require(self.advance(head, now) == "pending")
        _require(type(binding) is bytes)
        expected, digest, until = self._head[5:8]
        mapping = self._mapping
        if expected and mapping is None:
            _wire(binding)
            _require(_hash(binding) == expected)
            expires, columns = _array(self.__codec.decode(
                binding, self.__owner, self.__issuer, now, expected), 2)
            _uint(expires, 1)
            _require(until <= expires)
            mapping = (expires, _order(columns))
            _require(self.__codec.encode(self.__issuer, expires, columns) == binding)
        else:
            _require(not binding)
        order = mapping[1] if mapping else range(6)
        raw = _parse(body)
        snapshot = _snapshot(raw, self.__zone, until, order, sending=False)
        _require(snapshot[0] <= now and _canonical(raw) == body)
        _require(_body_hash(self._head, raw) == digest)
        self._mapping, self._snapshot = mapping, snapshot
        return len(snapshot[2])

    def read(self, head, now, sku, variant, cap):
        _require(self.advance(head, now) == "active")
        _atom(sku)
        _atom(variant)
        _uint(cap)
        _, shipping, rows = self._snapshot
        for key, observed, source, details, values in rows:
            if key != sku:
                continue
            _require(values[1] == variant)
            price, fee, stock = values[3:]
            known = [n for n in (price, fee) if type(n) is int]
            total = sum(known) if len(known) == 2 else "?"
            if stock == 0 or sum(known) > cap:
                decision = "no"
            elif total == "?" or type(stock) is str:
                decision = "hold"
            else:
                decision = "yes"
            return [self.__issuer, self.__zone, self._head[3], sku, observed,
                    source, shipping, details.copy(), values.copy(), total, decision, 0]
        raise ValueError("unavailable offer")
