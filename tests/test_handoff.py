"""Check the join between synthetic responsibilities and a retry log."""

from copy import deepcopy
from itertools import permutations
from pathlib import Path
import subprocess
import sys
import unittest

from commons_engine import DataError, encode, parse
from tools.handoff import LIMIT, check


def delegated():
    ref = dict(job="order-6", attempt=2)
    return dict(ref, case="Delegate routes", step=7, events=[
        dict(ref, kind="receive", actor="saga"),
        dict(ref, kind="send", actor="saga", to="dispatcher"),
        dict(ref, kind="send", actor="dispatcher", to="ledger"),
        dict(ref, kind="write", actor="ledger"),
    ])


class HandoffTests(unittest.TestCase):
    def test_direct_and_delegated(self):
        log = delegated()
        before = deepcopy(log)
        result = check(log)
        self.assertEqual(log, before)
        self.assertEqual(result["expected"], log["events"])
        self.assertTrue(result["matches_example"])
        self.assertFalse(result["qualified"])
        self.assertIsNone(result["first_difference"])
        self.assertEqual(result["gaps"], [])
        self.assertEqual(result["denied"], [])

        log["case"] = "Owner coordinates"
        self.assertFalse(check(log)["matches_example"])
        log["events"][1]["to"] = "ledger"
        del log["events"][2]
        self.assertTrue(check(log)["matches_example"])

    def test_reusing_a_log_does_not_rewrite_an_earlier_result(self):
        log = delegated()
        earlier = check(log)
        log["events"][-1]["attempt"] = 3
        self.assertFalse(check(log)["matches_example"])
        self.assertTrue(earlier["matches_example"])
        self.assertEqual(earlier["log"], delegated())
        self.assertEqual(earlier["log"]["events"], earlier["expected"])

    def test_identity_is_checked_at_each_position(self):
        for field, other in (("job", "order-60"), ("attempt", 3)):
            for index in range(4):
                log = delegated()
                log["events"][index][field] = other
                result = check(log)
                self.assertTrue(all(r["result"]["value"] for r in result["roles"].values()))
                self.assertEqual(result["first_difference"], index)
                self.assertEqual(result["sequence"], "mismatch")
                self.assertFalse(result["matches_example"])

    def test_no_reordering_or_deduplication(self):
        log = delegated()
        for sequence in permutations(log["events"]):
            observed = list(sequence)
            self.assertEqual(check(dict(log, events=observed))["matches_example"], observed == log["events"])
        log["events"].append(deepcopy(log["events"][-1]))
        self.assertEqual(check(log)["first_difference"], 4)
        self.assertEqual(check(log)["sequence"], "mismatch")

    def test_incomplete_differs_from_wrong_destination(self):
        log = delegated()
        for length in range(4):
            result = check(dict(log, events=log["events"][:length]))
            self.assertEqual(result["sequence"], "incomplete")
            self.assertEqual(result["first_difference"], length)
            self.assertFalse(result["matches_example"])
        log["events"][1]["to"] = "ledger"
        self.assertEqual(check(log)["first_difference"], 1)

    def test_window_and_evidence_are_separate(self):
        for step in (-1, 0, 7, 8):
            result = check(dict(delegated(), step=step))
            self.assertEqual(result["sequence"], "match")
            self.assertEqual(result["matches_example"], step in (0, 7))
        for role in ("Disputed retry", "Disputed owner", "Disputed write"):
            result = check(dict(delegated(), case=role))
            self.assertEqual(result["sequence"], "match")
            self.assertFalse(result["matches_example"])
            self.assertEqual(len(result["gaps"]), 1)
        result = check(dict(delegated(), case="Disputed retry", step=8))
        self.assertEqual(result["denied"], ["route-retry"])
        self.assertEqual(result["gaps"], ["route-retry"])
        self.assertFalse(result["matches_example"])
        for denied in ("No return route", "Other role", "Two writers"):
            result = check(dict(delegated(), case=denied))
            self.assertEqual(result["sequence"], "match")
            self.assertTrue(result["denied"])
            self.assertFalse(result["matches_example"])

    def test_shape_and_bounds(self):
        log = delegated()
        for change in (dict(events=[None]), dict(events=log["events"] * 3), dict(step=True),
                       dict(case=[]), dict(case="unknown"), dict(attempt=False), dict(attempt=0),
                       dict(events=[dict(log["events"][0], to="ledger")]), dict(job=""),
                       dict(events=[dict(log["events"][1], attempt=True)]), dict(approved=True)):
            with self.subTest(change=change), self.assertRaises(DataError):
                check(log | change)

    def test_readme_and_cli(self):
        example = Path(__file__).resolve().parents[1] / "tools" / "handoff.md"
        raw = example.read_bytes().split(b"~~~json", 1)[1].split(b"~~~", 1)[0]
        self.assertEqual(parse(raw), delegated())
        command = [sys.executable, "-B", "-m", "tools.handoff"]
        good = subprocess.run(command, input=raw, capture_output=True, timeout=30)
        self.assertEqual(good.returncode, 0, good.stderr)
        self.assertEqual(good.stdout, encode(check(delegated())))
        for data in (raw.replace(b"{", b'{"case":"other",', 1), raw + b" " * LIMIT, b'{"private":', b"{}"):
            failed = subprocess.run(command, input=data, capture_output=True, timeout=30)
            self.assertEqual(failed.returncode, 2, failed.stderr)
            self.assertNotIn(b"private", failed.stderr)
            self.assertEqual(failed.stdout, b"")
