# DGT code (candidate)

A small, versioned classification code for things that are offered, with the registry, grammar, schemas, synthetic examples and a reference decoder.

**Status: candidate.** This is not an official, external or established standard. The original specification is CC BY 4.0; original examples/reference code are MIT. See LICENSE.md.

```
gx-di-dpuz                              plain code (0.7 draft2), unchanged
8c:gx-li-dpuz;g=adv.puz!;k=base         0.8-candidate: puzzle and adventure (nothing else), base game
```

A code is a publisher's claim about stable selection criteria. It does not state price, stock, time, availability or whether something can be bought.

## Contents

| Path | What it is |
|---|---|
| `spec/SPEC.en.md`, `spec/SPEC.ko.md` | specification |
| `versions/0.7-draft2/` | preserved prior registry (55 plain codes) and grammar |
| `versions/0.8-candidate/` | registry, ABNF, JSON Schemas, readable summary |
| `examples/` | invented records and a profile crosswalk |
| `conformance/` | test vectors and a dependency-free reference decoder |
| `MANIFEST.sha256` | SHA-256 of every other file |

This repository is a specification and its test material, not a product implementation.

## Try it

```
node --test conformance/conformance.test.mjs
node conformance/decoder.mjs "8c:tx-sa-pbik;fd=y;u=?"
```

## Evidence and limits

Behaviour is checked with invented fixtures only: 33 local tests passed and a post-fix 300,110-case differential grammar/decoder comparison found zero disagreements. 24 facet sets tested on synthetic records and 13 held; several domains remain unsupported. There is no validation against real catalogs or search demand, no measurement of human or language-model understanding, and no token-count measurement.
