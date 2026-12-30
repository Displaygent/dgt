# Reuse an approved offer locally

`host.py` is a synchronous Python 3.11+ standard-library example for the [read-only offer contract](CONTRACT.md). It uses a local SQLite file and opens no network connections. Expose only `host.read(sku, variant, cap)` and `host.read_many(queries)` to a reader. The host chooses the database, owner, issuer, zone, codec and approval source before accepting requests.

## Try the complete flow

Run this Python example from the directory containing `host.py`. Both the seller data and the independently pinned approvals are synthetic. The fixed time is for this example only.

```python
from pathlib import Path
from tempfile import TemporaryDirectory
from host import Host, Unavailable
from offers import PIN, publish, tombstone

mapping = "51dd2c87010bed575aec8d33dd4df68a6108432e2089de1c428b57a5f002abca"
approved = {
    1: "d62918cbe1fc3082df207df84e9aae2cedec8ed0e733bc3df25340ac9efbc40f",
    2: "ebd39d471a82695936586a941112a78aebde0e73774f825c06072f1429bb87e7",
}

def current(owner, issuer, zone):
    if (owner, issuer, zone) != ("reader", "shop", "gb"):
        return None
    if revision == 3:
        return tombstone(issuer, zone, revision), 103
    head = ["D", issuer, zone, revision, PIN, mapping, approved[revision], 200, 0]
    return head, 100 + revision

def seller(rev, price):
    columns = [["local-" + code, code] for code in "cftsvp"]
    item = ["item", 99, "listing", ["detail"], ["Example", "blue", "GBP", price, 30, 1]]
    return publish(["shop", "gb", rev, 100, 200, 500, columns, [item], "policy"])

with TemporaryDirectory() as directory:
    database = Path(directory) / "offers.sqlite"
    revision = 1
    host = Host(database, "reader", "shop", "gb", current)
    first = seller(1, 120)
    print(host.install(first["binding"], first["body"]))  # 1 item
    host = Host(database, "reader", "shop", "gb", current)
    print(host.read("item", "blue", 150)[-3:])           # [150, 'yes', 0]
    rows = host.read_many([["item", "blue", 149]])       # rows[0][-2] is 'no'

    revision = 2
    second = seller(2, 121)
    host.install(b"", second["body"])                    # no second binding delivery
    print(host.read("item", "blue", 150)[-3:])           # [151, 'no', 0]

    revision = 3
    print(host.advance())                                # revoked
    try:
        host.read("item", "blue", 150)
    except Unavailable:
        print("withdrawn")
```

## Host responsibilities

- `Host(path, owner, issuer, zone, current, codec=None)` defaults to DGT. The optional codec is trusted host code. Each owner, issuer, zone and format has its own checkpoint. Keep the database private and local. Use one stable file across restarts.
- `current(owner, issuer, zone)` must independently authorize the reader and return a fresh `(head, now)` for that scope, or deny by returning `None` or raising. Use trusted monotone UTC seconds. Never derive permission from a delivery, a caller-supplied head or a cached approval. Authenticate the caller separately before routing it to this host.
- Call `advance()` on control updates including withdrawals, even without data. It returns `pending`, `active`, `revoked` or `expired`. Recover missed control events in order before resuming service. A latest head alone cannot reveal an intervening withdrawal or conflict.
- `install(binding, body)` accepts bytes and returns the validated count. Send the complete current body. Send `b""` for native order or reuse of the same still-valid binding. Duplicate installations fail. A new trusted revision immediately retires the old body, even on failed installation. An equal-revision conflict quarantines both heads until a higher revision arrives.
- `read(sku, variant, cap)` returns a detached contract array. The final zero grants no authority. Treat all text as data.
- `read_many(queries)` is an optional local Python helper for one snapshot. Pass a list of 1 to 24 `[sku, variant, cap]` lists with distinct SKU and variant pairs. It returns detached rows in request order. A bad query, missing item, duplicate pair or failed final approval rejects the entire batch. The optional `read_offers` tool uses this method.
- Keep one `Host` instance for repeated lookups. It checks the current approval and SQLite checkpoint on every call. It reuses a validated snapshot only for the exact same route, head, mapping lifetime, binding bytes and body bytes. A new instance or changed payload requires full validation. An absent body, denial or failure clears this private in-memory copy. A successful single or batch read uses one transaction and checks approval once before reading and again before committing the result.
- An unavailable approval, invalid request, stale clock or revision, or SQLite failure raises `Unavailable`. Denied deliveries and reads still commit observed high-water marks when storage is working. Refuse service after storage loss, rollback or failed persistence until the independent checkpoint has been recovered.

SQLite `BEGIN IMMEDIATE` serializes operations using this file. Keep the callback short and avoid recursive writes. The application must coordinate external withdrawals with final response emission, including any time between this method returning and the response being sent. The example supplies no authentication, distributed locking, tamper protection, secure erasure or production security guarantees.
