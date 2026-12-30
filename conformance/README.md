# Conformance

## Optional shared meanings

Read the [specification](../spec/SHARED-MEANINGS.en.md) before integrating. Both [Node.js](shared-meanings.mjs) and [Python](shared_meanings.py) provide the following pure operations.

| Function | Result |
|---|---|
| `pin(book)` | Lowercase SHA-256 of the deterministic CBOR book |
| `issue(book, issuer, domain, until, terms)` | Compact UTF-8 JSON as a Node Buffer or Python bytes. This checks syntax and dictionary membership. |
| `check(wire, book, context)` | Ordered triples, or an exception for the entire message |

Start from a trusted, independently approved context. Build `known` and `seen` from the current local scope. Verify source evidence and commit successful changes atomically outside the validator. The checks never grant permission. Keep unanswered or ambiguous mappings out of the shared set. The [JSON Schema](../spec/shared-meanings.schema.json) covers structure. Only validation against original bytes and trusted state covers byte limits, exact numbers, duplicate fields, dictionary membership and approval.

```sh
node conformance/shared-meanings.mjs examples/shared-status.json
python3 -I -B conformance/shared_meanings.py examples/shared-status.json
node --test conformance/shared-meanings.test.mjs
```

Tests use standard libraries only. Tested with Node.js 24.16 and Python 3.14. The cross-language test uses `python3` on Unix and `py` on Windows. Set `DGT_PYTHON` to a Python executable to override it. Both implementations encode and check all four synthetic fixtures. The suite also compares fixed expected outcomes, including invalid raw bytes, malformed structures, conflicts, authority changes, replay and expiry. They ran locally and do not establish independent third-party adoption.

## Existing classification

- `vectors.json`: 55 plain codes, marked examples and rejected inputs with their error class.
- `decoder.mjs`, `decoder-core.mjs`: a small reference decoder and canonical encoder. No dependencies.

```
node --test conformance/conformance.test.mjs
node conformance/decoder.mjs "8c:gx-li-dpuz;g=puz!;k=base"
```

Conformance is defined by the specification and the decoder. The JSON Schemas check structure only (not vocabularies, required keys or constraints).

Requires a current Node.js release (developed with Node 24).

The expected values for plain codes were produced by the earlier draft2 decoder. The expected values for marked codes were produced by this reference decoder, so they detect regressions but are not independent proof of correctness. Another implementation should follow `../spec/` and report disagreements.

Error classes: `input`, `syntax`, `unknown-code`, `version-required`, `engagement`, `no-facet-set`, `hold`, `duplicate`, `order`, `unknown-key`, `state`, `completeness`, `value`, `missing-required`, `C1`–`C7`.
