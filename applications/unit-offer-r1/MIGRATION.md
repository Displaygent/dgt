# Migration and compatibility

| Starting point | Action |
| --- | --- |
| DGT 0.7 plain or 0.8 `8c:` classification | Keep the original classification as a separate record. This application reads offers. Classification alone supplies no option, cost, stock or authority. |
| Other experimental syntax, including `9c:` | Require an exact independent profile, revision and pin agreement. Never strip a prefix, infer a revision or treat an absent field as a negative assertion. |
| Shared meanings previously approved for another relation | Review the new relation and exact expressions, issuer and expiry. A concept name by itself does not approve a product or a submission. |
| A seller already supplies the six ordered positions | Keep empty columns and map lifetime zero. Check identical field definitions, units, source evidence, zone and approval. |
| A seller supplies six names or a different order | Verify the source layout, map all six explicitly, and use `register`. Prefer one normalized output per approved revision. Local-order transport requires a binding on first use. |
| Changed price, status, selected option, evidence or layout | Advance the revision and require new source and head approvals. Withhold the old one immediately. Never merge old and new observations. |
| Withdrawn or conflicting revision | Retire the old data, recover the independent control history and install a higher authorized revision. Require fresh binding approval even when the bytes happen to match. |
| Different policy, destination, currency, buyer entitlement, definition, mandatory extension or book pin | Stop. Agree on the exact applicable version out of band. Use an independent scope for a new contract. Do not reinterpret existing bytes. |

This profile requires all six positions, even when a supported uncertainty marker fills one of them. It describes one delivered unit under the agreed scenario and at most 24 distinct SKUs per active issuer and zone. A stock bit is an observation. Do not convert it to a unit count. Evidence of a cap pass is independent of search suitability. Use a separate profile or host process for multi-item discounts, competing destination terms, inventory quantities or order execution.

Readers may keep an existing implementation alongside this one. Before switching an approved stream, compare the current result and evidence on the same data, test withdrawal and expiry, and record a rollback decision at a higher revision. A previous file alone cannot roll back an approval.
