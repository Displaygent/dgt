# DGT shared meanings

**Optional candidate profile** `dgt.shared-meanings/1-candidate.1` · [한국어](SHARED-MEANINGS.ko.md) · [Examples](../examples/) · [Conformance](../conformance/README.md)

Two parties can reuse a reviewed expression in a particular relation. They agree on a dictionary and a trust policy once. Subsequent messages can add expressions without resending definitions or asking a model to interpret each phrase. No central service, model, account or public registry is required. This profile can be implemented independently of the DGT classification vocabulary.

## 1. Select the meaning before sending

The producer MUST resolve the expression against its subject, relation and evidence before sharing. Use the domain to bound the relation and define the sense in the dictionary. Preserve the subject, revision, options, scope and permission to publish in the surrounding application. Only reuse a meaning for a new subject after establishing the same relation. If the sense or its permission is unresolved, withhold the mapping. Do not publish private drafts or customer queries.

In the [context example](../examples/shared-context.json), an author chooses `violet probe lead` after establishing that the offered item is a cable. The keyed expression is the complete phrase in `electronics.offered-kind`. Neither `lead` alone nor a mention in “adapter without a violet probe lead” identifies that item as a cable. A requested accessory, an included part and the offered item are different relations. Keep separate domains or definitions when relations differ. If context is too broad to distinguish them, narrow it before issuing.

A mapping names a meaning. A host binds an approved meaning to a particular record separately. Mapping a search need never establishes that a seller can fulfil it. Likewise [capability discovery](../examples/shared-discovery.json) carries no execution permission and [acknowledgement](../examples/shared-status.json) does not imply completion.

## 2. Negotiate and pin

Peers MUST agree on the exact profile identifier, domain, language identifiers, dictionary fingerprint, revision, time scale and trusted approval path independently of the message. An identifier in brackets below describes a value. Arrays are positional. Object order is immaterial for interpretation.

- An **ID** matches the whole string `[A-Za-z0-9][A-Za-z0-9._/-]{0,47}`. A **digest** is exactly 64 lowercase hexadecimal characters.
- **Text** is a nonempty Unicode scalar string without U+0000–001F, U+007F–009F, U+2028 or U+2029. No leading or trailing U+0020. Lengths are UTF-8 bytes. Compare exact decoded strings. No trimming, folding, normalization, token splitting, substring or fuzzy matches.
- A **book** is `[urn, revision, entries]`. The URN must fully match `urn:[a-z0-9][a-z0-9.-]{0,30}:[a-z0-9][a-z0-9.-]{0,46}`. Revision is an ID. Entries contain 1–16 rows `[code, definition, labels]`. Codes are distinct IDs. Definitions are distinct text values of at most 256 bytes. Each row has 1–12 distinct reference labels, each text of at most 64 bytes. Reference labels do not automatically authorize aliases.
- The book pin is lowercase hexadecimal SHA-256 of the ordered book encoded as [deterministic CBOR](https://www.rfc-editor.org/rfc/rfc8949.html#section-4.2.1). Only definite arrays and UTF-8 text occur, with shortest length encodings. Do not sort entries or labels. Example `["urn:a:b","1",[["a","b",["c"]]]]` gives `2963d54832a95f0f00b874954c1ec47737af27d5699ad030cf94a010e234e5d0`.

Dictionary identities live within the negotiated profile and trust scope. A changed definition, label, order or revision requires a new pin and independent acceptance. Codes alone have no global meaning.

## 3. Message

Send 1–65,536 bytes of strict UTF-8 [JSON](https://www.rfc-editor.org/rfc/rfc8259.html), no BOM or duplicate member names, including escaped equivalents. Reject non-scalar strings. The root object has exactly the following seven members, each once. Numbers use unsigned decimal integer tokens `0|[1-9][0-9]*` in the range 0 to 9,007,199,254,740,991. Booleans, fractions, exponents and negative zero cannot stand for numbers.

| Member | Required value |
|---|---|
| `issuer` | ID of the approved sender |
| `domain` | ID for the agreed use and relation |
| `book` | Dictionary pin |
| `version` | Dictionary revision ID |
| `until` | Exclusive expiry in agreed clock units |
| `authority` | Integer 0 |
| `terms` | 1–256 ordered rows `[language, literal, code, source, receipt]` |

Language, code and source are IDs. Literal is text up to 64 bytes. Receipt is a digest-shaped opaque reference to reviewed evidence. Keep confidential evidence at its source. A receipt alone proves neither authorship nor truth. Each (language, literal) pair occurs once per message. Code must exist in the approved book. A new message may repeat a known pair only with the same code, subject to the replay check below.

## 4. Check independently and apply atomically

The receiving host supplies trusted state. The examples put it next to the message only for offline tests. **Never accept the sender's choice of trusted context.** Check the following before returning any result.

1. `owner` is a local ID distinct from `issuer`. Match `issuer`, `domain`, `book`, `version` and `until` exactly against local approval. Recompute the book pin and compare its revision. Require local clock `0 <= at < until` with both values safe integers.
2. `hash` matches lowercase SHA-256 of the exact incoming bytes. It must come from an independently authenticated approval path. All `seen` entries are digests and none equals this hash. Editing whitespace changes the hash. Hashing is not authentication.
3. `sources` maps source IDs to arrays of allowed language IDs. Require each row's source and language to be authorized together. Before approving the hash, the host must establish evidence, issuer identity, scope, permission and validity under its own policy.
4. `known` holds unique pairs as `[language, literal, code]` in this dictionary and scope. Check every triple as above. Reject conflicting bindings, including conflicts with current state.
5. Any failure rejects the entire message. On success return ordered triples `[language, literal, code]`. The host MUST atomically commit accepted rows and the exact hash in the same scope, checking for concurrent conflicts and replay. Keep evidence, expiry and provenance with the rows. A stateless validator does not perform this commit.

Apply only within the approved trust partition, active profile, domain, pin, revision, language, subject relation and evidence lifetime. On withdrawal, expiry, subject change or conflict, disable the affected binding until reapproved. Unknown mappings stay unresolved. A host may continue its existing independent JSON path. Never downgrade a rejected message into an approved one. A mapping grants no ability to publish, rank, transact or execute. Prices, required costs, stock and service conditions require separate current evidence.

## 5. Compatibility

Leave plain 0.7 and marked `8c:` classification codes unchanged. Do not append a mapping to a code, infer a mapping from the classification, or interpret an unknown version as a known one. Where the extension is unsupported, keep existing application fields available. Only the JSON object in `wire` is the exchange message. The fixture wrapper, local review workflow, storage, authentication and transport are outside the message format.
