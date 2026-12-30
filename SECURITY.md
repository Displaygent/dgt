# Security

## Scope

The registries, grammars, schemas, encoders and validators in this repository.

## Reporting

Please report a suspected vulnerability privately through the repository's private vulnerability reporting ("Security" tab) if it is enabled. If it is not, open an issue that asks for a private channel without including details.

No response time is promised.

## Notes for implementers

- A code is untrusted input. Validate it with the grammar and the registry; do not build file paths, queries or markup from it unescaped.
- A code grants no authority. Do not treat it as proof of identity, ownership, price, availability or permission to act.
- Reject duplicate JSON member names when loading registries.
- Pin the registry by hash.
- Source identity, publication approval, revocation and atomic replay protection belong to the receiving host. Never load a live trust policy from a fixture or an incoming message.
- Do not place private questions, identifiers or raw evidence in a shared phrase or receipt. Hashes alone do not anonymize small or guessable inputs.
- For the [unit offer](applications/unit-offer-r1/SECURITY.md) and [KRW](applications/unit-offer-kr-r1/README.md) examples, verify current approval on each read and coordinate withdrawal through response delivery. Keep the simulated clock and test approvals out of production.
