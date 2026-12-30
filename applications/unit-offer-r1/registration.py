"""Seller-side projection of an independently reviewed local-column snapshot."""
from hashlib import sha256
import json
from offers import DGT, publish, Reader


def _expect(condition):
    if not condition:
        raise ValueError("unapproved registration")


def register(source, approved, reviewer, now, *, native=True, codec=DGT):
    """Return a proposed packet. The receiving host must independently admit its head."""
    _expect(type(source) is bytes and 0 < len(source) <= 131072)
    _expect(type(approved) is str and sha256(source).hexdigest() == approved)
    _expect(type(native) is bool)
    try:
        record = json.loads(source.decode("utf-8"))
    except (RecursionError, ValueError):
        raise ValueError("invalid registration") from None
    _expect(type(record) is list and len(record) == 9)
    _expect(json.dumps(record, ensure_ascii=False, separators=(",", ":")).encode("utf-8") == source)
    issuer, zone, rev, issued, until, expiry, columns, rows, shipping = record
    _expect(type(columns) is list and len(columns) in (0, 6))
    _expect(type(rows) is list and 1 <= len(rows) <= 24)
    codes = list("tvcpfs")
    order = codes
    if columns:
        _expect(all(type(c) is list and len(c) == 2 and type(c[1]) is str for c in columns))
        order = [c[1] for c in columns]
        _expect(set(order) == set(codes))
    canonical = []
    for row in rows:
        _expect(type(row) is list and len(row) == 5 and type(row[4]) is list and len(row[4]) == 6)
        canonical.append(row[:4] + [[row[4][order.index(k)] for k in codes]])
    packet = publish([*record[:7], canonical, shipping], codec)
    _expect(json.loads(packet["body"])[2] == rows)
    check = Reader(reviewer, issuer, zone, codec)
    check.install(packet["head"], now, packet["binding"], packet["body"])
    if native and columns:
        return publish([issuer, zone, rev, issued, until, 0, [], canonical, shipping], codec)
    return packet
