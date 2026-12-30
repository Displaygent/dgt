# DGT — Displaygent Tag

**A proposal for agent-to-agent communication** · `v0.8.0-candidate.3` · [한국어 규약](spec/SHARED-MEANINGS.ko.md)

DGT lets independent agents agree on what a code means and reuse that meaning in a specific context. No Displaygent server, account or model is required. This is an open candidate from Displaygent. External adoption and real-world ranking effects are unverified.

Consider `violet probe lead`. An author can establish that the offered item is a cable and register the complete phrase in that relation. A different agent can then resolve the approved expression by lookup. This does not make `lead` a universal synonym, turn a request for a cable into an offer or grant permission to buy anything.

## Start here

| Use | Specification | Working example |
|---|---|---|
| Reuse a reviewed expression | [Shared meanings](spec/SHARED-MEANINGS.en.md) · [한국어](spec/SHARED-MEANINGS.ko.md) | [Offered item](examples/shared-context.json) · [Title mention](examples/shared-offer.json) |
| Connect agents | [Same message rules](spec/SHARED-MEANINGS.en.md) | [Discover a capability](examples/shared-discovery.json) · [Acknowledge a request](examples/shared-status.json) |
| Classify an offer | [Existing classification](spec/SPEC.en.md) · [한국어](spec/SPEC.ko.md) | [Synthetic records](examples/synthetic-records.json) |
| Check one offer against a budget | [Optional application draft](applications/unit-offer-r1/CONTRACT.md) · [한국어](applications/unit-offer-r1/README.ko.md) | [Run the synthetic example](applications/unit-offer-r1/README.md) |
| Check one standard delivery in Seoul | [KRW application draft](applications/unit-offer-kr-r1/README.md) · [한국어](applications/unit-offer-kr-r1/README.ko.md) | [Synthetic record](applications/unit-offer-kr-r1/example.json) |

## Try it offline

Run from this directory with Node.js 24.16 and Python 3.14, or compatible versions. Use `py` for `python3` on Windows.

```sh
node conformance/shared-meanings.mjs examples/shared-context.json
python3 -I -B conformance/shared_meanings.py examples/shared-context.json
node --test conformance/conformance.test.mjs conformance/shared-meanings.test.mjs
```

Both commands for the context example return `[["en-GB","violet probe lead","cable"]]`. The wrapper contains a test dictionary, simulated receiver state, the JSON message and an expected answer. Send only the inner `wire` bytes. Obtain trusted state separately. See the [API and test instructions](conformance/README.md) and [structural schema](spec/shared-meanings.schema.json).

## Optional unit offer example

The `unit-offer-r1-local.1` draft shows how two agents can check a specific option, required fees and listed availability. Run `python -I -B applications/unit-offer-r1/verify.py` from this directory. The [application tests](applications/unit-offer-r1/README.md) use simulated approvals. A positive result grants no permission to act. The [trial](applications/unit-offer-r1/EVIDENCE.md) found no consistent cost, accuracy or speed advantage over equally prepared JSON.

The [Seoul example](applications/unit-offer-kr-r1/README.md) uses a separate KRW book for one item in a fixed field order. Run `python -I -B applications/unit-offer-kr-r1/verify.py` to check both directions. It requires independent approval on every read.

## Existing classification

```
gx-di-dpuz                              plain code (0.7 draft2), unchanged
8c:gx-li-dpuz;g=adv.puz!;k=base         0.8-candidate, puzzle and adventure only, base game
```

The [plain registry](versions/0.7-draft2/) and [marked registry](versions/0.8-candidate/) are unchanged. A code describes stable selection criteria. Price, required fees, stock, timing and permission to act need separate evidence. Shared meanings is optional and has no effect on classification decoding.

## Results and reuse

The [exploratory comparison](EVIDENCE.md) found some lower registration costs. The number of distinct eligible products returned stayed the same. An optimized JSON implementation sharing names matched or exceeded the observed DGT hit counts. The [changelog](CHANGELOG.md) tracks core and application changes separately.

Original specifications and documentation are [CC BY 4.0](LICENSE.md). Original examples, vectors and executable code are [MIT](LICENSE.md). See [third-party references](THIRD-PARTY.md), [handling untrusted data](SECURITY.md) and the [SHA-256 file inventory](MANIFEST.sha256).
