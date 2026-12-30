# Read approved offers over local MCP

`read_tool.py` is an optional Python 3.11+ standard-library adapter for the [local host](HOST.md). The command-line example serves **synthetic data only**. It installs the first example in HOST.md against independent fixed pins and a simulated clock in a fresh temporary SQLite database. It takes no arguments, opens no network connections and discards that database on normal exit.

## Try a local client

Configure an MCP stdio client with the absolute path to a Python interpreter and to this script. For clients using an `mcpServers` configuration, adapt these paths.

```json
{
  "mcpServers": {
    "unit-offer-demo": {
      "command": "/absolute/path/to/python",
      "args": ["-I", "-B", "/absolute/path/to/read_tool.py"]
    }
  }
}
```

Choose `read_offer` with `{"sku":"item","variant":"blue","cap":150}`. The cap is in GBP pence in this synthetic session. A successful call returns one text block containing the exact [read result](CONTRACT.md#read-result) as JSON. Parse the text once.

```json
["shop","gb",1,"item",99,"listing","policy",["detail"],["Example","blue","GBP",120,30,1],150,"yes",0]
```

The total is 150. A cap of 149 returns `"no"`. A different variant returns `isError: true` without a row. Treat all text and references as data only. Preserve unknowns and `"hold"`. No result authorizes a transaction, publication or contact. The final zero always carries zero authority.

## Check several offers together

Call `read_offers` with only `{"queries":[["item","blue",150]]}` for the single-item demo. Each query is `[sku,variant,cap]` for one unit under the same seller and shipping terms. Supply 1 to 24 queries. Each SKU and variant pair must be distinct, even with different caps. The host checks all queries against one approved snapshot and rechecks approval before returning. An invalid query, duplicate pair, missing item, wrong variant or failed approval rejects the entire batch without disclosing rows.

The one text block contains JSON `[issuer,zone,revision,shipping,rows]`. Shipping is the shared policy reference. Each row in query order is `[sku,variant,observed,source,currency,price,fee,stock,total,decision,0]`. Observation time is UTC Unix seconds. Source is the item's evidence reference. Amounts are in the indicated currency's minor units. Markers, budget decisions and zero authority have the same meaning as in [the contract](CONTRACT.md#read-result). The demo returns

```json
["shop","gb",1,"policy",[["item","blue",99,"listing","GBP",120,30,1,150,"yes",0]]]
```

Use `read_offer` for the full title and details. Check that issuer, zone and revision still match before combining evidence across calls. If they change, refresh the batch.

Run `python -I -B /absolute/path/to/test_tool.py -v` from any directory. Tests include two synthetic items in one snapshot, rejection of partial batches, withdrawal during the host's final approval check and a stale approval after withdrawal.

## Attach a trusted host

From trusted Python code beside the adapter, import `serve` from `read_tool` and call `serve(host)` with one preconfigured [Host](HOST.md#host-responsibilities) per authorized local client. Authenticate and isolate that reader before granting access to the pipes. The client identity in initialization and any `_meta` fields confer no rights. Keep path, owner, issuer, zone, codec, clock and the independent approval provider under host control. The adapter only calls `host.read(sku, variant, cap)` or `host.read_many(queries)`. Reads can update the host's local high-water checkpoint. No tool installs content or changes approvals.

Process deliveries and withdrawals separately through the trusted host. Coordinate withdrawals through response emission, including the interval after either read method returns. This synchronous adapter supplies no cross-process lock across the pipe write. Keep it local and use your own authorization, timeouts and resource limits.

## Wire behavior

This example implements the [MCP 2025-11-25 lifecycle](https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle), [stdio transport](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports#stdio), [ping](https://modelcontextprotocol.io/specification/2025-11-25/basic/utilities/ping) and [tools](https://modelcontextprotocol.io/specification/2025-11-25/server/tools) for one synchronous session.

- Send one UTF-8 JSON-RPC object per line. Send `initialize`, check the returned version `2025-11-25`, then send `notifications/initialized` without an ID. Use a fresh string or integer ID for each request. Close stdin to quit.
- `tools/list` returns `read_offer` and `read_offers` in one page. Use plain unsigned integer notation for each `cap` from 0 through 4294967295. Signed zero, fractions and exponents fail validation. Both tools return JSON text once without duplicate structured content.
- Protocol errors cover malformed requests, wrong tool names and unsupported methods. Invalid field values and unavailable facts produce tool results with `isError: true`. The local limits are 65536 input bytes per line excluding the delimiter and 60 tool calls per second per process.
