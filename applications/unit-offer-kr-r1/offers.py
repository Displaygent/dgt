"""Read-only KR offer. Authenticate the current head independently on each operation."""
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "conformance"))
try:
    from shared_meanings import pin
finally:
    sys.path.pop(0)

PROFILE = "urn:displaygent:unit-offer-kr"
PIN = "c9235ceccdf1c867bb5894540e2a8efe9ff503136b482a0bbb32e7bce2f524ab"


def _require(ok):
    if not ok:
        raise ValueError("invalid or unavailable KR offer")


_require(pin(json.loads((HERE / "book.json").read_text("utf-8"))) == PIN)


def _array(v, size):
    _require(type(v) is list and len(v) == size)
    return v


def _uint(v, minimum=0):
    _require(type(v) is int and minimum <= v <= 4294967295)


def _atom(v):
    _require(type(v) is str and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._/-]{0,47}", v))


def _text(v, limit):
    _require(type(v) is str and 0 < len(v.encode("utf-8")) <= limit)
    _require(v == v.strip(" ") and not re.search(r"[\x00-\x1f\x7f-\x9f\u2028\u2029|]", v))


def encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def tombstone(issuer, revision):
    _atom(issuer)
    _uint(revision, 1)
    return ["D", issuer, "kr", revision, PIN, "", "", 0, 0]


def publish(record):
    issuer, zone, rev, issued, until, expires, columns, items, shipping = _array(record, 9)
    head = tombstone(issuer, rev)
    _uint(issued)
    _uint(until)
    _uint(expires)
    _require(zone == "kr" and expires == 0 and issued < until)
    _array(columns, 0)
    _text(shipping, 512)
    sku, observed, source, details, values = _array(_array(items, 1)[0], 5)
    _atom(sku)
    _uint(observed)
    _require(observed <= issued and until <= observed + 86400)
    _text(source, 512)
    _array(details, 0)
    title, variant, currency, price, fee, stock = _array(values, 6)
    _text(title, 256)
    _atom(variant)
    _require(currency == "KRW")
    for v in (price, fee, stock):
        if type(v) is str:
            _require(v in ("_", "?", "~", "!"))
        else:
            _uint(v)
    _require(type(stock) is str or stock <= 1)
    body = [issued, shipping, [[sku, observed, source, [], values.copy()]]]
    head[7] = until
    head[6] = hashlib.sha256(encode([*head[:6], until, 0, body])).hexdigest()
    return {"profile": PROFILE, "version": "r1", "head": head, "body": body}


class Reader:
    """A serialized stream. The host owns approval, current time and durable recovery."""

    def __init__(self, owner, issuer):
        _atom(owner)
        _atom(issuer)
        _require(owner != issuer)
        self._issuer = issuer
        self._clock = 0
        self._head = self._body = None
        self._quarantined = False

    def advance(self, head, now):
        fmt, issuer, zone, rev, book, mapping, digest, until, auth = _array(head, 9)
        _require((fmt, issuer, zone, book, mapping) == ("D", self._issuer, "kr", PIN, ""))
        _uint(rev, 1)
        _uint(auth)
        _uint(until)
        _uint(now, self._clock)
        _require(auth == 0 and type(digest) is str)
        _require(re.fullmatch("[a-f0-9]{64}", digest) if until else not digest)
        self._clock = now
        if self._head is None or rev > self._head[3]:
            self._head = tuple(head)
            self._quarantined = False
            self._body = None
        else:
            _require(rev == self._head[3])
            if self._head != tuple(head):
                self._quarantined = True
                self._body = None
        _require(not self._quarantined)
        if now >= until:
            self._body = None
            return "expired" if until else "revoked"
        return "active" if self._body else "pending"

    def install(self, head, now, wire):
        _require(self.advance(head, now) == "pending")
        _require(type(wire) is bytes and 0 < len(wire) <= 65536)
        try:
            packet = json.loads(wire.decode("utf-8"))
        except (ValueError, RecursionError):
            raise ValueError("invalid KR offer encoding") from None
        _require(type(packet) is dict)
        issued, shipping, items = _array(packet.get("body"), 3)
        checked = publish([self._issuer, "kr", head[3], issued, head[7], 0, [], items, shipping])
        _require(issued <= now and checked["head"][6] == head[6] and encode(checked) == wire)
        self._body = checked["body"]
        return 1

    def read(self, head, now, sku, variant, cap):
        _require(self.advance(head, now) == "active")
        _uint(cap)
        _, shipping, ((key, observed, source, _, values),) = self._body
        _require(sku == key and variant == values[1])
        price, fee, stock = values[3:]
        known = [v for v in (price, fee) if type(v) is int]
        total = sum(known) if len(known) == 2 else "?"
        if stock == 0 or sum(known) > cap:
            answer = "no"
        elif total == "?" or type(stock) is str:
            answer = "hold"
        else:
            answer = "yes"
        return [self._issuer, "kr", head[3], key, observed, source, shipping, [], values.copy(), total, answer, 0]

