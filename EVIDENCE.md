# Evidence and limits

This is a candidate interoperability profile. Its main purpose is to let two independent implementations reuse an approved meaning. We recommend limited use for reviewed mappings. No certification, general performance advantage or improvement in live search ranking has been demonstrated.

## What was measured

An exploratory retrieval study used an earlier implementation of the meaning exchange with 64 public product records from four stores, 48 constructed requests and two store orders. For each model and method that gave 96 request executions and 94 eligible request–product pairs covering 42 different eligible products. The two orders repeat requests. They are not independent samples.

Each method used the same read-only tool, capabilities, eligibility rules and request order. A local JSON index learned names separately. Shared JSON reused reviewed names. DGT reused codes in a pinned dictionary. The accounting included initial registration and validation, tool calls, model input and output, and final processing. The models received filtered candidates. The test did not measure direct model decoding of the codes, conversion of arbitrary speech to structured requests, manual approval time or live customer demand.

### Equal per-route budgets

The limits were 25,200 model tokens and 144 seconds per order. The measured sequence was truncated before the first task exceeding either limit. Tokens bound these runs. A hit is an eligible request–product pair in the returned list. A product can be counted again on a different request. An unfinished request adds no hits.

| Model | Local JSON hits | Shared JSON hits | DGT hits | Local JSON → DGT completed requests |
|---|---:|---:|---:|---:|
| gpt-6-luna | 60 | 60 | 59 | 64 → 64 |
| gpt-6.1-terra | 60 | 60 | 60 | 64 → 64 |
| gpt-6.2-sol | 60 | 62 | 62 | 64 → 66 |

All nine cells returned 28 distinct eligible products and zero observed ineligible products. Sol returned the same additional product on two requests. Shared JSON achieved the same increase. Luna omitted one eligible item despite receiving the same candidates. A single observation cannot establish the cause of that omission.

### Complete workload, without truncation

Values include both orders. Each cell gives model tokens, elapsed seconds and eligible hits out of 94.

| Model | Local JSON | Shared JSON | DGT |
|---|---:|---:|---:|
| Luna | 67,729 / 199.10 / 94 | 66,157 / 191.51 / 94 | 66,155 / 196.37 / 93 |
| Terra | 67,030 / 342.57 / 94 | 64,510 / 331.68 / 94 | 64,593 / 330.44 / 94 |
| Sol | 65,706 / 243.93 / 94 | 62,859 / 249.58 / 94 | 62,859 / 244.25 / 94 |

Elapsed times include service variability. Small differences cannot be attributed to serialization. Terra finished with fewer tokens and less time than local JSON at equal accuracy. Shared JSON used 83 fewer tokens than DGT for Terra. Sol took slightly longer with DGT than local JSON. The comparison gives no consistent advantage over sharing names with JSON.

A separate transfer check rotated models across two additional stores and 24 new requests. All methods returned 126 of 126 eligible hits across six routes at the original budget. Identical inputs reused measured responses with equal cost accounting. These are repeated opportunities, not 126 unique products.

## What can be reproduced here

The [offline tests](conformance/README.md) reproduce encoding, validation, compatibility and selected failure cases using invented material. The aggregate observations above are historical. The reviewed contextual authoring example and final reference validators were prepared afterwards. Their effects on model accuracy, latency and token usage remain unmeasured. No source catalog, model transcript or private review data is distributed. A third-party deployment and a live ranking experiment remain open work.
