# DGT · one reviewed offer, many readers

**Application draft `unit-offer-r1-local.1` · [한국어](README.ko.md)**

A seller can prepare its layout once, let a trusted reviewer approve exact records and distribute a single snapshot to independent applications. The reader can recover the option, price, unavoidable fees, availability and evidence without a Displaygent account, network access or a model. It cannot place an order. The optional mapping uses [DGT shared meanings](https://github.com/Displaygent/dgt/blob/v0.8.0-candidate.2/spec/SHARED-MEANINGS.en.md). The offer format is a separate local application draft. The published DGT registry and wire version are unchanged.

## Run offline

Unpack in a new folder. Python 3.11+ or Node.js 24.2.0+ suffices for one side. The full verification command uses both runtimes. No dependency installation or service credentials are needed. Verify the archive digest through an independent channel before running any code. All supplied records, approvals and clocks are synthetic.

```sh
python -I -B verify.py
python -I -B demo.py --plain
node demo.mjs
```

Python alone can run `python -I -B verify.py --python-only`. Node alone can run `node test.mjs` and `node app_test.mjs`. On Windows the `py` launcher can replace `python`. The cross-language CLI requires Node on PATH. The demonstration reads a blue cup at 1,200 pence plus 300 pence. A cap of 1,500 qualifies. A cap of 1,499 fails. The trailing zero always means no authority. The example timestamp belongs to its simulated clock.

## Connect two independent parties

1. Agree on the [profile](CONTRACT.md), [book](book.json), time, destination and a trusted process for reviewing evidence and publishing current heads. Authenticate each host separately. Use the [schema](SCHEMA.md) as a preliminary check.
2. Use [register](REGISTRATION.md) on the seller side. Prefer normalized delivery unless readers need local column names. Store the original reviewed record separately. Read the [migration instructions](MIGRATION.md) before changing a layout, revision or destination.
3. Admit each approved head independently of its packet. Pass bytes to `Reader.install`. The current head is required again on lookup. [Host](HOST.md) shows how to reuse an approved snapshot across calls and recover through SQLite. A replacement, withdrawal or conflict invalidates the old snapshot. Review [deployment limits](SECURITY.md) before handling real data.
4. Use the exact same result through the [SDK, CLI, A2A Part or optional skill](TRANSPORT.md). The [local MCP example](TOOL.md) serves a different synthetic listing. A reader without a DGT implementation may request a bounded, descriptive JSON view from an already trusted host. It cannot validate a DGT message by guessing its meaning.

`decisions.py` and `decisions.mjs` expose `assess(readMany, queries, purpose)` for three read-only examples. Supply only a trusted atomic reader for one snapshot. In Python use `host.read_many`. In Node call the synchronous reader for the requested rows inside a host-controlled snapshot and recheck approval before returning. Each query is `[sku, variant, cap]`. The allowed purposes are `checkout` (cost plus listed availability), `delivery_free` (also require zero unavoidable fees) and `money_only` (ignore stock). A price-only success can describe an unavailable product. No result confers authorization, suitability, recommendation or permission to publish.

[Evidence](EVIDENCE.md) · [Changes](CHANGELOG.md) · [License and attribution](LICENSE.md) · [File inventory](ALLOWLIST.txt)
