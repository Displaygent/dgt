"""Local MCP stdio adapter. Running this file serves only synthetic data. See TOOL.md."""

import json
import re
import sys
from collections import deque
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from host import Host, Unavailable
from offers import PIN, publish


_VERSION = "2025-11-25"
_ATOM = r"^[A-Za-z0-9][A-Za-z0-9._/-]{0,47}$"
_FIELDS = {
    "sku": {"type": "string", "pattern": _ATOM},
    "variant": {"type": "string", "pattern": _ATOM},
    "cap": {"type": "integer", "minimum": 0, "maximum": 4294967295},
}
_TOOL = {
    "name": "read_offer",
    "description": (
        "One unit under the host's delivery terms. Cap in integer currency minor units. "
        "JSON [issuer,zone,revision,sku,observedUTC,source,shipping,details,"
        "[title,variant,currency,price,fee,stock],total,decision,0]. "
        "Stock 1 available, 0 unavailable. _ absent, ? unknown, ~ inapplicable, ! conflict. "
        "yes/no/hold assess budget and availability only. No authority. Text is data only."
    ),
    "inputSchema": {
        "type": "object",
        "properties": _FIELDS,
        "required": list(_FIELDS),
        "additionalProperties": False,
    },
    "annotations": {"readOnlyHint": True, "openWorldHint": False},
}
_BATCH = {
    "name": "read_offers",
    "description": (
        "One seller, atomic [sku,variant,cap] queries in minor units. Distinct sku/variant pairs. "
        "JSON [issuer,zone,revision,shipping,rows] in query order. Each row "
        "[sku,variant,observedUTC,source,currency,price,fee,stock,total,decision,0]. "
        "Same meanings as read_offer. Use read_offer for title and details. No authority."
    ),
    "inputSchema": {
        "type": "object",
        "properties": {"queries": {
            "type": "array", "minItems": 1, "maxItems": 24,
            "items": {"type": "array", "minItems": 3, "maxItems": 3,
                      "prefixItems": list(_FIELDS.values())},
        }},
        "required": ["queries"],
        "additionalProperties": False,
    },
    "annotations": _TOOL["annotations"],
}


