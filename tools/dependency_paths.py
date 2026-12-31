"""Look for a forbidden dependency in one synthetic design (see dependency_paths.md)."""

import argparse
from collections import deque
from copy import deepcopy
import re
import sys

from commons_engine import DataError, VERSION, encode, parse

LIMIT = 65536
KINDS = {"call", "enqueue", "event", "message", "read", "result", "retry", "write"}


def _fields(row, *names):
    if type(row) is not dict or set(row) != set(names):
        raise DataError("expected exactly " + ", ".join(names))


def _identifier(name):
    if type(name) is not str or not re.fullmatch(r"[a-z][a-z0-9-]{0,31}", name):
        raise DataError("invalid synthetic identifier")


def _validate(graph):
    _fields(graph, "scope", "roles", "edges", "complete", "rule")
    _fields(graph["scope"], "pattern", "variant", "context")
    for name in graph["scope"].values():
        _identifier(name)
    if type(graph["complete"]) is not bool:
        raise DataError("specify whether the graph is complete")
    roles = graph["roles"]
    if type(roles) is not dict or not 2 <= len(roles) <= 64:
        raise DataError("expected 2 through 64 roles")
    for name, role in roles.items():
        _identifier(name)
        _fields(role, "layer", "mutable")
        _identifier(role["layer"])
        if role["mutable"] is not None and type(role["mutable"]) is not bool:
            raise DataError("expected boolean or null for mutable")

    rule = graph["rule"]
    _fields(rule, "origin", "protected", "depth", "via", "terminal")
    layers = {role["layer"] for role in roles.values()}
    for key in ("origin", "protected"):
        _identifier(rule[key])
        if rule[key] not in layers:
            raise DataError("both rule layers must have a declared role")
    if rule["origin"] == rule["protected"] or rule["depth"] not in ("direct", "transitive"):
        raise DataError("expected distinct layers and direct or transitive depth")
    for key in ("via", "terminal"):
        kinds = rule[key]
        if (type(kinds) is not list or len(kinds) > len(KINDS)
                or any(type(k) is not str or k not in KINDS for k in kinds)
                or len(set(kinds)) != len(kinds)):
            raise DataError("expected distinct known edge kinds")
    if not rule["terminal"] or (rule["depth"] == "transitive" and not rule["via"]):
        raise DataError("specify terminal kinds and a transfer kind for transitive rules")

    edges = graph["edges"]
    if type(edges) is not list or len(edges) > 512:
        raise DataError("expected at most 512 edges")
    seen = set()
    for edge in edges:
        if type(edge) is not list or len(edge) != 3 or any(type(x) is not str for x in edge):
            raise DataError("expected a source, kind and destination")
        source, kind, target = edge
        if source not in roles or target not in roles or kind not in KINDS or tuple(edge) in seen:
            raise DataError("expected distinct typed edges between declared roles")
        seen.add(tuple(edge))


def _cycle(origins, transfers):
    """Return one reachable transfer cycle. Only a return to the active path counts."""
    active, finished, path = {}, set(), []

    def visit(role):
        if role in active:
            return path[active[role]:]
        if role in finished:
            return None
        active[role] = len(path)
        for edge in transfers[role]:
            path.append(edge)
            found = visit(edge[2])
            if found:
                return found
            path.pop()
        del active[role]
        finished.add(role)
        return None

    for origin in origins:
        found = visit(origin)
        if found:
            return found
    return []


def check(graph):
    """Test the declared prohibition. Absence requires a complete graph."""
    if VERSION != "1.1.1":
        raise DataError("use the Commons Engine 1.1.1 checkout in ADOPTION.md")
    _validate(graph)
    graph = deepcopy(graph)
    roles, rule = graph["roles"], graph["rule"]
    origins = sorted(r for r in roles if roles[r]["layer"] == rule["origin"])
    graph["edges"] = sorted(graph["edges"])
    rule["via"] = sorted(rule["via"])
    rule["terminal"] = sorted(rule["terminal"])
    transfers = {r: [] for r in roles}
    terminals = {r: [] for r in roles}
    for edge in graph["edges"]:
        source, kind, target = edge
        if kind in rule["via"]:
            transfers[source].append(edge)
        if kind in rule["terminal"] and roles[target]["layer"] == rule["protected"]:
            terminals[source].append(edge)

    # Every origin has distance zero. A terminal may also be a transfer.
    # Check it before pruning already-seen destinations. Keep scanning for gaps.
    prefixes = {r: [] for r in origins}
    queue = deque(origins)
    unknown = set()
    path = []
    while queue:
        role = queue.popleft()
        for edge in terminals[role]:
            mutable = roles[edge[2]]["mutable"]
            if mutable is None:
                unknown.add(edge[2])
            elif mutable and not path:
                path = prefixes[role] + [edge]
        if rule["depth"] == "transitive":
            for edge in transfers[role]:
                if edge[2] not in prefixes:
                    prefixes[edge[2]] = prefixes[role] + [edge]
                    queue.append(edge[2])

    boundary = None
    for position, edge in enumerate(path):
        if roles[edge[2]]["layer"] == rule["protected"]:
            boundary = dict(position=position, edge=edge, from_layer=roles[edge[0]]["layer"],
                            to_layer=rule["protected"])
            break
    gaps = [] if graph["complete"] else [dict(field="graph", reason="incomplete")]
    gaps.extend(dict(field="mutable", role=name, reason="unknown") for name in sorted(unknown))
    return {
        "method": "synthetic-dependency-paths/1",
        "qualified": False,
        "input": graph,
        "status": "violation" if path else "unknown" if gaps else "no-violation",
        "path": path,
        "first_boundary": boundary,
        "transfer_cycle": _cycle(origins, transfers),
        "gaps": gaps,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    if sys.argv[1:] in (["--help"], ["-h"]):
        parser.print_help()
        return
    if sys.argv[1:]:
        parser.error("supply one JSON graph on standard input")
    try:
        raw = sys.stdin.buffer.read(LIMIT + 1)
        if len(raw) > LIMIT:
            parser.error("the graph exceeds 65536 bytes")
        graph = parse(raw)
    except (ValueError, OSError):
        parser.error("expected UTF-8 JSON with distinct fields")
    try:
        response = check(graph)
    except DataError as exc:
        parser.error(str(exc))
    sys.stdout.buffer.write(encode(response))


if __name__ == "__main__":
    main()
