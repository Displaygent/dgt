"""Run with python -B tests/host_test.py. Uses only synthetic, temporary data."""

import json
import sqlite3
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from threading import Barrier
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
VECTORS = ROOT / "vectors.json"
sys.path.insert(0, str(ROOT))

import offers
from host import Host, Unavailable


def count_installs():
    return patch.object(offers.Reader, "install", autospec=True, side_effect=offers.Reader.install)


class HostTests(unittest.TestCase):
    codec = offers.DGT

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "local.sqlite"
        self.now, self.calls = 101, []
        self.first = self.packet(1)
        self.head = self.first["head"]

    def packet(self, revision, price=120, until=200, columns="cftsvp"):
        binding = [["local-" + code, code] for code in columns]
        item = ["item", 99, "listing", ["detail"], ["Example", "blue", "GBP", price, 30, 1]]
        return offers.publish(["shop", "gb", revision, 100, until,
                               500 if binding else 0, binding, [item], "policy"], self.codec)

    def current(self, *route):
        self.calls.append(route)
        return self.head, self.now

    def host(self, approval=None, owner="reader"):
        return Host(self.path, owner, "shop", "gb", approval or self.current, self.codec)

    def install_first(self):
        self.assertEqual(self.host().install(self.first["binding"], self.first["body"]), 1)

    def read(self, host=None):
        return (host or self.host()).read("item", "blue", 150)

    def test_restart_detached_read_and_duplicate_delivery(self):
        self.assertEqual(self.host().advance(), "pending")
        self.install_first()
        self.assertEqual(self.host().advance(), "active")
        self.calls.clear()
        row = self.read()
        self.assertEqual(self.calls, [("reader", "shop", "gb")] * 2)
        self.assertEqual(row[-3:], [150, "yes", 0])
        row[7].clear()
        row[8][3] = 0
        self.assertRaises(Unavailable, self.install_first)
        self.assertEqual(self.read()[7:9], [["detail"], ["Example", "blue", "GBP", 120, 30, 1]])
        self.assertRaises(Unavailable, self.host().read, "item", "red", 150)
        self.assertRaises(Unavailable, self.host().read, "item", "blue", True)
        self.assertRaises(TypeError, self.host().read, "item", "blue", 150, head=self.head)

    def test_native_route_and_denied_reader(self):
        packet = self.packet(1, columns="")
        self.head = packet["head"]
        self.assertEqual(self.host().install(b"", packet["body"]), 1)
        self.assertRaises(Unavailable, self.read, self.host(owner="other"))
        self.assertRaises(Unavailable, self.read, self.host(lambda *_: None))
        self.assertRaises(Unavailable, self.read, self.host(lambda *_: (self.head, True)))
        self.assertEqual(self.read()[-3:], [150, "yes", 0])

    def test_failed_install_retires_body_and_persists_clock(self):
        self.install_first()
        new = self.packet(2, price=121)
        self.head = new["head"]
        self.assertRaises(Unavailable, self.host().install, b"", b"bad")
        self.assertEqual(self.host().advance(), "pending")
        self.head, self.now = self.first["head"], 130
        self.assertRaises(Unavailable, self.read)
        self.head, self.now = new["head"], 129
        self.assertRaises(Unavailable, self.host().install, b"", new["body"])
        self.now = 130
        self.assertRaises(Unavailable, self.host().install, new["binding"], new["body"])
        self.assertEqual(self.host().install(b"", new["body"]), 1)
        self.assertEqual(self.read()[-3:], [151, "no", 0])

    def test_bad_lookup_advances_but_wrong_route_cannot(self):
        self.install_first()
        wrong = self.packet(3)["head"]
        wrong[1] = "other-shop"
        self.assertRaises(Unavailable, self.read, self.host(lambda *_: (wrong, 400)))
        self.assertEqual(self.read()[2], 1)
        self.head = self.packet(2)["head"]
        self.assertRaises(Unavailable, self.host().read, None, None, None)
        self.head = self.first["head"]
        self.assertRaises(Unavailable, self.read)

    def test_changed_binding_and_failed_delivery(self):
        self.install_first()
        changed = self.packet(2, columns="pfcstv")
        self.head = changed["head"]
        self.assertRaises(Unavailable, self.host().install, changed["binding"], b"bad")
        self.assertRaises(Unavailable, self.host().install, b"", changed["body"])
        original_order = self.packet(3)
        self.head = original_order["head"]
        self.assertRaises(Unavailable, self.host().install, b"", original_order["body"])
        self.assertEqual(self.host().install(original_order["binding"], original_order["body"]), 1)

    def test_body_expiry_retains_binding_only_until_map_expiry(self):
        self.install_first()
        self.now = 200
        self.assertEqual(self.host().advance(), "expired")
        self.assertRaises(Unavailable, self.read)
        new = self.packet(2, until=400)
        self.head = new["head"]
        self.assertEqual(self.host().install(b"", new["body"]), 1)
        self.assertEqual(self.read()[2], 2)
        self.now = 500
        self.assertEqual(self.host().advance(), "expired")
        self.now = 399
        self.assertRaises(Unavailable, self.read)
        with closing(sqlite3.connect(self.path)) as db:
            row = db.execute("SELECT binding, body FROM unit_offer_r1").fetchone()
        self.assertEqual(row, (b"", b""))

    def test_conflict_quarantines_both_until_higher_head(self):
        self.install_first()
        alternate = self.packet(1, price=99)["head"]
        for head in [alternate, self.first["head"], alternate]:
            self.head = head
            self.assertRaises(Unavailable, self.host().advance)
            self.assertRaises(Unavailable, self.read)
        new = self.packet(2)
        self.head = new["head"]
        self.assertRaises(Unavailable, self.host().install, b"", new["body"])
        self.assertEqual(self.host().install(new["binding"], new["body"]), 1)

    def denied_at_return(self, last):
        events = [(self.head, self.now), last]
        self.assertRaises(Unavailable, self.read, self.host(lambda *_: events.pop(0)))
        self.assertEqual(events, [])

    def test_final_check_rejects_denial_or_expiry(self):
        self.install_first()
        self.denied_at_return(None)
        self.denied_at_return((self.head, 200))
        self.assertRaises(Unavailable, self.read)
        self.now = 200
        self.assertEqual(self.host().advance(), "expired")

    def test_final_withdrawal_survives_restart_and_clears_map(self):
        self.install_first()
        withdrawn = offers.tombstone("shop", "gb", 2, self.codec)
        self.denied_at_return((withdrawn, 102))
        self.now = 103
        self.assertRaises(Unavailable, self.host().advance)
        self.head = withdrawn
        self.assertEqual(self.host().advance(), "revoked")
        self.assertRaises(Unavailable, self.install_first)
        new = self.packet(3)
        self.head = new["head"]
        self.assertRaises(Unavailable, self.host().install, b"", new["body"])

    def test_corrupt_saved_body_cannot_supply_a_result(self):
        self.install_first()
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("UPDATE unit_offer_r1 SET body=?", (self.packet(1, price=1)["body"],))
        self.assertRaises(Unavailable, self.read)

    def test_same_host_reuses_only_the_exact_approved_snapshot(self):
        host = self.host()
        with count_installs() as installs:
            host.install(self.first["binding"], self.first["body"])
            self.now += 1
            self.read(host)[8][3] = 0
            self.assertEqual(self.read(host)[8][3], 120)
            self.assertEqual(host.advance(), "active")
            with ThreadPoolExecutor(max_workers=3) as pool:
                rows = list(pool.map(self.read, [host] * 3))
            self.assertEqual([row[2] for row in rows], [1, 1, 1])
            self.assertEqual(installs.call_count, 1)
            reopened = self.host()
            self.assertEqual(self.read(reopened)[2], 1)
            self.assertEqual(installs.call_count, 2)
            new = self.packet(2)  # identical binding and body, different approved head
            self.head = new["head"]
            reopened.install(b"", new["body"])
            self.assertEqual(self.read(host)[2], 2)
            self.assertEqual(installs.call_count, 4)

    def test_warm_host_rejects_changed_body_or_binding_even_after_reopen(self):
        host = self.host()
        binding, body = self.first["binding"], self.first["body"]
        host.install(binding, body)
        for bad in [(binding, self.packet(1, price=121)["body"]),
                    (self.packet(1, columns="pfcstv")["binding"], body)]:
            with count_installs() as installs:
                with closing(sqlite3.connect(self.path)) as db, db:
                    db.execute("UPDATE unit_offer_r1 SET binding=?, body=?", bad)
                self.assertRaises(Unavailable, self.read, host)
                self.assertRaises(Unavailable, self.read)
                self.assertEqual(installs.call_count, 2)
                with closing(sqlite3.connect(self.path)) as db, db:
                    db.execute("UPDATE unit_offer_r1 SET binding=?, body=?", (binding, body))
                self.assertEqual(self.read(host)[2], 1)
                self.assertEqual(installs.call_count, 3)

    def test_denial_or_storage_loss_forces_a_fresh_install(self):
        decisions = []
        host = self.host(lambda *route: decisions.pop(0) if decisions else self.current(*route))
        host.install(self.first["binding"], self.first["body"])
        with count_installs() as installs:
            decisions.extend([(self.head, self.now), None])
            self.assertRaises(Unavailable, self.read, host)
            self.assertEqual(installs.call_count, 0)
            self.assertEqual(self.read(host)[2], 1)
            self.assertEqual(installs.call_count, 1)
            with closing(sqlite3.connect(self.path)) as db, db:
                db.execute("DELETE FROM unit_offer_r1")
            self.assertRaises(Unavailable, self.read, host)
            self.install_first()
            self.assertEqual(self.read(host)[2], 1)
            self.assertEqual(installs.call_count, 3)

    def test_batch_one_install_two_checks_detached_results_in_request_order(self):
        items = [[f"sku-{i}", 99, "source", ["detail"], ["Example", "blue", "GBP", i, 0, 1]]
                 for i in range(24)]
        packet = offers.publish(["shop", "gb", 1, 100, 200, 0, [], items, "policy"], self.codec)
        self.head = packet["head"]
        self.host().install(b"", packet["body"])
        host = self.host()
        queries = [[item[0], "blue", 12] for item in reversed(items)]
        self.calls.clear()
        with count_installs() as installs:
            rows = host.read_many(queries)
            self.assertEqual(self.calls, [("reader", "shop", "gb")] * 2)
            self.assertEqual([row[3] for row in rows], [query[0] for query in queries])
            self.assertEqual([row[-2] for row in rows], ["no"] * 11 + ["yes"] * 13)
            rows[0][7].clear()
            self.assertEqual(host.read_many(queries[:1])[0][7], ["detail"])
            self.assertEqual(installs.call_count, 1)
        for bad in [[], None, tuple(queries), queries + [["extra", "blue", 0]],
                    [tuple(queries[0])], [queries[0][:2]], [queries[0], ["sku-23", "blue", 99]],
                    [queries[0], ["missing", "blue", 1]], [queries[0], ["sku-22", "blue", True]]]:
            self.assertRaises(Unavailable, host.read_many, bad)

    def test_batch_withdrawal_blocks_warm_reader_and_restart(self):
        decisions = []
        host = self.host(lambda *route: decisions.pop(0) if decisions else self.current(*route))
        host.install(self.first["binding"], self.first["body"])
        withdrawn = offers.tombstone("shop", "gb", 2, self.codec)
        decisions.extend([(self.head, self.now), (withdrawn, self.now + 1)])
        self.assertRaises(Unavailable, host.read_many, [["item", "blue", 150]])
        self.now += 2
        self.assertRaises(Unavailable, self.read, host)
        self.assertRaises(Unavailable, self.read)
        self.head = withdrawn
        self.assertEqual(host.advance(), "revoked")

    def test_same_database_serializes_duplicate_writers(self):
        barrier = Barrier(4)

        def attempt(_):
            host = self.host()
            barrier.wait(timeout=10)
            try:
                return host.install(self.first["binding"], self.first["body"])
            except Unavailable:
                return 0

        with ThreadPoolExecutor(max_workers=4) as pool:
            self.assertEqual(sum(pool.map(attempt, range(4))), 1)
        self.assertEqual(self.read()[2], 1)

    @unittest.skipUnless(VECTORS.is_file(), "no conformance vectors supplied")
    def test_consumer_vectors_with_reopen_after_every_operation(self):
        checked = 0
        for index, case in enumerate(json.loads(VECTORS.read_bytes())):
            if case["format"] != self.codec.format:
                continue
            path = self.path.with_name(f"case-{index}.sqlite")
            for step, (op, args, expected) in enumerate(case["steps"]):
                if op not in ("advance", "install", "read"):
                    continue
                with self.subTest(case=case["name"], step=step):
                    self.head, self.now, *payload = args
                    host = Host(path, *case["route"], self.current, self.codec)
                    if op == "install":
                        payload = [value.encode("utf-8") for value in payload]
                    operation = getattr(host, op)
                    if expected is None:
                        self.assertRaises(Unavailable, operation, *payload)
                    else:
                        self.assertEqual(json.dumps(operation(*payload)), json.dumps(expected))
                    checked += 1
        self.assertGreater(checked, 0)


if __name__ == "__main__":
    unittest.main()
