#!/usr/bin/env python3
"""rule_battery_summary.py — countable figures from the rule battery.

WHY THIS EXISTS
---------------
`rule_battery.py` writes a per-variable record to
`out/battery/rule_battery.json`. Section 8 needs a few countable figures
from it, and under this project's rule that a figure quoted in the
manuscript must have a producer, a summary computed by hand at a shell
does not qualify. Two figures produced that way earlier turned out to be
wrong (amendment 10).

It reports only counts whose definition is unambiguous from the record: a
test flags a variable when the record's list for that test is non-empty.
It deliberately does NOT summarise T2 or T4.

  T2 depends on branch semantics recorded as several fields, and the
  flagging rule lives in rule_battery.py's main() rather than in the
  record, so recomputing it here would be a second implementation of the
  same rule and could drift from the first.

  T4 needs a modal-share threshold that is not in the record.

ONE FIGURE THAT MUST NOT BE READ AS A VERDICT
---------------------------------------------
T7 flags every one of the variables. `rule_battery.py` says in its own
header that T7 is "a FLAG, not a verdict", and a test that fires on 100%
of cases carries no discriminating information: it is a reading aid that
tells a reviewer where to look, not a finding about any variable. This
script prints the share alongside the count so the figure cannot be quoted
without it, and the manuscript is required to say so too.

  python3 rule_battery_summary.py            write the summary
  python3 rule_battery_summary.py --check    exit 1 if it has changed
"""

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "out" / "battery" / "rule_battery.json"
OUT = HERE.parent / "out" / "battery" / "rule_battery_summary.json"

# test -> the record field whose non-emptiness is the flag
UNAMBIGUOUS = {
    "T1_shares_a_field_with_the_outcome": "t1_shared_with_outcome",
    "T3_determined_by_one_source_field": "t3_determined_by",
    "T7_name_promises_what_the_rule_never_reads": "t7_unsupported_name_tokens",
}
NOT_SUMMARISED = {
    "T2": "the flagging rule is in rule_battery.py's main(), not in the "
          "record; recomputing it here would be a second implementation",
    "T4": "needs a modal-share threshold that the record does not carry",
    "T5": "substring rules are recorded as rule lists, not per-variable "
          "flags, and are reported as rule counts instead",
    "T6": "not represented as a per-variable field in the record",
}


def compute(rec: dict) -> dict:
    variables = {k: v for k, v in rec.items() if not k.startswith("_")}
    n = len(variables)
    flags = {}
    for test, field in UNAMBIGUOUS.items():
        hit = sorted(k for k, v in variables.items() if v.get(field))
        flags[test] = {
            "flagged": len(hit),
            "of": n,
            "share": round(len(hit) / n, 4) if n else None,
            "variables": hit,
            "discriminating": len(hit) < n,
        }
    dup = rec.get("_duplication", [])
    subs = rec.get("_substring_rules", {})
    return {
        "note": "counts only, and only where the record defines the flag "
                "unambiguously. T7 fires on every variable and is a "
                "reading aid, not a verdict.",
        "n_variables": n,
        "flags": flags,
        "equivalent_variable_pairs": len(dup),
        "equivalences": [d[2] if len(d) > 2 else d for d in dup],
        "substring_rule_counts": {k: len(v) for k, v in subs.items()},
        "not_summarised": NOT_SUMMARISED,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=str(SRC))
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    src = Path(a.src)
    if not src.exists():
        print(f"FATAL: no battery record at {src}", file=sys.stderr)
        return 2
    d = compute(json.loads(src.read_text()))
    out = Path(a.out)

    if a.check:
        if not out.exists():
            print("FAIL: summary never written", file=sys.stderr)
            return 1
        same = json.loads(out.read_text()) == d
        print(f"{'OK' if same else 'FAIL'}: summary "
              f"{'agrees with' if same else 'DISAGREES with'} a fresh "
              f"computation from the battery record")
        return 0 if same else 1

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(d, indent=2), encoding="utf-8")
    print(f"  variables examined            {d['n_variables']}")
    for t, f in d["flags"].items():
        tag = "" if f["discriminating"] else "   <- fires on every variable"
        print(f"  {t:46s} {f['flagged']:>3} of {f['of']}"
              f"  ({f['share']:.0%}){tag}")
    print(f"  equivalent variable pairs     "
          f"{d['equivalent_variable_pairs']}")
    print(f"  substring rule counts         {d['substring_rule_counts']}")
    print(f"  not summarised here           {sorted(d['not_summarised'])}")
    print(f"  wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
