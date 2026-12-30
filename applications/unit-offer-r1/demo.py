"""Standalone synthetic demo and bidirectional local Part round-trip."""
from pathlib import Path
import sys
import json
import subprocess

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
from registration import register
from offers import Reader

sample = json.loads((BASE / "example.json").read_bytes())
EXTENSION = "urn:displaygent:unit-offer:r1"


def compact(v):
    return json.dumps(v, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def require(condition):
    if not condition:
        raise ValueError("offer unavailable")


def send(kind):
    p = register(compact(sample["source"]), sample["approved"], sample["reviewer"],
                 sample["at"], native=kind == "native")
    require(p["head"] == sample["heads"][kind])
    return {"mediaType": "application/json",
            "data": {"extension": EXTENSION, "ticket": "example-7",
                     "binding": p["binding"].decode(), "body": p["body"].decode()}}


def receive(kind, part):
    require(type(part) is dict and set(part) == {"mediaType", "data"})
    d = part["data"]
    require(part["mediaType"] == "application/json" and type(d) is dict)
    require(set(d) == {"extension", "ticket", "binding", "body"})
    require(d["extension"] == EXTENSION and d["ticket"] == "example-7")
    require(type(d["binding"]) is type(d["body"]) is str)
    head = sample["heads"][kind]
    receiver = Reader(sample["reader"], head[1], head[2])
    receiver.install(head, sample["at"], d["binding"].encode(), d["body"].encode())
    return receiver.read(head, sample["at"], *sample["query"])


def self_describing(row):
    issuer, zone, rev, sku, at, source, policy, details, fields, total, decision, zero = row
    title, variant, currency, price, fee, stock = fields
    # This example deliberately supports the fixed demonstration only.
    require(row == sample["expected"])
    return dict(sample=True, issuer=issuer, destination="mainland England, residential",
                revision=rev, sku=sku, observedUnix=at, expiresUnix=sample["heads"]["native"][7],
                listingRef=source, policyRef=policy,
                details=details, title=title, variant=variant, currency=currency,
                unit="pence", itemWithTax=price, requiredFees=fee, total=total,
                listedAvailableForOne=(stock == 1), cap=sample["query"][2],
                meetsBudgetAndAvailability=(decision == "yes"), actionAuthorized=False)


def cross():
    for kind in ("native", "mapped"):
        exe = ["node", str(BASE / "demo.mjs")]
        part = send(kind)
        answer = json.loads(subprocess.check_output(exe + ["receive", kind], input=compact(part), timeout=30))
        remote = json.loads(subprocess.check_output(exe + ["send", kind], timeout=30))
        require(compact(remote) == compact(part))
        require(compact(answer) == compact(receive(kind, remote)) == compact(sample["expected"]))
        for key, wrong in [("extension", "urn:displaygent:unit-offer:r2"), ("ticket", "example-8"),
                           ("binding", "unknown"), ("body", "{}")]:
            changed = {"mediaType": part["mediaType"], "data": {**part["data"], key: wrong}}
            try:
                receive(kind, changed)
            except ValueError:
                continue
            raise AssertionError(key)
    print("Python <-> Node OK. Native and mapped Parts agree with the independent example.")


if __name__ == "__main__":
    if sys.argv[1:] == ["--cross"]:
        cross()
    elif sys.argv[1:] in ([], ["--plain"]):
        row = receive("native", send("native"))
        require(row == sample["expected"])
        print(json.dumps(self_describing(row) if sys.argv[1:] else row))
    else:
        raise SystemExit("demo.py [--plain | --cross]")
