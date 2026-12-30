"""Exercise the actual stdio subprocess from a separate working directory."""

import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
ARGS = {"sku": "item", "variant": "blue", "cap": 150}
INIT = {"protocolVersion": "2025-11-25", "capabilities": {},
        "clientInfo": {"name": "local-test", "version": "1"}}
READY = {"jsonrpc": "2.0", "method": "notifications/initialized"}


def request(rid, method, **params):
    return {"jsonrpc": "2.0", "id": rid, "method": method, "params": params}


def call(rid, args=ARGS):
    return request(rid, "tools/call", name="read_offer", arguments=args)


def batch(rid, queries, **extra):
    return request(rid, "tools/call", name="read_offers", arguments=dict(queries=queries, **extra))


def revocation_server():
    # Revoke during the second lookup's final check, then try a stale approval.
    from dataclasses import replace
    from offers import tombstone
    from read_tool import _demo_host, serve

    with TemporaryDirectory() as directory:
        demo = _demo_host(Path(directory) / "synthetic.sqlite")
        initial = demo.current("reader", "shop", "gb")
        events = iter([initial, initial, initial, (tombstone("shop", "gb", 2), 102),
                       (initial[0], 103)])
        serve(replace(demo, current=lambda *_: next(events)), synthetic=True)


class ToolTests(unittest.TestCase):
    def exchange(self, *messages, revoke=False, initialize=True):
        if initialize:
            messages = (request(0, "initialize", **INIT), READY, *messages)
        data = b"".join((m if isinstance(m, bytes) else json.dumps(m).encode()) + b"\n"
                        for m in messages)
        target = [HERE / "test_tool.py", "--revocation"] if revoke else [HERE / "read_tool.py"]
        with TemporaryDirectory() as cwd:
            process = subprocess.run([sys.executable, "-I", "-B", *target], input=data,
                                     capture_output=True, timeout=15, cwd=cwd, check=True)
        self.assertEqual(process.stderr, b"")
        replies = [json.loads(line) for line in process.stdout.splitlines()]
        for reply in replies:
            self.assertEqual(reply["jsonrpc"], "2.0")
            self.assertNotEqual("result" in reply, "error" in reply)
        if initialize:
            self.assertEqual(replies.pop(0)["result"]["capabilities"], {"tools": {}})
        return replies

    def test_lifecycle_and_negotiation(self):
        init = request("start", "initialize", **dict(INIT, protocolVersion="newer"))
        replies = self.exchange(request(1, "tools/list"), request(2, "ping"),
                                request(3, "initialize"), init, call(4), READY,
                                request(5, "initialize", **INIT), request(6, "ping"),
                                initialize=False)
        before, ping, bad, handshake, early, duplicate, after = replies
        self.assertEqual(before["error"]["code"], -32002)
        self.assertEqual(ping["result"], {})
        self.assertEqual(bad["error"]["code"], -32602)
        self.assertEqual(handshake["id"], "start")
        self.assertEqual(handshake["result"]["protocolVersion"], "2025-11-25")
        self.assertEqual(early["error"]["code"], -32002)
        self.assertEqual(duplicate["error"]["code"], -32600)
        self.assertEqual(after["result"], {})

    def test_discovery_and_budget(self):
        listing, yes, no, wrong = self.exchange(
            request(1, "tools/list"), call("ok"), call(3, dict(ARGS, cap=149)),
            call(4, dict(ARGS, variant="red")))
        tool, many = listing["result"]["tools"]
        self.assertEqual(many["name"], "read_offers")
        self.assertEqual(many["annotations"], tool["annotations"])
        self.assertIn("Synthetic", many["description"])
        self.assertFalse(many["inputSchema"]["additionalProperties"])
        self.assertEqual(many["inputSchema"]["required"], ["queries"])
        self.assertEqual(tool["name"], "read_offer")
        self.assertIn("Synthetic", tool["description"])
        self.assertTrue(tool["annotations"]["readOnlyHint"])
        self.assertFalse(tool["inputSchema"]["additionalProperties"])
        self.assertEqual(set(tool["inputSchema"]["required"]), set(ARGS))
        self.assertEqual(yes["id"], "ok")
        row = ["shop", "gb", 1, "item", 99, "listing", "policy", ["detail"],
               ["Example", "blue", "GBP", 120, 30, 1], 150, "yes", 0]
        for reply, decision in [(yes, "yes"), (no, "no")]:
            self.assertFalse(reply["result"]["isError"])
            text, = reply["result"]["content"]
            self.assertEqual(text["type"], "text")
            row[-2] = decision
            self.assertEqual(json.loads(text["text"]), row)
        self.assertTrue(wrong["result"]["isError"])
        self.assertNotIn("listing", str(wrong))

    def test_batch_demo_and_rejections(self):
        query = ["item", "blue", 150]
        bad = [None, [], [query] * 25, [ARGS], [query + [0]], [["item", "blue", True]],
               [["item", "blue", 150.0]], [query, ["item", "blue", 149]],
               [query, ["item", "red", 150]], [query, ["absent", "blue", 150]]]
        good, *denied = self.exchange(batch(1, [query]), batch(2, [query], issuer="other"),
                                      *(batch(i, q) for i, q in enumerate(bad, 3)))
        self.assertFalse(good["result"]["isError"])
        text, = good["result"]["content"]
        self.assertEqual(json.loads(text["text"]), ["shop", "gb", 1, "policy", [
            ["item", "blue", 99, "listing", "GBP", 120, 30, 1, 150, "yes", 0]]])
        self.assertEqual(len(denied), len(bad) + 1)
        for reply in denied:
            self.assertTrue(reply["result"]["isError"])
            self.assertNotIn("listing", str(reply))

    def test_batch_two_items_one_snapshot(self):
        from host import Host
        from offers import PIN
        from read_tool import _Session

        body = (b'[100,"policy",[["item",99,"listing",["detail"],["Example","blue","GBP",120,30,1]],'
                b'["other",98,"ref-2",["other-detail"],["Sample","amber","GBP","!",0,"?"]]]]')
        digest = "94b7bf72a7d5b72990d4dfcef50d1d61073f3f6bf145e3e69c41fbd0ee5d2755"
        checks = []

        def current(*route):
            checks.append(route)
            return ["D", "shop", "gb", 1, PIN, "", digest, 200, 0], 101

        with TemporaryDirectory() as directory:
            host = Host(Path(directory) / "two.sqlite", "reader", "shop", "gb", current)
            self.assertEqual(host.install(b"", body), 2)
            checks.clear()
            session = _Session(host, synthetic=True)
            session.handle(request(0, "initialize", **INIT))
            session.handle(READY)
            queries = [["other", "amber", 200], ["item", "blue", 149]]
            result = session.handle(batch(1, queries))["result"]
            self.assertEqual(checks, [("reader", "shop", "gb")] * 2)
            self.assertFalse(result["isError"])
            text, = result["content"]
            self.assertEqual(json.loads(text["text"]), ["shop", "gb", 1, "policy", [
                ["other", "amber", 98, "ref-2", "GBP", "!", 0, "?", "?", "hold", 0],
                ["item", "blue", 99, "listing", "GBP", 120, 30, 1, 150, "no", 0]]])
            for rid, invalid in enumerate([["item", "red", 150], ["other", "amber", 0]], 2):
                denied = session.handle(batch(rid, [queries[0], invalid]))["result"]
                self.assertTrue(denied["isError"])
                self.assertNotIn("ref-2", str(denied))

    def test_bad_arguments_and_untrusted_controls(self):
        bad = [{}, dict(ARGS, sku="bad\n"), dict(ARGS, variant=["blue"])]
        bad += [dict(ARGS, cap=c) for c in (-1, 4294967296, True, None, "150", 150.0)]
        bad += [dict(ARGS, **{key: "injected"}) for key in
                ("path", "head", "owner", "issuer", "zone", "now", "approval", "permissions")]
        signed_zero = json.dumps(call(30)).encode().replace(b"150", b"-0")
        replies = self.exchange(*(call(i, args) for i, args in enumerate(bad, 1)), signed_zero,
                                call(31))
        self.assertEqual(len(replies), len(bad) + 2)
        for denied in replies[:-1]:
            self.assertTrue(denied["result"]["isError"])
            self.assertNotIn("injected", str(denied))
        self.assertFalse(replies[-1]["result"]["isError"])

    def test_protocol_errors_and_recovery(self):
        replies = self.exchange(b"{", b"\xff", b'{"id":1,"id":2}', b"[]", b"x" * 70000,
                                request(None, "ping"), request(True, "ping"),
                                request(1, "install"), request(2, "tools/list", cursor="x"),
                                request(3, "tools/call", name="publish", arguments=ARGS),
                                request(4, "tools/call", name="read_offer", arguments=ARGS, now=1),
                                call(5, []), call(6))
        self.assertEqual([r["error"]["code"] for r in replies[:-1]],
                         [-32700] * 3 + [-32600] * 4 + [-32601] + [-32602] * 4)
        self.assertFalse(replies[-1]["result"]["isError"])

    def test_revocation_during_read_and_stale_head(self):
        notification = call(9)
        del notification["id"]
        good, withdrawn, stale = self.exchange(notification, call(1), call(2), call(3), revoke=True)
        self.assertFalse(good["result"]["isError"])
        for reply in (withdrawn, stale):
            self.assertEqual(reply["result"], {
                "isError": True, "content": [{"type": "text", "text": "Facts unavailable."}]})

    def test_batch_revocation_during_final_check(self):
        query = [["item", "blue", 150]]
        good, withdrawn, stale = self.exchange(batch(1, query), batch(2, query), call(3), revoke=True)
        self.assertFalse(good["result"]["isError"])
        for reply in (withdrawn, stale):
            self.assertTrue(reply["result"]["isError"])
            self.assertNotIn("listing", str(reply))


if __name__ == "__main__":
    if sys.argv[1:] == ["--revocation"]:
        revocation_server()
    else:
        unittest.main()
