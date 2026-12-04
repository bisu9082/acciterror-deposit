#!/usr/bin/env python3
"""check_no_gtd_values.py — fail the build if the public deposit carries a
GTD field value.

WHY
---
START's permission of 2026-11-30 allows eventid values and a regeneration
script, with no GTD field values reproduced. A permission is a condition,
and this project's position is that a condition nothing checks is a
condition that will be broken on the day nobody looks. The working tree
breached this one before the permission even arrived: 43 release columns
sat in the deposited population matrix.

WHAT IT CHECKS
--------------
1. **No release column names.** No CSV in the public deposit may have a
   column whose name is a GTD field. `eventid` is the one permitted key.
2. **No release values, sampled against the release itself.** Where a
   licensed copy of the release is present, the check draws the actual
   field values for the deposited eventids and searches the public tree
   for them. This is the part that catches a value travelling under a
   different column name, which a name check cannot see.
3. **Declared exemptions, with reasons, and they are narrow.** A file may
   be exempted only by name, only from part 2, and only with a reason
   recorded here rather than in a comment somewhere.

WHAT IT CANNOT DO
-----------------
Without the release present it can only run part 1, and it says so rather
than reporting a pass. A name check alone would have missed a column
called `x1` holding `gname`.

  python3 check_no_gtd_values.py [--release PATH]
"""

import argparse
import csv
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PUBLIC = ROOT / "public"

GTD_FIELDS = {
    "iyear", "imonth", "iday", "country_txt", "region_txt", "city",
    "specificity", "crit1", "crit2", "crit3", "doubtterr", "multiple",
    "success", "suicide", "attacktype1_txt", "targtype1_txt", "gname",
    "gsubname", "gname2", "gname3", "guncertain1", "guncertain2",
    "guncertain3", "individual", "nperps", "claimed", "weaptype1",
    "weapsubtype1", "weapsubtype1_txt", "weaptype2", "weapsubtype2",
    "weapsubtype2_txt", "weaptype3", "weapsubtype3", "weapsubtype3_txt",
    "weaptype4", "weapsubtype4", "weapsubtype4_txt", "weapdetail",
    "nkill", "nkillter", "nwound", "related",
}

# Narrow, named, and reasoned. Exempt from the VALUE scan only.
EXEMPT_FROM_VALUE_SCAN = {
    "out/truncation_proof.json":
        "holds the thirteen hand-entered rows, which the same file proves "
        "are not release records, and aggregate counts. Both are the "
        "subject of section 2 and neither is a release field value.",
    "ERROR_LEDGER.md":
        "describes what the errors were, including the figures that were "
        "wrong. Recording a wrong figure is the ledger's purpose.",
    "CENSUS_RESULT.md":
        "reports the census of other people's packages; its numbers are "
        "counts of script text, not release values.",
    "code/make_fixture.py":
        "generates declared-synthetic rows (Atlantis, Coral Front, "
        "Mocktown) to exercise the selection rule. Where a phrase in a "
        "fabricated free-text field coincides with one in the release, "
        "that is shared vocabulary, not a copied record.",
    "code/make_census_fixture.py":
        "same, for the census instrument's fixtures.",
}

# A value carried by many records is the database's published vocabulary,
# not a fact about any incident: the weapon-subtype and target-type labels
# are category terms from the codebook, which is a public document, and
# they appear in our selection rule and our fixture generator because that
# is what the rule and the fixture are about. A value carried by few
# records identifies those records, and reproducing it is reproducing a
# field value.
#
# This comment used to quote three of those labels as examples. The check
# then flagged ITSELF, twice, because the quoted labels are release
# values. That is the instrument acquiring the defect it exists to catch,
# which has happened to this project before, so the examples are described
# rather than quoted. Not an exemption: a fix.
#
# The line between the two is computable rather than a matter of taste:
# count the release rows that carry the value. The first version of this
# check had no such line and reported twelve breaches, of which seven were
# the codebook's own vocabulary.
VOCABULARY_IF_CARRIED_BY_AT_LEAST = 25


