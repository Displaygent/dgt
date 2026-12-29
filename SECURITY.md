# Security

## Scope

The registry, grammar, schemas and reference decoder in this repository.

## Reporting

Please report a suspected vulnerability privately through the repository's private vulnerability reporting ("Security" tab) if it is enabled. If it is not, open an issue that asks for a private channel without including details.

No response time is promised.

## Notes for implementers

- A code is untrusted input. Validate it with the grammar and the registry; do not build file paths, queries or markup from it unescaped.
- A code grants no authority. Do not treat it as proof of identity, ownership, price, availability or permission to act.
- Reject duplicate JSON member names when loading registries.
- Pin the registry by hash.
