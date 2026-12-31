"""Counterexamples for the synthetic dependency checker."""

from copy import deepcopy
from itertools import product
from pathlib import Path
import subprocess
import sys
import unittest

from commons_engine import DataError, encode, parse
from tools.dependency_paths import LIMIT, check

GUIDE = Path(__file__).resolve().parents[1] / "tools" / "dependency_paths.md"
EXAMPLE = GUIDE.read_bytes().split(b"~~~json", 1)[1].split(b"~~~", 1)[0]


class DependencyTests(unittest.TestCase):
    def setUp(self):
        self.graph = parse(EXAMPLE)
        self.rule = self.graph["rule"]
        self.edges = self.graph["edges"]

    def test_first_crossing_precedes_write(self):
        before = deepcopy(self.graph)
        result = check(self.graph)
        self.assertFalse(result["qualified"])
        self.assertEqual(result["status"], "violation")
        self.assertEqual(result["path"], self.edges)
        self.assertEqual(result["first_boundary"], dict(
            position=1, edge=["router", "message", "adapter"],
            from_layer="service", to_layer="storage"))
        self.assertEqual(result["transfer_cycle"], [])
        self.assertEqual(result["gaps"], [])
        self.assertEqual(self.graph, before)
        self.edges[1].reverse()
        self.assertEqual(result["path"], before["edges"])

    def test_explicit_depth_and_direct_shortcut(self):
        self.rule["depth"] = "direct"
        self.assertEqual(check(self.graph)["status"], "no-violation")
        self.edges.append(["screen", "write", "ledger"])
        for depth in ("direct", "transitive"):
            self.rule["depth"] = depth
            result = check(self.graph)
            self.assertEqual(result["path"], [self.edges[-1]])
            self.assertEqual(result["first_boundary"]["position"], 0)

    def test_reversal_nonterminal_kinds_and_scope(self):
        for i in range(3):
            change = deepcopy(self.graph)
            change["edges"][i].reverse()
            self.assertEqual(check(change)["status"], "no-violation")
            change["edges"][i] = [self.edges[i][0], "read", self.edges[i][2]]
            self.assertEqual(check(change)["status"], "no-violation")
        self.graph["roles"]["ledger"]["mutable"] = False
        self.assertEqual(check(self.graph)["status"], "no-violation")
        self.graph["roles"]["ledger"] = dict(layer="service", mutable=True)
        self.assertEqual(check(self.graph)["status"], "no-violation")

        # Each alternative is missing a different hop. Never join by bare role ID.
        for variant, edges in (("a", self.edges[:2]), ("b", self.edges[2:])):
            graph = parse(EXAMPLE)
            graph["scope"]["variant"] = variant
            graph["edges"] = edges
            result = check(graph)
            self.assertEqual(result["input"]["scope"], graph["scope"])
            self.assertEqual(result["status"], "no-violation")

    def test_open_graph_and_unknown_mutability(self):
        self.graph["roles"]["ledger"]["mutable"] = None
        result = check(self.graph)
        self.assertEqual(result["status"], "unknown")
        self.assertEqual(result["gaps"], [dict(field="mutable", role="ledger", reason="unknown")])
        self.graph["complete"] = False
        self.edges.append(["screen", "write", "adapter"])
        self.graph["roles"]["adapter"]["mutable"] = True
        result = check(self.graph)
        self.assertEqual(result["status"], "violation")
        self.assertEqual(len(result["gaps"]), 2)
        self.edges.clear()
        result = check(self.graph)
        self.assertEqual(result["status"], "unknown")
        self.assertEqual(result["gaps"], [dict(field="graph", reason="incomplete")])
        self.assertEqual(result["path"], [])
        self.assertIsNone(result["first_boundary"])
        self.graph["complete"] = True
        self.assertEqual(check(self.graph)["status"], "no-violation")

    def test_reachable_cycles_only(self):
        self.edges.extend([["router", "call", "screen"], ["ledger", "call", "ledger"]])
        result = check(self.graph)
        self.assertEqual(result["path"], self.edges[:3])
        self.assertEqual(result["transfer_cycle"], [self.edges[0], self.edges[3]])
        del self.edges[3]
        self.edges.append(["screen", "call", "adapter"])
        self.assertEqual(check(self.graph)["transfer_cycle"], [])
        self.edges.append(["router", "call", "router"])
        self.edges.pop(2)
        result = check(self.graph)
        self.assertEqual(result["transfer_cycle"], [self.edges[-1]])
        self.assertEqual(result["status"], "no-violation")

    def test_tie_breaking_and_overlapping_kinds(self):
        self.graph["roles"]["client"] = dict(layer="outer", mutable=False)
        self.edges.extend([["client", "message", "router"], ["client", "call", "router"]])
        result = check(self.graph)
        self.assertEqual(result["path"], [self.edges[-1], *self.edges[1:3]])
        self.edges.reverse()
        self.rule["via"].reverse()
        self.assertEqual(encode(check(self.graph)), encode(result))
        self.rule["terminal"] = ["message", "write"]
        self.graph["roles"]["adapter"]["mutable"] = True
        self.assertEqual(check(self.graph)["path"], result["path"][:2])

    def test_all_three_role_transfer_graphs_and_write_subsets(self):
        # A shortest prefix needs at most two hops among three roles. Enumerate
        # the actual routes separately from the implementation's graph search.
        roles = self.graph["roles"]
        del roles["adapter"]
        calls = [["screen", "call", r] for r in roles]
        transfers = [[a, "call", b] for a, b in product(roles, repeat=2)]
        possible = transfers + [[r, "write", "ledger"] for r in roles]
        prefixes = [[]] + [[e] for e in calls] + [
            [e, f] for e in calls for f in transfers if e[2] == f[0]]
        routes = [p + [[p[-1][2] if p else "screen", "write", "ledger"]] for p in prefixes]
        for mask in range(1 << len(possible)):
            edges = [e for i, e in enumerate(possible) if mask & (1 << i)]
            matches = [p for p in routes if all(e in edges for e in p)]
            expected = min(matches, key=lambda p: (len(p), p), default=[])
            result = check(dict(self.graph, edges=edges))
            self.assertEqual(result["path"], expected, edges)
            self.assertEqual(result["status"], "violation" if expected else "no-violation")

    def test_reject_invalid_or_ambiguous_inputs(self):
        for change in (
            dict(scope={}), dict(qualified=True), dict(complete=1),
            dict(rule=dict(self.rule, depth=None)), dict(rule=dict(self.rule, via=[])),
            dict(rule=dict(self.rule, origin="storage")), dict(rule=dict(self.rule, protected="other")),
            dict(rule=dict(self.rule, terminal=[])), dict(rule=dict(self.rule, via=["call", "call"])),
            dict(edges=self.edges * 2), dict(edges=self.edges * 172),
            dict(edges=[["other", "write", "ledger"]]), dict(edges=[["screen", "no-direct", "ledger"]]),
            dict(edges=[["screen", "call", "router", "other-scope"]]),
            dict(roles=dict(self.graph["roles"], ledger=dict(layer="storage", mutable=1))),
            dict(roles=dict(self.graph["roles"], bad_id=dict(layer="service", mutable=False))),
            dict(roles={"r" + str(i): dict(layer="outer", mutable=False) for i in range(65)}),
        ):
            with self.subTest(keys=list(change)), self.assertRaises(DataError):
                check(self.graph | change)

    def test_guide_cli_and_input_errors(self):
        command = [sys.executable, "-B", "-m", "tools.dependency_paths"]
        good = subprocess.run(command, input=EXAMPLE, capture_output=True, timeout=30)
        self.assertEqual(good.returncode, 0, good.stderr)
        self.assertEqual(good.stdout, encode(check(self.graph)))
        for raw in (EXAMPLE.replace(b"{", b'{"roles":{},', 1), b"{}", b'{"private":',
                    EXAMPLE.ljust(LIMIT + 1), b"\xff"):
            result = subprocess.run(command, input=raw, capture_output=True, timeout=30)
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertEqual(result.stdout, b"")
            self.assertNotIn(b"private", result.stderr)
