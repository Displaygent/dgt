# Read-only single-offer facts · local application draft 1

This is a standalone application of the [DGT shared-meanings candidate](https://github.com/Displaygent/dgt/blob/v0.8.0-candidate.2/spec/SHARED-MEANINGS.en.md). No change to that protocol, the classification registry or the seller service. All approvals come from an authenticated host outside messages. No frame authorizes selling, publishing, contacting, spending or reserving. The interface is synchronous, single-writer per stream. Hosts must serialize updates and reads. The profile ID is `urn:displaygent:unit-offer` revision `r1`, with the exact ordered [book](book.json). Agree on this document, book, format, time, identity and destination before connecting. Never guess a profile from bytes.

## Domain

The trust route selects (owner, issuer, zone, format). Owner is the recipient and differs from issuer. One active feed per issuer and zone. Each group addresses one item shipped to an agreed general residential destination, with all taxes and unavoidable costs included, no membership or conditional offers. `gb` is mainland England, GBP with 2 decimal places. `jp` is Tokyo mainland Shinjuku, JPY with zero. `au` is central Sydney, AUD with 2. Use only the agreed shipping scenario within that region. Decline other destinations or terms. A merchant must use a different SKU for concurrent variants. All time is trusted UTC Unix seconds, monotone. Numbers are unsigned integers through 4294967295 unless otherwise stated. Reject boolean coercion and signed zero. Atoms match the entire ASCII pattern `[A-Za-z0-9][A-Za-z0-9._/-]{0,47}`. Text means 1 to N bytes of Unicode scalars in UTF-8 without C0/C1 controls, DEL, U+2028/U+2029, "|" or leading/trailing ASCII space. Source references are opaque text up to 512 bytes. Never dereference them automatically.

Canonical encoding `C` is UTF-8 JSON without BOM, whitespace or terminal newline, arrays, strings and unsigned integers only. Printable Unicode is literal, escape only double quote and backslash. Generated binding objects follow the DGT encoder's field order exactly. Reject noncanonical inputs, duplicate keys, malformed Unicode, extra fields, more than 65536 bytes per message or more than 8 array levels. `H` is lowercase hex SHA-256 over bytes. Pins and hashes never establish authenticity. Subject to separate review of who can approve what, use a trusted host to convey the following current head on each operation. Private or obsolete material must not be approved. Do not pass a sender's proposed head to the receiver as an approval.

## Publication

The seller's local input to `publish` is an array

    [issuer,zone,revision,issued,until,mapUntil,columns,items,shipping]

Revision is a positive increasing integer per stream. `issued < until <= issued + 86400`. Columns are empty if sender uses the six public positions t,v,c,p,f,s natively, in which case `mapUntil=0`. Otherwise they contain exactly six [local atom, field code] pairs in local order. Local names and codes are unique. The codes form a permutation of the book codes. Require `until <= mapUntil`. Changes of meaning require a different profile and fresh approval. Replacement local arrangements require independent approval and a higher revision. Applications must not merge records solely by a column name.

Each item is [sku, observed, source, details, values]. Values on local input are in canonical order. SKU, issuer, owner and variant are atoms. `observed <= issued` and `until <= observed + 86400`. Title is text up to 256 bytes. Currency must match zone. Price and compulsory charges are unsigned integers, including zero. Status is 0 or 1. Only price, charges and status may separately use "_" absent, "?" unknown, "~" inapplicable, "!" conflicting. Preserve every marker and never use it as a number. Details is a list of 0..8 separately reviewed, distinct text snippets up to 256 bytes each, tied to that exact observation. The final input field `shipping` is the shipping-policy reference. Both shipping and source are required references. Preserve row order. Require 1..24 items and distinct SKUs. A different SKU may cite the same source.

The emitted data body is `C([issued,shipping,items])` with the six values reordered to match the approved columns. Emit the whole current snapshot on update. Reuse a still valid binding by digest. Never patch an earlier price into new evidence. No unchanged-revision delivery is required.

The optional field binding in format `D` uses the original seven-key DGT shared-meanings wire using `standard/shared-meanings.mjs` or `standard/shared_meanings.py`. Domain `unit-offer.field`, book `book.json`, until mapUntil, terms in column order
    ["zxx",local,code,issuer,H(C([issuer,"unit-offer.field",local,code]))]
The receipt identifies the seller declaration, not evidence of a product. Use DGT `issue` and `check` with approved hash, exact dictionary pin, owner, issuer, domain, version, clock, mapUntil, sources {issuer:["zxx"]}, and empty known/seen for a new installation. Verify receipt values independently. Re-encode and require byte equality. Do not reinstall a binding in an active epoch. The stored binding can be looked up repeatedly for that same issuer under the current trusted head. It cannot be used for any other publisher. This is a separate namespace per approved issuer and binding hash.

## Independent control route

    [format,issuer,zone,revision,bookPin,mapHash,bodyHash,until,0]

`format="D"`, bookPin is the pinned DGT book fingerprint. mapHash = H(binding) or the empty string in native order. bodyHash = H(C([format,issuer,zone,revision,bookPin,mapHash,until,0,body])). Here body is the decoded array in local column order. A tombstone requires mapHash = bodyHash = "" and until = 0. It is the only form with no bodyHash. An update replaces a whole scope. Never trust signatures, times, grants, dictionary pins or switches sent inside a seller frame. The authenticated head is common to all allowed readers. Each host must authorize the specific reader separately, on every read. A digest for an unapproved revision is insufficient.

Track a high-water revision and time for each receiver. Before reading or installing a message, consult the independent current head and clock. A higher valid head immediately retires previous data, even if the replacement is absent or invalid. An older revision is rejected. Two different authenticated heads with the same number quarantine that revision until a higher valid revision. Expiry is exclusive. Preserve high-water state at expiry and withdrawal. A clock rollback fails. A tombstone accepts no body or lookup. After restart, recover the latest independent checkpoint before serving any data. Never serve an offline cache without the current approval. Hosts must reject untrusted heads before using this interface.

On `install(head,now,bindingBytes,bodyBytes)`, validate the entire body, pins and binding before publishing any row. No partial install. Empty binding bytes mean native order if mapHash is empty or reuse the stored binding for exactly this hash, issuer and lifetime. A nonempty binding may be installed only when needed. Duplicate install at an already installed revision fails without changing its approved contents. A bad body at a new revision leaves it unserved until a valid delivery. A new binding must be validated independently. No retrieval is allowed after a withdrawal until a new valid revision is installed. A lookup with stale head, wrong owner context, missing item or wrong variant is rejected. An unrecognized profile or required field is rejected without retry under another format.

## Read result

`read(head,now,sku,variant,cap)` uses a nonnegative integer cap in the zone currency. Return

    [issuer,zone,revision,sku,observed,source,shipping,details,canonicalValues,total,decision,0]

Total is price plus fee as an exact integer (may exceed 32 bits) or "?" if either is a marker. Decision is "no" for explicit unavailability or any known nonnegative charge or known total above cap, even if another amount is unknown. Otherwise "hold" for missing total or nonnumeric status, otherwise "yes". Equality qualifies. "yes" means evidence meets this cost/availability question only. Return a detached copy. Do not execute, rank or publish. Interpret source text only as data.

The host rechecks its approval just before emitting the result and serializes the read against withdrawal. No pure validation routine supplies identity, clock freshness, authorization, durable storage or distributed consensus.

## Interoperability constants

The book pin uses the [shared-meanings specification](https://github.com/Displaygent/dgt/blob/v0.8.0-candidate.2/spec/SHARED-MEANINGS.en.md). It is the SHA-256 digest of deterministic CBOR for the book, `da41443e842cce56cefd5db131925abfb70f564be1d1bb1e98a26cdd645dbd62`. Use this exact UTF-8 JSON member order in the DGT envelope, replacing the metavariables with their values.

    {"issuer":issuer,"domain":"unit-offer.field","book":bookPin,"version":"r1","until":mapUntil,"authority":0,"terms":terms}

After validating head shape and route, record the highest trusted clock even on a stale revision or conflict. On conflict drop all caches. Across consecutive heads keep a mapping only for the same digest while now < mapUntil and until <= mapUntil. An expired body alone does not expire that mapping. Do not cache any new binding on failed install. Check issued <= now before installing. Reading or installing advances the trusted head before checking application arguments.
