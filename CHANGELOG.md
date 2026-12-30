# Changelog

## v0.8.0-candidate.3 · 2026-12-30

- Add a [read-only application draft](applications/unit-offer-r1/README.md) for one unit of a specific offer. It includes Node.js and Python examples, synthetic tests, a local host and optional tools.
- Preserve the `unit-offer-r1-local.1` example bundle under `applications/unit-offer-r1/` with profile `urn:displaygent:unit-offer` revision `r1`.
- Add a [separate KRW example](applications/unit-offer-kr-r1/README.md) for one standard residential delivery in Seoul, with profile `urn:displaygent:unit-offer-kr` revision `r1` and its own pinned book.
- Existing 0.7 and 0.8 classifications and the seven-field shared meanings message remain unchanged from `v0.8.0-candidate.2`.
- No migration is required. To opt in, agree on the [book and trust rules](applications/unit-offer-r1/CONTRACT.md) and follow the [migration guide](applications/unit-offer-r1/MIGRATION.md). Each read requires current approval.

## v0.8.0-candidate.2

- Introduce the optional `dgt.shared-meanings/1-candidate.1` profile, its message schema and independent Node.js and Python encoders and validators.
- Add four synthetic examples and bidirectional tests. Distinguish product mentions, offered items, capabilities and task acknowledgements.
- Include aggregate exploratory results and limitations in [EVIDENCE.md](EVIDENCE.md).
- Migration from `v0.8.0-candidate.1` requires no changes to existing codes, decoders, registries or stored offers. Opt in only after agreeing on the profile, book, scope and approval path. No automatic upgrade of earlier experimental formats. Unrecognized profiles leave the existing application path available.

## 0.8-candidate (facet revision facets-r1), public candidate

- Version mark `8c:` and canonical facet syntax.
- Eight version-marked subtypes; no new engagement codes.
- 24 facet sets covered by synthetic fixtures; 13 facet sets on HOLD and not decodable.
- Constraints C1 to C7; separate unknown, not-applicable, unstated and asserted-no states; list completeness markers.
- The 55 plain codes of 0.7 draft2 are unchanged.

## 0.7-candidate (revision domain-first-draft2), preserved

- 55 plain codes. Registry copied byte-identical into `versions/0.7-draft2/`.
