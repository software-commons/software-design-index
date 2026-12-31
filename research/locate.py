"""Resolve an SD-C1 source or byte range without printing upstream content."""

from hashlib import sha256
import json
from pathlib import Path
import re
import sys


PIN = "891e07d3bb55cc3604b08a5adae3a31f8f6d7a40e775a754026cca85fa5f4232"


def digest(raw):
    return sha256(raw).hexdigest()


def load():
    raw = Path(__file__).with_name("companion.json").read_bytes()
    if digest(raw) != PIN:
        raise ValueError("changed input list")
    return json.loads(raw)


def location(plan, slot):
    document = plan["documents"][slot]
    repo = document["repository"]
    commit = plan["editions"][repo]
    return {
        "slot": slot,
        "source": f"https://github.com/{repo}/blob/{commit}/{document['path']}",
        "sha256": document["sha256"],
        "sections": len(document["sections"]),
    }


def span(raw, first, last):
    lines = raw.splitlines(keepends=True)
    if not 1 <= first <= last <= len(lines):
        raise ValueError("line range outside document")
    start = sum(map(len, lines[:first - 1]))
    body = b"".join(lines[first - 1:last])
    return {"lines": [first, last], "bytes": [start, start + len(body)], "sha256": digest(body)}


def compare(args, stream):
    plan = load()
    count = len(plan["documents"])
    base = {"study": plan["study"], "frame_sha256": PIN, "qualified": False}
    if not args:
        return dict(base, documents=[location(plan, i) for i in range(count)])
    if len(args) not in (1, 3) or any(not re.fullmatch(r"0|[1-9][0-9]{0,5}", x) for x in args):
        raise ValueError("use slot or slot and inclusive line pair")
    slot = int(args[0])
    if slot >= count:
        raise ValueError("unknown slot")
    doc = plan["documents"][slot]
    if len(args) == 3:
        first, last = map(int, args[1:])
        if not 1 <= first <= last <= doc["bytes"]:
            raise ValueError("invalid line range")
    raw = stream.read(doc["bytes"] + 1)
    if len(raw) != doc["bytes"] or digest(raw) != doc["sha256"]:
        raise ValueError("input mismatch")
    result = dict(base, document=location(plan, slot))
    if len(args) == 3:
        result["passage"] = span(raw, first, last)
    else:
        bounds = doc["sections"] + [len(raw.splitlines()) + 1]
        result["sections"] = [span(raw, a, b - 1) for a, b in zip(bounds, bounds[1:])]
    if slot == 0:
        for entry in plan["rows"]:
            row = span(raw, entry["line"], entry["line"])
            if row["sha256"] != entry["sha256"]:
                raise ValueError("changed catalogue row")
        result["catalogue_rows"] = len(plan["rows"])
    return result


def main():
    try:
        result = compare(sys.argv[1:], sys.stdin.buffer)
    except (OSError, ValueError):
        print("Check the pinned list, slot, line range and exact file bytes.", file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
