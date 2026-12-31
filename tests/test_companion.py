"""Offline controls for source and passage identity in the companion study."""

import io
import unittest
from unittest.mock import patch

from research import locate


class CompanionTests(unittest.TestCase):
    def test_table_and_source_populations(self):
        plan = locate.load()
        self.assertEqual(len(plan["editions"]), 5)
        self.assertEqual([r["line"] for r in plan["rows"]], list(range(9, 21)))
        samples = [s for r in plan["rows"] for s in r["samples"]]
        self.assertEqual(len(samples), 13)
        self.assertEqual(len(plan["rows"][7]["samples"]), 2)
        self.assertEqual(sorted(i for s in samples for i in s["documents"]), list(range(1, 35)))
        for sample in samples:
            for index in sample["documents"]:
                doc = plan["documents"][index]
                self.assertEqual(doc["repository"], sample["repository"])
                if sample["directory"]:
                    self.assertTrue(doc["path"].startswith(sample["directory"] + "/"))
        for doc in plan["documents"]:
            bounds = doc["sections"]
            self.assertEqual(bounds[0], 1)
            self.assertEqual(bounds, sorted(set(bounds)))

    def test_paths_include_the_full_revision(self):
        result = locate.compare([], None)
        docs = result["documents"]
        self.assertFalse(result["qualified"])
        self.assertEqual(len(docs), 35)
        self.assertEqual(sum(d["sections"] for d in docs), 277)
        self.assertEqual(len({d["source"] for d in docs}), 35)
        for i, doc in enumerate(docs):
            self.assertEqual(doc["slot"], i)
            self.assertRegex(doc["source"], r"/blob/[0-9a-f]{40}/")
        self.assertTrue(docs[33]["source"].endswith("/HealthChecksSample/Program.cs"))
        self.assertTrue(docs[34]["source"].endswith("/Snippets/Program.cs"))
        self.assertNotEqual(docs[33]["sha256"], docs[34]["sha256"])

    def test_bytes_include_the_actual_terminator(self):
        raw = "é\r\n乙\nx".encode()
        self.assertEqual(locate.span(raw, 2, 3),
                         {"lines": [2, 3], "bytes": [4, 9], "sha256": locate.digest(raw[4:])})
        self.assertEqual(locate.span(raw, 2, 2)["bytes"], [4, 8])
        for pair in [(0, 1), (2, 1), (1, 4)]:
            with self.assertRaises(ValueError):
                locate.span(raw, *pair)

    def test_argument_errors_before_input(self):
        for args in [["-1"], ["35"], ["00"], ["+1"], ["3", "1"], ["0", "0", "1"],
                     ["1", "2", "1"], ["1", "1", "2", "3"], ["9" * 5000], ["--help"]]:
            with self.assertRaises(ValueError):
                locate.compare(args, None)

    def test_changed_manifest_is_not_a_new_edition(self):
        with patch.object(locate.Path, "read_bytes", return_value=b"{}"):
            with self.assertRaises(ValueError):
                locate.compare([], None)

    def test_pinned_input_and_row_are_separate_checks(self):
        raw = b"a\nline two\nline three"
        plan = locate.load()
        plan["documents"][0].update(bytes=len(raw), sections=[1, 3], sha256=locate.digest(raw))
        plan["rows"] = [dict(line=1, sha256=locate.digest(b"a\n"))]
        with patch.object(locate, "load", return_value=plan):
            chunks = locate.compare(["0"], io.BytesIO(raw))["sections"]
            self.assertEqual([row["bytes"] for row in chunks], [[0, 11], [11, len(raw)]])
            result = locate.compare(["0", "2", "3"], io.BytesIO(raw))
            self.assertEqual(result["passage"]["bytes"], [2, len(raw)])
            self.assertNotIn("line two", str(result))
            for bad in [b"", raw[:-1], raw + b"x", b"b" + raw[1:]]:
                with self.assertRaises(ValueError):
                    locate.compare(["0"], io.BytesIO(bad))
            with self.assertRaises(ValueError):
                locate.compare(["0", "1", "4"], io.BytesIO(raw))
            plan["rows"][0]["sha256"] = locate.digest(b"b\n")
            with self.assertRaises(ValueError):
                locate.compare(["0", "2", "2"], io.BytesIO(raw))
