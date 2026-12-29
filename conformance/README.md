# Conformance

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
