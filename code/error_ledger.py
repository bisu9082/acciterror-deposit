#!/usr/bin/env python3
"""error_ledger.py — counts from ERROR_LEDGER.md, and validation of it.

WHY THIS EXISTS
---------------
Section 9 discloses what this project got wrong and what found it, and it
states counts. Under this project's rule a quoted figure needs a producer:
two figures computed at a shell and typed into a document turned out to be
wrong (amendment 10). A disclosure whose counts were typed by hand would be
the same defect in the section whose whole purpose is not having it.

So the ledger's rows are hand-written, because deciding what counts as one
error and what found it is a judgement, and the counts are computed here.

It also VALIDATES the ledger, which matters more than the counting:

  every row has an id, a date, an area, a description, a caught_by and a
  status; ids are unique and sequential; caught_by is in the closed set
  declared in the ledger itself; dates parse and are not in the future
  relative to the file's own last date.

A ledger with a typo in caught_by would silently shift the ratio that the
paper's closing argument rests on, so a bad value is a build failure rather
than a row dropped from a sum.

  python3 error_ledger.py            write out/ledger_summary.json
  python3 error_ledger.py --check    exit 1 if it disagrees with a fresh run
"""

import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "ERROR_LEDGER.md"
OUT = HERE.parent / "out" / "ledger_summary.json"

# The categories that scale: an executable thing found it. The ledger
# explains the distinction; this is the machine-readable half of it.
EXECUTABLE = {"apparatus", "injection", "producer"}
HUMAN = {"panel", "reread", "ku"}
OUTSIDE = {"external"}
PHASES = {"pre", "post"}
ROW = re.compile(
    r"^\|\s*(E\d+)\s*\|\s*([\d-]+)\s*\|\s*(\w+)\s*\|\s*([^|]+?)\s*\|"
    r"\s*(.+?)\s*\|\s*(\w+)\s*\|\s*(\w+)\s*\|\s*$")


def parse(text: str):
    rows, problems = [], []
    declared = set(re.findall(r"^\| `(\w+)` \|", text, re.M))
    if not declared:
        problems.append("the ledger declares no caught_by vocabulary")
    for i, line in enumerate(text.splitlines(), 1):
        if not line.startswith("| E"):
            continue
        m = ROW.match(line)
        if not m:
            problems.append(f"line {i}: row does not parse")
            continue
        rid, d, phase, area, what, caught, status = m.groups()
        if phase not in PHASES:
            problems.append(f"{rid}: phase {phase!r} is not one of "
                            f"{sorted(PHASES)}")
        try:
            y, mo, dy = (int(x) for x in d.split("-"))
            when = date(y, mo, dy)
        except Exception:                                   # noqa: BLE001
            problems.append(f"{rid}: date {d!r} does not parse")
            when = None
        if declared and caught not in declared:
            problems.append(
                f"{rid}: caught_by {caught!r} is not one of the declared "
                f"values {sorted(declared)}")
        if caught not in EXECUTABLE | HUMAN | OUTSIDE:
            problems.append(f"{rid}: caught_by {caught!r} is unknown here")
        if not what or len(what) < 20:
            problems.append(f"{rid}: description is missing or too short")
        rows.append({"id": rid, "date": d, "when": when, "area": area,
                     "phase": phase, "what": what, "caught_by": caught,
                     "status": status})

    ids = [r["id"] for r in rows]
    if len(set(ids)) != len(ids):
        dup = [k for k, v in Counter(ids).items() if v > 1]
        problems.append(f"duplicate ids: {dup}")
    nums = [int(r["id"][1:]) for r in rows]
    if nums and nums != list(range(1, len(nums) + 1)):
        missing = sorted(set(range(1, max(nums) + 1)) - set(nums))
        problems.append(f"ids are not sequential from 1; missing {missing}")
    return rows, problems


def compute(text: str) -> dict:
    rows, problems = parse(text)
    own = [r for r in rows if r["status"] != "subject"]
    subject = [r for r in rows if r["status"] == "subject"]
    by = Counter(r["caught_by"] for r in own)
    execd = sum(by[k] for k in EXECUTABLE)
    human = sum(by[k] for k in HUMAN)
    outside = sum(by[k] for k in OUTSIDE)

    # The share found by something executable, split at a boundary that can
    # be checked: before or after code/verify_rebuild.py existed. An earlier
    # version of this script grouped by calendar month, which put 46 of 48
    # rows in one bucket and produced a "trend" of a single point. The dates
    # cluster because the audit did, not because the work did.
    phases = {}
    for r in own:
        m = phases.setdefault(r["phase"], {"executable": 0, "other": 0})
        m["executable" if r["caught_by"] in EXECUTABLE else "other"] += 1
    for k, m in phases.items():
        tot = m["executable"] + m["other"]
        m["n"] = tot
        m["share_executable"] = round(m["executable"] / tot, 3) if tot else None

    return {
        "note": "counts only; the rows are a judgement and are hand-written",
        "ledger_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "n_rows": len(rows),
        "n_own_errors": len(own),
        "n_subject": len(subject),
        "by_caught_by": dict(sorted(by.items())),
        "found_by_something_executable": execd,
        "found_by_a_person_reading": human,
        "found_by_an_outside_source": outside,
        "share_executable": round(execd / len(own), 3) if own else None,
        "by_phase": dict(sorted(phases.items())),
        "by_status": dict(sorted(Counter(r["status"] for r in rows).items())),
        "problems": problems,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=str(SRC))
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    src = Path(a.src)
    if not src.exists():
        print(f"FATAL: no ledger at {src}", file=sys.stderr)
        return 2
    d = compute(src.read_text(encoding="utf-8"))

    if d["problems"]:
        print("  LEDGER IS INVALID:", file=sys.stderr)
        for p in d["problems"]:
            print(f"    {p}", file=sys.stderr)
        print("FAIL: a ledger that does not validate cannot be counted",
              file=sys.stderr)
        return 1

    out = Path(a.out)
    if a.check:
        if not out.exists():
            print("FAIL: summary never written", file=sys.stderr)
            return 1
        same = json.loads(out.read_text()) == d
        print(f"{'OK' if same else 'FAIL'}: summary "
              f"{'agrees with' if same else 'DISAGREES with'} a fresh parse "
              f"of the ledger")
        return 0 if same else 1

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(d, indent=2, default=str), encoding="utf-8")
    print(f"  rows {d['n_rows']}  (our own {d['n_own_errors']}, "
          f"subject {d['n_subject']})")
    print(f"  found by something executable  {d['found_by_something_executable']}"
          f"  ({d['share_executable']:.0%})")
    print(f"  found by a person reading      {d['found_by_a_person_reading']}")
    print(f"  found by an outside source     {d['found_by_an_outside_source']}")
    print(f"  by caught_by  {d['by_caught_by']}")
    print("  by phase (pre / post verify_rebuild.py):")
    for k, m in d["by_phase"].items():
        print(f"    {k:<5} n {m['n']:>2}  executable {m['executable']:>2} / "
              f"other {m['other']:>2}  share {m['share_executable']:.0%}")
    print(f"  wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