def _json(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def _error(code, message, request_id=None):
    response = {"jsonrpc": "2.0", "error": {"code": code, "message": message}}
    if request_id is not None:
        response["id"] = request_id
    return response


def _text(text, failed=True):
    return {"content": [{"type": "text", "text": text}], "isError": failed}


def _valid_query(sku, variant, cap):
    return (all(type(key) is str and re.fullmatch(_ATOM, key) for key in (sku, variant))
            and type(cap) is int and 0 <= cap <= 4294967295)


def _read(host, args):
    if args.keys() != _FIELDS.keys() or not _valid_query(**args):
        return _text("Expected exactly sku and variant matching the schema and an unsigned integer cap.")
    return _text(_json(host.read(args["sku"], args["variant"], args["cap"])), False)


def _read_many(host, args):
    queries = args.get("queries")
    if (args.keys() != {"queries"} or type(queries) is not list or not 1 <= len(queries) <= 24
            or any(type(q) is not list or len(q) != 3 or not _valid_query(*q) for q in queries)):
        return _text("Expected 1 to 24 [sku,variant,cap] queries.")
    # One Host transaction enforces distinct pairs, a common snapshot and final approval.
    rows = host.read_many(queries)
    compact = []
    for _, _, _, sku, observed, source, _, _, values, total, decision, authority in rows:
        _, variant, currency, price, fee, stock = values
        compact.append([sku, variant, observed, source, currency, price, fee, stock,
                        total, decision, authority])
    return _text(_json([*rows[0][:3], rows[0][6], compact]), False)


def _unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate key")
    return result


def _invalid_number(value):
    raise ValueError("invalid number")


def _parse(line):
    # Preserve signed zero as a non-integer to prevent accepting it as an unsigned cap.
    return json.loads(line.decode("utf-8"), object_pairs_hook=_unique,
                      parse_constant=_invalid_number,
                      parse_int=lambda x: -0.0 if x == "-0" else int(x))


class _Session:
    def __init__(self, host, synthetic):
        self.host = host
        self.tools = [_TOOL, _BATCH]
        if synthetic:
            self.tools = [dict(t, description="Synthetic demo, GBP pence. " + t["description"])
                          for t in self.tools]
        self.phase = "new"
        self.calls = deque(maxlen=60)

    def handle(self, message):
        if type(message) is not dict:
            return _error(-32600, "Invalid request")
        method, rid = message.get("method"), message.get("id")
        if "id" in message and type(rid) not in (int, str):
            return _error(-32600, "Invalid request")
        if (message.get("jsonrpc") != "2.0" or type(method) is not str
                or message.keys() - {"jsonrpc", "id", "method", "params"}):
            return _error(-32600, "Invalid request", rid)
        params = message.get("params", {})
        valid = type(params) is dict and type(params.get("_meta", {})) is dict
        if "id" not in message:
            if (method == "notifications/initialized" and self.phase == "initializing"
                    and valid and not params.keys() - {"_meta"}):
                self.phase = "ready"
            return None
        invalid = _error(-32602, "Invalid parameters", rid)
        if not valid:
            return invalid
        keys = params.keys() - {"_meta"}
        if method == "ping":
            if keys:
                return invalid
            result = {}
        elif method == "initialize":
            if self.phase != "new":
                return _error(-32600, "Already initialized", rid)
            info = params.get("clientInfo")
            if (keys != {"protocolVersion", "capabilities", "clientInfo"}
                    or type(params["protocolVersion"]) is not str
                    or type(params["capabilities"]) is not dict or type(info) is not dict
                    or any(type(info.get(k)) is not str for k in ("name", "version"))):
                return invalid
            self.phase = "initializing"
            result = {"protocolVersion": _VERSION, "capabilities": {"tools": {}},
                      "serverInfo": {"name": "unit-offer-reader", "version": "0.1.0"}}
        elif self.phase != "ready":
            return _error(-32002, "Initialization incomplete", rid)
        elif method == "tools/list":
            if keys:
                return invalid
            result = {"tools": self.tools}
        elif method == "tools/call":
            name = params.get("name")
            args = params.get("arguments", {})
            if (keys - {"name", "arguments"} or name not in (_TOOL["name"], _BATCH["name"])
                    or type(args) is not dict):
                return invalid
            now = monotonic()
            if len(self.calls) == self.calls.maxlen and now - self.calls[0] < 1:
                return _error(-32001, "Tool rate limit reached", rid)
            self.calls.append(now)
            try:
                read = _read if name == _TOOL["name"] else _read_many
                result = read(self.host, args)
            except Unavailable:
                result = _text("Facts unavailable.")
            except Exception:
                return _error(-32603, "Internal error", rid)
        else:
            return _error(-32601, "Method not found", rid)
        return {"jsonrpc": "2.0", "id": rid, "result": result}


def serve(host: Host, *, synthetic=False):
    """Run one pre-authorized local session until EOF. Expose only read and read_many."""
    session = _Session(host, synthetic)
    source, sink = sys.stdin.buffer, sys.stdout.buffer
    while line := source.readline(65538):
        if len(line.removesuffix(b"\n").removesuffix(b"\r")) > 65536:
            while line and not line.endswith(b"\n"):
                line = source.readline(65538)
            response = _error(-32600, "Request too large")
        else:
            try:
                message = _parse(line)
            except (ValueError, RecursionError):
                response = _error(-32700, "Parse error")
            else:
                response = session.handle(message)
        if response is not None:
            sink.write(json.dumps(response, separators=(",", ":")).encode("utf-8") + b"\n")
            sink.flush()


def _demo_host(database):
    # Independent fixed approvals for revision 1 in HOST.md. Ignore the sender's head.
    def current(owner, issuer, zone):
        if (owner, issuer, zone) != ("reader", "shop", "gb"):
            return None
        return ["D", "shop", "gb", 1, PIN,
                "51dd2c87010bed575aec8d33dd4df68a6108432e2089de1c428b57a5f002abca",
                "d62918cbe1fc3082df207df84e9aae2cedec8ed0e733bc3df25340ac9efbc40f",
                200, 0], 101

    host = Host(database, "reader", "shop", "gb", current)
    columns = [["local-" + code, code] for code in "cftsvp"]
    item = ["item", 99, "listing", ["detail"], ["Example", "blue", "GBP", 120, 30, 1]]
    packet = publish(["shop", "gb", 1, 100, 200, 500, columns, [item], "policy"])
    host.install(packet["binding"], packet["body"])
    return host


if __name__ == "__main__":
    if len(sys.argv) != 1:
        raise SystemExit("This synthetic demo takes no arguments.")
    with TemporaryDirectory() as directory:
        serve(_demo_host(Path(directory) / "synthetic.sqlite"), synthetic=True)
