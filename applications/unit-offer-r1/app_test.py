"""Synthetic seller and recipient integration tests. No online resources."""
from pathlib import Path
import hashlib
import itertools
import json
import sys
import unittest

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
from demo import compact, sample, send, receive, self_describing
from offers import Reader
from decisions import assess
from registration import register


def approve(source):
    return hashlib.sha256(source).hexdigest()


class Application(unittest.TestCase):
    def test_reject_unreviewed_change_or_expiry(self):
        source = compact(sample["source"])
        accepted = sample["approved"]
        self.assertEqual(approve(source), accepted)
        for before, after in [(b"1200", b"1000"), (b"300", b"200"), (b"blue", b"red"),
                              (b"P-7", b"P-8"), (b'"p"', b'"f"'), (b"store.example", b"other")]:
            edited = source.replace(before, after)
            self.assertNotEqual(source, edited)
            with self.assertRaises(ValueError):
                register(edited, accepted, sample["reviewer"], sample["at"])
        dirty = b" " + source
        with self.assertRaises(ValueError):
            register(dirty, approve(dirty), sample["reviewer"], sample["at"])
        for at in (sample["at"] - 1, sample["heads"]["native"][7]):
            with self.assertRaises(ValueError):
                register(source, accepted, sample["reviewer"], at)

    def test_all_layouts_normalize_to_one_head(self):
        for perm in itertools.permutations(range(6)):
            source = json.loads(compact(sample["source"]))
            source[6] = [source[6][i] for i in perm]
            row = source[7][0]
            row[4] = [row[4][i] for i in perm]
            raw = compact(source)
            p = register(raw, approve(raw), sample["reviewer"], sample["at"])
            self.assertEqual(p["head"], sample["heads"]["native"])
            self.assertEqual(p["binding"], b"")

    def test_checked_handoff(self):
        for kind in ("native", "mapped"):
            part = send(kind)
            result = receive(kind, part)
            self.assertEqual(result, sample["expected"])
            self.assertFalse(self_describing(result)["actionAuthorized"])
            part["data"]["ticket"] = "different"
            with self.assertRaises(ValueError):
                receive(kind, part)

    def test_policy_boundaries(self):
        h = sample["heads"]["native"]
        now = sample["at"]
        part = send("native")
        obj = Reader(sample["reader"], h[1], h[2])
        obj.install(h, now, b"", part["data"]["body"].encode())
        def batch(queries):
            return [obj.read(h, now, *q) for q in queries]
        for purpose, answer in [("checkout", "yes"), ("delivery_free", "no"), ("money_only", "yes")]:
            self.assertEqual(assess(batch, [sample["query"]], purpose), [answer])
        with self.assertRaises(ValueError):
            assess(batch, [sample["query"]], "purchase")


if __name__ == "__main__":
    unittest.main()
