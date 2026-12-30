# Evidence and limits · 2026-12-30

This is a local implementation trial. It establishes compatibility for the tested examples. It does not certify an implementation, represent seller participation, estimate ranking impact or demonstrate market adoption.

## Reproducible from this archive

The synthetic [vectors](vectors.json) include 15 sequences with 349 steps. Each language matched the same independently prepared answers, including 229 expected denials. Both seller implementations restored the canonical approval for all 720 field orders. Tests cover unknown and conflicting amounts, overflow of a 32-bit sum, variants, binding substitution, rollback, expiry, withdrawal and failure before atomic installation. A local SQLite host checks current approval across restart. See [verification instructions](README.md).

## Separate measured exercise

The optional read-only transport was also exercised with an MCP TypeScript client, SDK 1.30.0. No client software is included.

Both the application and the control used the same six meanings, uncertainty states, delivery assumptions, approval checks and caching. The optimized JSON control used compact positional rows, a pinned common book and, only when needed, a compact column map. Independent receiver exercises used only the corresponding contract and one example. All four first submissions passed their held-out tests. One implementation per language and format cannot estimate typical developer effort.

A replay of 108 archived products from 12 public sellers, with simulated approvals, gave zero receiver errors in both directions on 1,872 budget and stock checks per configuration. The 1,920 separate synthetic amount/status combinations also agreed. These observations reuse the same items. They are not independent market samples. The archived data are excluded from this archive.

- First delivery to a single reader, including one 819-byte book and one current control head per seller, took 42,384 bytes in either format after seller normalization. Retaining local order took 51,936 bytes with DGT and 44,376 bytes in the control. Authentication and transport framing are excluded.
- For 16 distinct local readers, 20 paired runs from archived input checks to persistent first results had medians of 588.6 ms with seller-normalized DGT and 576.3 ms with the equivalent control. The interval for the paired median saving included zero. Host I/O and a simulated control route are included. No remote seller or live authority was contacted.
- In a separate optional model exercise, each raw declaration format yielded 108/108 exact column plans across three models. The DGT declarations consumed 113,695 total model tokens versus 79,128 for compact JSON, including the tool interaction and output. Once normalized, both readers supplied identical model views, counted once per common task. An SDK needs no model to recover the columns or evaluate the stated cost and stock rules.

- GPT-6 Luna alone recovered 36/36 plans per format, using 38,927 versus 27,281 tokens respectively. In the shared model-only interpretation test, Luna answered 30/36 public batches and 15/36 synthetic change batches exactly. The change test included 13 incomplete outputs and eight false positive decisions among well-formed responses. The same common inputs were used for both formats.
- Across Luna, Terra and Sol, 187 of 216 shared model batches were exact. There were 13 wrong decisions in 1,752 positions in well-formed answers, including nine incorrect positive decisions. A further 192 positions were in incomplete or malformed answers. These tasks cover price, availability and zero-fee conditions. They do not measure search relevance. The deterministic policy examples reproduced all 648 distinct decisions in both formats and languages. The test cases were reused across models.

There is no measured basis here for promising fewer interpretation errors, lower integration cost or faster responses than equally prepared JSON. The practical benefit tested is agreement on one implementable meaning and verification process. Bulk lookup and upstream normalization are available to both formats.
