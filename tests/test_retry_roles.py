"""Independent expectations for the synthetic retry walkthrough."""

from pathlib import Path
from shutil import copytree
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from commons_engine import DataError, digest, encode, parse
from tools import retry_roles as demo


class RetryRolesTests(unittest.TestCase):
    def test_responsibilities_at_last_open_step(self):
        expected = {
            # Retry receiver, single writer, direct write.
            "Owner coordinates": (True, True, True),
            "Delegate routes": (True, True, True),
            "No return route": (True, False, True),
            "Delegate writes": (True, False, False),
            "Two writers": (True, False, True),
            "Owner gets retry": (False, True, True),
            "Receiver writes": (True, False, False),
            "Saga leads writes": (True, False, True),
            "Other role": (True, True, False),
            "Higher layer": (True, True, False),
            "No partial work": (False, True, True),
            "Disputed retry": (None, True, True),
            "Disputed owner": (True, None, True),
            "Disputed write": (True, True, None),
        }
        rows = demo.compare(7)["roles"]
        self.assertEqual(rows.keys(), expected.keys())
        self.assertEqual(rows["Receiver writes"]["allow-write"]["inputs"]["actor"], "saga")
        self.assertEqual(rows["Delegate writes"]["allow-write"]["inputs"]["actor"], "dispatcher")
        for label, values in expected.items():
            with self.subTest(case=label):
                row = rows[label]
                self.assertEqual(row["allow-write"]["inputs"]["actor"],
                                 row["retain-single-writer"]["inputs"]["writer"])
                for name, value in zip(("route-retry", "retain-single-writer", "allow-write"),
                                       values, strict=True):
                    self.assertIs(row[name]["result"]["value"], value)
                    self.assertEqual(row[name]["result"]["status"],
                                     "conflicting" if value is None else "unqualified")

    def test_boundaries_and_decisive_false_preserve_the_dispute(self):
        reference = demo.compare()
        for step, allowed in [(-1, False), (0, True), (7, True), (8, False)]:
            with self.subTest(step=step):
                report = demo.compare(step)
                row = report["roles"]["Delegate routes"]
                self.assertIs(row["route-retry"]["result"]["value"], allowed)
                for name in ("allow-write", "retain-single-writer"):
                    self.assertEqual(row[name], reference["roles"]["Delegate routes"][name])
                self.assertEqual(report["measurements"], reference["measurements"])
                retry = report["roles"]["Disputed retry"]["route-retry"]["result"]
                self.assertIs(retry["value"], None if allowed else False)
                self.assertEqual(retry["status"], "conflicting")
                self.assertEqual(retry["unknown"], [{"id": "conflict", "field": "coordinator"}])
                table = demo.render(report)
                self.assertIn("Disputed retry / route-retry / conflicting / coordinator", table)
                line = next(line for line in table.splitlines() if line.startswith("Disputed retry"))
                self.assertEqual(line.split()[-3:], ["?*" if allowed else "N*", "Y", "Y"])

    def test_measurement_is_a_separate_question(self):
        report = demo.compare()
        rows = report["measurements"]
        self.assertEqual({name: item["result"]["value"] for name, item in rows.items()}, {
            "Matched pair": True, "Missing pair": False, "Equal minutes": False,
            "Unequal windows": False, "Other component": False, "Disputed minutes": None,
        })
        self.assertFalse(rows["Missing pair"]["inputs"]["observedPair"])
        self.assertEqual(rows["Disputed minutes"]["result"]["status"], "conflicting")
        table = demo.render(report)
        self.assertIn("missing", next(line for line in table.splitlines() if line.startswith("Missing pair")))
        self.assertIn("effect unresolved", table)
        self.assertIn("neither causation nor reliability", table)

    def test_cli_replay_retains_inputs_and_unapproved_traces(self):
        output = subprocess.check_output(
            [sys.executable, "-B", "-m", "tools.retry_roles", "--step", "0", "--json"],
            cwd=demo.FIXTURES.parent,
        )
        self.assertEqual(output, encode(demo.compare(0)))
        report = parse(output)
        for group in [*report["roles"].values(), report["measurements"]]:
            for check in group.values():
                result = check["result"]
                self.assertEqual(result["input_sha256"], digest(encode(check["inputs"])))
                self.assertEqual(result["identity"]["sha256"], demo.DOCUMENTS[result["operation"]])
                self.assertIsNone(result["identity"]["approval"])
                self.assertTrue(result["trace"][0]["evidence"])

    def test_repeated_or_abbreviated_steps_cannot_flip_the_result(self):
        cmd = [sys.executable, "-B", "-m", "tools.retry_roles", "--json"]
        for args in (["--step=7", "--step", "8"], ["--step", "8", "--step=7"],
                     ["--step=7", "--step=7"], ["--st", "8"]):
            with self.subTest(args=args):
                result = subprocess.run(cmd + args, cwd=demo.FIXTURES.parent,
                                        capture_output=True, timeout=15)
                self.assertEqual((result.returncode, result.stdout), (2, b""))

    def test_invalid_steps_reader_and_changed_evidence_stop_replay(self):
        for step in (True, 2**53):
            with self.assertRaises(DataError):
                demo.compare(step)
        with patch.object(demo, "VERSION", "other"), self.assertRaises(DataError):
            demo.compare()
        with TemporaryDirectory() as temp:
            fixtures = copytree(demo.FIXTURES, Path(temp) / "fixtures")
            path = fixtures / "route-retry" / "knowledge.json"
            doc = parse(path.read_bytes())
            doc["evidence"]["premise"]["status"] = "withdrawn"
            path.write_bytes(encode(doc))
            with patch.object(demo, "FIXTURES", fixtures), self.assertRaises(DataError):
                demo.compare()
