"""Run synthetic Python -> Node and Node -> Python conformance checks offline."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from unittest import TestCase

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from offers import Reader, encode, publish, tombstone

test = TestCase()
sample = json.loads((HERE / "example.json").read_bytes())
source, h, expected = (sample[key] for key in ("input", "approved", "expected"))
now, query, owner, issuer = sample["now"], sample["query"], sample["owner"], h[1]
records, invalid, sequences = [], [], []


def change(row, index, value):
    out = deepcopy(row)
    out[index] = value
    return out


def install(head, wire, result=1, at=now):
    return ["install", [head, at, wire.hex()], result]


def read(head, result=None, q=query, at=now):
    return ["read", [head, at, *q], result]


def packet(record):
    # Build the control separately, even when deliberately approving malformed content.
    seller, zone, rev, issued, until, _, _, items, shipping = record
    body = [issued, shipping, items]
    parts = ["D", seller, zone, rev, h[4], ""]
    digest = sha256(encode([*parts, until, 0, body])).hexdigest()
    head = [*parts, digest, until, 0]
    obj = {"profile": "urn:displaygent:unit-offer-kr", "version": "r1", "head": head, "body": body}
    return head, encode(obj)


def output(record, total, answer):
    sku, at, ref, details, values = record[7][0]
    return [issuer, "kr", record[2], sku, at, ref, record[8], details, values, total, answer, 0]


def valid(record):
    head, wire = packet(record)
    published = encode(publish(record))
    test.assertEqual(published, wire)
    records.append(record)
    return head, published


approved, wire = valid(source)
test.assertEqual(approved, h)
test.assertEqual(output(source, 15000, "yes"), expected)
test.assertRaises(ValueError, Reader, issuer, issuer)
sequences.append([
    read(h), install(h, wire), read(h, expected), install(h, wire, None),
    read(h, change(expected, 10, "no"), change(query, 2, 14999)),
    read(h, None, change(query, 0, "other")), read(h, None, change(query, 1, "red")),
    read(h, None, change(query, 2, True)), read(h, None, change(query, 2, -1)),
    read(h, None, at=now-1), read(h, expected),
    ["advance", [h, h[7]], "expired"], read(h, None, at=h[7]), read(h)
])

for p, fee, stock, total, answer in [
    (0, 0, 1, 0, "yes"), (12000, 3000, 0, 15000, "no"),
    (4294967295, 4294967295, 1, 8589934590, "no"),
    (15001, "?", "?", "?", "no"), ("?", 15001, 1, "?", "no"),
    ("?", "?", 0, "?", "no"),
    *[(m, 0, 1, "?", "hold") for m in "_?~!"],
    *[(0, m, 1, "?", "hold") for m in "_?~!"],
    *[(0, 0, m, 0, "hold") for m in "_?~!"]
]:
    record = deepcopy(source)
    record[7][0][4][3:] = [p, fee, stock]
    head, raw = valid(record)
    sequences.append([install(head, raw), read(head, output(record, total, answer))])

# Invalid input must be rejected even when the host has mistakenly pinned its exact digest.
for index, value in [(7, source[7]*2), (7, []), (8, " bad"), (3, now-86400), (4, now+86400)]:
    invalid.append(change(source, index, value))
for index, value in [(1, now+1), (2, ""), (3, ["detail"]), (4, [])]:
    invalid.append(change(source, 7, [change(source[7][0], index, value)]))
for index, value in [(0, "가"*86), (1, "a|b"), (2, "JPY"), (3, True), (4, -1), (5, 2)]:
    bad = deepcopy(source)
    bad[7][0][4][index] = value
    invalid.append(bad)
for bad in invalid:
    head, raw = packet(bad)
    sequences.append([install(head, raw, None)])
invalid.extend(change(source, i, v) for i, v in [(1, "jp"), (2, 0), (5, 1), (6, [["x", "p"]])])
for bad in invalid:
    test.assertRaises(ValueError, publish, bad)

for raw in [b"", b"\xff", b"\xef\xbb\xbf"+wire, wire+b"\n", wire[:1]+b'"version":"r1",'+wire[1:],
            wire.replace(b'"kr"', b'"jp"'), wire.replace(b'"r1"', b'"r2"'),
            wire.replace(b'offer-kr', b'offer'), wire.replace(b'12000', b'12001'),
            wire.replace(b'12000', b'12000.0'), wire.replace(b'12000', b'12e3'),
            wire.replace(b',0]', b',-0]'), wire.replace(b'"body"', b'"extra":[],"body"')]:
    sequences.append([install(h, raw, None)])
for index, value in [(0, "J"), (1, "other"), (2, "gb"), (3, 0), (4, "0"*64), (5, "1"*64),
                     (6, "2"*64), (7, now), (8, 1), (8, False)]:
    sequences.append([install(change(h, index, value), wire, None)])
sequences.append([install(h, wire, None, at=now-1), install(h, wire)])

higher, update = valid(change(source, 2, 2))
next_head, replacement = valid(change(source, 2, 3))
withdrawn = ["D", issuer, "kr", 2, h[4], "", "", 0, 0]
sequences.extend([
    [install(h, wire), install(higher, wire, None), read(h), read(higher),
     install(higher, update), read(higher, change(expected, 2, 2))],
    [install(h, wire), ["advance", [change(h, 6, "f"*64), now], None], read(h),
     install(h, wire, None), install(higher, update), read(higher, change(expected, 2, 2))],
    [install(h, wire), ["tombstone", [issuer, 2], withdrawn], ["advance", [withdrawn, now], "revoked"],
     read(h), read(withdrawn), install(withdrawn, wire, None), install(next_head, replacement),
     read(next_head, change(expected, 2, 3))]
])

# Node consumes Python packets, then returns its own encoded bytes for the Python receiver.
payload = dict(owner=owner, issuer=issuer, records=records, invalid=invalid, sequences=sequences)
node = subprocess.check_output(["node", str(HERE / "test.mjs")], input=encode(payload), timeout=60)
sent = [encode(publish(r)).hex() for r in records]
returned = json.loads(node)
test.assertEqual(returned, sent)
peer = dict(zip(sent, returned, strict=True))
for steps in sequences:
    receiver = Reader(owner, issuer)
    operations = dict(advance=receiver.advance, read=receiver.read, install=receiver.install, tombstone=tombstone)
    for name, args, want in steps:
        if name == "install":
            args = [*args[:2], bytes.fromhex(peer.get(args[2], args[2]))]
        if want is None:
            test.assertRaises(ValueError, operations[name], *args)
        else:
            test.assertEqual(operations[name](*args), want)
print(f"KR Python <-> Node OK. {len(records)} packets, {len(invalid)} invalid records, "
      f"{sum(map(len, sequences))} receiver steps per implementation.")

