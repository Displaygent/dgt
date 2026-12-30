# One offer in Seoul · application draft r1

[한국어](README.ko.md) · [Synthetic example](example.json) · [Book](book.json) · [Base contract](../unit-offer-r1/CONTRACT.md)

Two agents can check the listed availability and total cost of a specific option for one ordinary residential delivery in Seoul. The destination must have the agreed standard terms. Exclude conditional discounts, memberships and remote-area or special delivery rates. Keep all relevant taxes in the price and all other unavoidable charges in the fee. Use integer KRW (won). No result authorizes an order, publication or reservation.

## Try the example

From this directory with Node.js 24.2+ and Python 3.11+, run `python -I -B verify.py`. The test sends synthetic records in both directions. The blue cup costs 12,000 won plus 3,000 won. A cap of 15,000 passes. A cap of 14,999 fails.

```js
import { readFileSync } from 'node:fs';
import { publish, encode, Reader } from './offers.mjs';
const x = JSON.parse(readFileSync('example.json', 'utf8'));
const wire = encode(publish(x.input));
const reader = new Reader(x.owner, x.approved[1]);
reader.install(x.approved, x.now, wire);
console.log(reader.read(x.approved, x.now, ...x.query));
```

```python
import json
from pathlib import Path
from offers import publish, encode, Reader
x = json.loads(Path("example.json").read_bytes())
wire = encode(publish(x["input"]))
reader = Reader(x["owner"], x["approved"][1])
reader.install(x["approved"], x["now"], wire)
print(reader.read(x["approved"], x["now"], *x["query"]))
```

The fixture simulates a separate control channel and clock. Obtain the current approved head, authenticated owner, authorized issuer, destination and trusted time independently on each operation. Never use a packet's head to approve itself. A digest alone cannot verify a seller's claims.

## Exact scope

Use the [base contract](../unit-offer-r1/CONTRACT.md) for field semantics, integer and text limits, time, canonical encoding, read decisions, replay and withdrawal, with these restrictions.

- Negotiate `urn:displaygent:unit-offer-kr` revision `r1` separately. The book changes only the profile ID. Its deterministic CBOR SHA-256 is `c9235ceccdf1c867bb5894540e2a8efe9ff503136b482a0bbb32e7bce2f524ab`. Existing plain codes, `8c:` codes and shared meanings stay unchanged. Never convert currencies or reinterpret an old approval.
- Use format `D`, zone `kr`, one item, native field order only. Pass `[issuer,"kr",revision,issued,until,0,[],[[sku,observed,source,[],[title,variant,"KRW",price,fee,stock]]],shipping]` to `publish`. No binding, detail snippets or column map. Preserve the four markers `_`, `?`, `~` and `!`. They mean absent, unknown, inapplicable and conflicting respectively.
- Transmit `encode(publish(input))` as compact UTF-8 JSON with exactly the keys `profile`, `version`, `head`, `body` in that order. The first two values are the profile ID and `"r1"`. The body is the array `[issued,shipping,items]`. The head is `["D",issuer,"kr",revision,bookPin,"",bodyHash,until,0]`. Compute `bodyHash` as lowercase SHA-256 over canonical `["D",issuer,"kr",revision,bookPin,"",until,0,body]`. Reject duplicate keys, noncanonical bytes, packets over 65,536 bytes and any mismatch with the current independent head.
- Keep a serialized `Reader(owner, issuer)` per stream. Use `advance(currentHead, now)` before processing a replacement or withdrawal. `tombstone(issuer, higherRevision)` builds a proposed withdrawal for the separate control channel. A conflict blocks the revision. A higher approved revision immediately retires the previous one. Verify approval through final delivery. The example reader is in memory. Follow the [host safeguards](../unit-offer-r1/SECURITY.md) for authentication, restart recovery, revocation and concurrent reads.

[Licensing](../../LICENSE.md) · This synthetic exercise covers compatibility. It makes no performance, certification or adoption claim.

