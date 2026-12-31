"""Replay four synthetic design rules side by side without approving a design."""

import argparse
from pathlib import Path
import sys

from commons_engine import DataError, Engine, VERSION, encode

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"
RETRY = "route-retry"
SINGLE = "retain-single-writer"
WRITE = "allow-write"
MORE = "compare-availability"

# The examples below depend on these exact fixture meanings, including evidence.
# Check canonical documents through the reader. These hashes confer no approval.
DOCUMENTS = {
    RETRY: "85663cbc349173384c7ef9f438f5ba416fdc128cddc1960b3060e06be903e4b8",
    SINGLE: "fc8854c460528cbb9fb3855a7f7aeedf625957b1cd5452a057294b5bfc7994cd",
    WRITE: "7a67032a9631a9692c43e5d76896a5c76bf7a7acafcc6e5df04a106841621afd",
    MORE: "0b6d19874e3b3e0635944457fd87b932e4d6b4301b2b9199091eb11c9e425938",
}


def compare(step=7):
    """Keep the retry receiver independent of the component coordinating writes."""
    if VERSION != "1.1.1":
        raise DataError("use the Commons Engine 1.1.1 checkout in ADOPTION.md")
    readers = {name: Engine.open(FIXTURES / name, sha256=sha)
               for name, sha in DOCUMENTS.items()}

    def check(name, dispute=None, **inputs):
        inputs["id"] = "conflict" if dispute == name else "premise"
        return {"inputs": inputs, "result": readers[name].run(name, **inputs)}

    def roles(*, receiver="saga", partial=True, coordinator="dispatcher", back=True,
              writer="ledger", count=1, role="compensator", layer=2, dispute=None):
        return {
            RETRY: check(RETRY, dispute, actor=receiver, partial=partial, step=step),
            SINGLE: check(SINGLE, dispute, coordinator=coordinator, writer=writer,
                          routesToOwner=back, writerCount=count),
            WRITE: check(WRITE, dispute, actor=writer, role=role, layer=layer),
        }

    def windows(*, observed=True, component="reconciler", after=57, length=60, dispute=None):
        return check(MORE, dispute, component=component, workload="dispatch",
                     observedPair=observed, beforeWindow=60, afterWindow=length,
                     beforeUp=51, afterUp=after)

    return {
        "scope": "Synthetic fixtures only. No qualification or real system decision.",
        "step": step,
        "roles": {
            "Owner coordinates": roles(coordinator="ledger", back=False),
            "Delegate routes": roles(),
            "No return route": roles(back=False),
            "Delegate writes": roles(writer="dispatcher", back=False),
            "Two writers": roles(count=2),
            "Owner gets retry": roles(receiver="ledger"),
            "Receiver writes": roles(coordinator="ledger", back=False, writer="saga"),
            "Saga leads writes": roles(coordinator="saga"),
            "Other role": roles(role="observer"),
            "Higher layer": roles(layer=3),
            "No partial work": roles(partial=False),
            "Disputed retry": roles(dispute=RETRY),
            "Disputed owner": roles(dispute=SINGLE),
            "Disputed write": roles(dispute=WRITE),
        },
        "measurements": {
            "Matched pair": windows(),
            "Missing pair": windows(observed=False),
            "Equal minutes": windows(after=51),
            "Unequal windows": windows(length=59),
            "Other component": windows(component="saga"),
            "Disputed minutes": windows(dispute=MORE),
        },
        "limits": [
            "The three structural checks are independent. No handoff between fixtures is proven.",
            "Structure supplies no observations. A missing pair leaves the effect unresolved.",
            "Even a matched increase establishes neither causation nor reliability.",
        ],
    }


def render(report):
    gaps = []

    def cell(label, check):
        result = check["result"]
        value = {True: "Y", False: "N", None: "?"}[result["value"]]
        if result["status"] != "unqualified":
            fields = ", ".join(item["field"] for item in result["unknown"])
            gaps.append(f"{label} / {result['operation']} / {result['status']} / {fields}")
            value += "*"
        return value

    lines = [
        report["scope"],
        "Unqualified examples. Y means true, N false, ? unknown. * marks an evidence gap even with N.",
        "",
        f"Retry step {report['step']}   |   Retry = route-retry   One = retain-single-writer   Write = allow-write",
        "Case               Receiver  Partial Coordinator Back  Writer      Count Role        Layer  Retry One Write",
    ]
    for label, row in report["roles"].items():
        retry, single, write = (row[name]["inputs"] for name in (RETRY, SINGLE, WRITE))
        lines.append(
            f"{label:18} {retry['actor']:9} {str(retry['partial']):7} {single['coordinator']:11} "
            f"{str(single['routesToOwner']):5} {single['writer']:11} {single['writerCount']:5} "
            f"{write['role']:11} {write['layer']:5}  {cell(label, row[RETRY]):5} "
            f"{cell(label, row[SINGLE]):3} {cell(label, row[WRITE]):5}".rstrip()
        )
    lines.extend(["", "Separate compare-availability check for the dispatch workload",
                  "Case               Component   Pair   Windows    Up        More?"])
    for label, check in report["measurements"].items():
        data = check["inputs"]
        windows = f"{data['beforeWindow']} -> {data['afterWindow']}"
        up = f"{data['beforeUp']} -> {data['afterUp']}" if data["observedPair"] else "missing"
        lines.append(f"{label:18} {data['component']:11} {str(data['observedPair']):6} "
                     f"{windows:10} {up:9} {cell(label, check)}")
    return "\n".join([*lines, "", *gaps, "", *report["limits"]])


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--step", type=int, action="append", help="integer retry step (default 7)")
    parser.add_argument("--json", action="store_true", help="include exact inputs and reader traces")
    args = parser.parse_args()
    if args.step and len(args.step) != 1:
        parser.error("specify --step only once")
    try:
        report = compare(args.step[0] if args.step else 7)
    except (DataError, OSError) as error:
        parser.error(str(error))
    if args.json:
        sys.stdout.buffer.write(encode(report))
    else:
        print(render(report))


if __name__ == "__main__":
    main()
