"""Run python -B test.py. Only the research harness injects a second codec."""
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from offers import DGT, Reader, publish, tombstone


def packet(input, codec):
    data = publish(input, codec)
    return [data["head"], data["binding"].decode(), data["body"].decode()]


def deny(fn, label):
    try:
        fn()
    except (ValueError, TypeError, OverflowError, UnicodeError):
        return
    raise AssertionError(label)


def run(cases, control=None):
    passed = denials = 0
    for case in cases:
        codec = DGT if case["format"] == "D" else control
        if codec is None or codec.format != case["format"]:
            raise AssertionError("missing codec")
        obj = Reader(*case["route"], codec)
        ops = {
            "publish": lambda raw: packet(raw, codec),
            "tombstone": lambda *args: tombstone(*args, codec),
            "install": lambda h, n, b, d: obj.install(h, n, b.encode(), d.encode()),
            "advance": obj.advance, "read": obj.read
        }
        for n, (op, args, expected) in enumerate(case["steps"]):
            label = (case["name"], n, op)
            if expected is None:
                deny(lambda: ops[op](*args), label)
                denials += 1
            elif json.dumps(ops[op](*args)) != json.dumps(expected):
                raise AssertionError(label)
            passed += 1
    return dict(scenarios=len(cases), passed=passed, denials=denials)


def extra(sample, codec=DGT):
    owner, issuer, zone = sample["route"]
    raw = json.loads(json.dumps(sample["steps"][0][1][0]))
    now = raw[3]
    item = raw[7][0]
    r = publish(raw, codec)
    h, b, d = r["head"], r["binding"], r["body"]
    original = h.copy()
    for user in [issuer, None, "x|y", " ", "x\n", 1, {}, "x"*49]:
        deny(lambda: Reader(user, issuer, zone, codec), "owner")
    agent = Reader(owner, issuer, zone, codec)
    deny(lambda: agent.install(h, now, b, d+b"\xff\x80"), "body")
    bad = b+b"\xff\x80"
    forged = h.copy()
    forged[5] = hashlib.sha256(bad).hexdigest()
    deny(lambda: Reader(owner, issuer, zone, codec).install(forged, now, bad, d), "map")
    deny(lambda: agent.install(h, now, b, bytes(65537)), "size")
    agent.install(h, now, b, d)
    def get():
        return agent.read(original, now, item[0], item[4][1], 1500)
    first = get()
    good = json.dumps(first)
    first[7].append("unknown")
    first[8][3] = 0
    h[3] += 1
    if json.dumps(get()) != good:
        raise AssertionError("mutable")
    for value in [-0.0, float("nan"), True, 1.0, None]:
        deny(lambda: agent.read(original, now, item[0], item[4][1], value), "cap")
        item[4][3] = value
        deny(lambda: publish(raw, codec), "price")


if __name__ == "__main__":
    cases = json.loads(Path(__file__).with_name("vectors.json").read_bytes())
    result = run(cases)
    if result != {"scenarios": 15, "passed": 349, "denials": 229}:
        raise AssertionError("unexpected test inventory")
    extra(cases[0])
    print(json.dumps(result))