# Values too common to be evidence of anything: a value scan matching the
# string "1" in a JSON file says nothing.
def informative(v: str) -> bool:
    v = v.strip()
    if len(v) < 5:
        return False
    if re.fullmatch(r"[\d.\-]+", v) and len(v) < 8:
        return False
    return v.lower() not in {"unknown", "united states", "none", "other"}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--public", default=str(PUBLIC))
    ap.add_argument("--release", default="")
    a = ap.parse_args()
    pub = Path(a.public)
    if not pub.exists():
        print(f"FATAL: no public deposit at {pub}", file=sys.stderr)
        return 2

    problems = []

    # --- 1. column names -------------------------------------------------
    n_csv = 0
    for p in sorted(pub.rglob("*.csv")):
        n_csv += 1
        try:
            head = next(csv.reader(p.open(encoding="utf-8",
                                          errors="replace")))
        except StopIteration:
            continue
        bad = [c for c in head if c in GTD_FIELDS]
        if bad:
            problems.append(f"{p.relative_to(pub)}: release columns {bad}")

    # --- 2. values, if the release is available --------------------------
    release = Path(a.release) if a.release else None
    value_scan = "not run"
    if release and release.exists():
        ids = set()
        for p in pub.rglob("*.csv"):
            try:
                for row in csv.DictReader(p.open(encoding="utf-8",
                                                 errors="replace")):
                    if "eventid" in row and row["eventid"]:
                        ids.add(row["eventid"].strip())
            except Exception:                                # noqa: BLE001
                pass
        wanted, carried_by = {}, {}
        with release.open(encoding="latin-1", errors="replace",
                          newline="") as fh:
            for row in csv.DictReader(fh):
                here = row.get("eventid", "").strip() in ids
                for f in GTD_FIELDS:
                    v = (row.get(f) or "").strip()
                    if not informative(v):
                        continue
                    carried_by[v] = carried_by.get(v, 0) + 1
                    if here:
                        wanted.setdefault(v, set()).add(f)
        vocabulary = {v for v in wanted
                      if carried_by.get(v, 0)
                      >= VOCABULARY_IF_CARRIED_BY_AT_LEAST}
        wanted = {v: f for v, f in wanted.items() if v not in vocabulary}
        hay = {}
        for p in sorted(pub.rglob("*")):
            if not p.is_file():
                continue
            rel = str(p.relative_to(pub)).replace("\\", "/")
            if rel in EXEMPT_FROM_VALUE_SCAN:
                continue
            try:
                hay[rel] = p.read_text(encoding="utf-8", errors="replace")
            except Exception:                                # noqa: BLE001
                pass
        # Word boundaries, not raw substring. The first run reported a
        # file as holding a short free-text value when the file in fact
        # contained a longer codebook label with that value as a prefix,
        # and a substring search cannot tell one from the other.
        hits = []
        for v, fields in wanted.items():
            pat = re.compile(r"(?<![\w])" + re.escape(v) + r"(?![\w])")
            for rel, text in hay.items():
                if pat.search(text):
                    hits.append((rel, sorted(fields)[0], v))
                    break
        value_scan = (f"{len(wanted)} identifying values for {len(ids)} "
                      f"deposited eventids ({len(vocabulary)} codebook "
                      f"vocabulary terms set aside), {len(hits)} found")
        for rel, f, v in hits[:12]:
            problems.append(f"{rel}: holds the release value {v!r} "
                            f"(field {f})")
    else:
        value_scan = ("not run: no licensed release supplied, so only "
                      "column names were checked")

    print("=" * 72)
    print("PUBLIC DEPOSIT vs START'S PERMISSION")
    print("=" * 72)
    print(f"  csv files checked for release columns   {n_csv}")
    print(f"  value scan                              {value_scan}")
    print(f"  exemptions (value scan only)            "
          f"{len(EXEMPT_FROM_VALUE_SCAN)}")
    for k in EXEMPT_FROM_VALUE_SCAN:
        print(f"    {k}")
    print()
    if problems:
        for p in problems:
            print(f"  [BREACH] {p}")
        print(f"\nFAIL: {len(problems)} breach(es) of the permission")
        return 1
    if not (release and release.exists()):
        print("OK on column names. The value scan did not run, so this is "
              "a partial pass and is reported as one.")
        return 0
    print("OK: no release column and no release value in the deposit")
    return 0


if __name__ == "__main__":
    sys.exit(main())
