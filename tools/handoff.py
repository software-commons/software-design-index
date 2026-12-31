"""Check one synthetic retry log against the roles in the pinned walkthrough."""

import argparse
from copy import deepcopy
import re
import sys

from commons_engine import DataError, encode, parse
from .retry_roles import RETRY, SINGLE, WRITE, compare

LIMIT = 16384


def _fields(row, *names):
    if type(row) is not dict or set(row) != set(names):
        raise DataError("expected exactly " + ", ".join(names))


def _identity(row):
    if type(row["job"]) is not str or not re.fullmatch(r"[a-z][a-z0-9-]{0,31}", row["job"]):
        raise DataError("invalid synthetic job identifier")
    if type(row["attempt"]) is not int or not 1 <= row["attempt"] <= 1000000:
        raise DataError("expected a positive attempt number up to 1000000")


def _validate(log):
    _fields(log, "case", "step", "job", "attempt", "events")
    _identity(log)
    if type(log["case"]) is not str or type(log["step"]) is not int or abs(log["step"]) > 99999:
        raise DataError("expected a role case and an integer step between -99999 and 99999")
    if type(log["events"]) is not list or len(log["events"]) > 8:
        raise DataError("expected up to eight ordered events")
    for event in log["events"]:
        if type(event) is not dict or event.get("kind") not in ("receive", "send", "write"):
            raise DataError("expected a receive, send or write event")
        actors = ("actor", "to") if event["kind"] == "send" else ("actor",)
        _fields(event, "job", "attempt", "kind", *actors)
        _identity(event)
        for key in actors:
            if type(event[key]) is not str or not re.fullmatch(r"[a-z][a-z0-9-]{0,31}", event[key]):
                raise DataError("invalid synthetic component identifier")


def _expected(log, roles):
    receiver = roles[RETRY]["inputs"]["actor"]
    coordinator = roles[SINGLE]["inputs"]["coordinator"]
    writer = roles[WRITE]["inputs"]["actor"]
    if writer != roles[SINGLE]["inputs"]["writer"]:
        raise DataError("the two writer requests disagree")
    ref = dict(job=log["job"], attempt=log["attempt"])
    yield dict(ref, kind="receive", actor=receiver)
    for sender, target in ((receiver, coordinator), (coordinator, writer)):
        if sender != target:
            yield dict(ref, kind="send", actor=sender, to=target)
    yield dict(ref, kind="write", actor=writer)


def check(log):
    """Compare in recorded order. Never discard events belonging to another attempt."""
    _validate(log)
    log = deepcopy(log)
    roles = compare(log["step"])["roles"].get(log["case"])
    if roles is None:
        raise DataError("unknown role case")
    expected = list(_expected(log, roles))
    events = log["events"]
    position = next((i for i, pair in enumerate(zip(events, expected))
                     if pair[0] != pair[1]), min(len(events), len(expected)))
    if position < len(events):
        sequence = "mismatch"
    elif position < len(expected):
        sequence = "incomplete"
    else:
        sequence = "match"

    denied = [op for op, row in roles.items() if row["result"]["value"] is False]
    gaps = [op for op, row in roles.items() if row["result"]["status"] != "unqualified"
            or row["result"]["value"] is None or row["result"]["unknown"]]
    return {
        "scope": "Single synthetic log. No qualification, execution or reliability inference.",
        "qualified": False,
        "log": log,
        "roles": roles,
        "denied": denied,
        "gaps": gaps,
        "expected": expected,
        "sequence": sequence,
        "first_difference": None if sequence == "match" else position,
        "matches_example": sequence == "match" and not denied and not gaps,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    if sys.argv[1:] in (["--help"], ["-h"]):
        parser.print_help()
        return
    if sys.argv[1:]:
        parser.error("supply one JSON log on standard input")
    try:
        raw = sys.stdin.buffer.read(LIMIT + 1)
        if len(raw) > LIMIT:
            parser.error("the log exceeds 16384 bytes")
        log = parse(raw)
    except (ValueError, OSError):
        parser.error("expected a UTF-8 JSON object with distinct fields")
    try:
        response = check(log)
    except (DataError, OSError) as exc:
        parser.error(str(exc))
    sys.stdout.buffer.write(encode(response))


if __name__ == "__main__":
    main()
