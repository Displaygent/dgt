# Checking decoded unit offers

[offer.schema.json](offer.schema.json) uses JSON Schema draft 2020-12 for format `D`, profile `urn:displaygent:unit-offer`, revision `r1`. The [contract](CONTRACT.md) defines acceptance. The schema checks individual decoded values. Select the expected role before validation and disable coercion. The root accepts any of the four roles.

| Schema fragment | Input |
| --- | --- |
| `#/$defs/head` | The nine positions supplied over the independent control route. Includes `#/$defs/tombstone`, which requires both hashes empty and expiry zero. |
| `#/$defs/body` | The decoded snapshot with values in delivery order. |
| `#/$defs/binding` | A decoded nonempty DGT field binding. Empty binding bytes carry no JSON value. |
| `#/$defs/result` | A successful read, including values in [book](book.json) order, total, decision and zero authority. |

For example, `["Example","blue","GBP",120,30,1]` satisfies `#/$defs/canonicalValues`. Check this definition on every row **after** restoring the approved order `t,v,c,p,f,s`. For native delivery use the row as received. The body schema checks counts that hold for every permutation. Swapped price and fee can still satisfy both schemas.

## Required checks outside the schema

1. **Original bytes.** Reject duplicate keys before a parser discards them. Enforce the 65,536-byte message limit, eight array levels, strict UTF-8, Unicode scalar validity and byte limits on text. Schema string lengths count code points. Verify canonical bytes, including escape spelling, binding member order and unsigned integer notation. Decoding can erase the distinction between `0`, `-0`, `0.0` and `0e0`.
2. **Binding and scope.** Check the book pin and hashes against independent approval. Use DGT `check` on the original binding with the [contract's context](CONTRACT.md#publication) and re-encode with `issue` for byte comparison. Verify issuer, source, receipts, unique local names and a permutation of all six codes. Reuse only an eligible mapping for the same approved scope, hash and lifetime.
3. **Snapshot.** Check unique SKUs, row order, exact column mapping, currency for the destination and the body commitment. Enforce `observed <= issued <= now < until`, both 86,400-second limits and `until <= mapUntil` for a binding. A withdrawal accepts no body. Install the whole snapshot atomically.
4. **Read.** Match the requested SKU and variant to the current approved observation. Preserve all four markers. Recompute the exact total and [decision](CONTRACT.md#read-result) with the caller's unsigned cap. For example, an unknown price and a fee above the cap require total `"?"` and decision `"no"`.
5. **Host.** Authenticate and authorize each reader separately. Keep owner distinct from issuer, recover revision and clock checkpoints, quarantine conflicts and enforce expiry and withdrawal. Serialize updates with reads and recheck approval before emitting a result. Neither a matching digest nor a `"yes"` decision permits a transaction.
