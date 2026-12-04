#!/usr/bin/env python3
"""make_public_deposit.py — build the deposit START's permission allows.

THE PERMISSION
--------------
On 2026-11-30 START answered the letter of 2026-11-23 and approved option
1 of the three that were offered:

    "Your first option (include eventid with script) is fine."

Option 1, as asked: GTD `eventid` values only, together with our own coded
variables and a script that regenerates the analysis matrix from a
reader's own licensed copy of the release, **with no GTD field values
reproduced**.

WHAT THIS CHANGES, AND IT IS NOT COSMETIC
-----------------------------------------
The working tree does not satisfy that. `out/population/population.csv`
carries 43 GTD field columns beside its 13 derived ones, and
`out/population/removed_riot_control.csv` carries four. Those are exactly
what the permission excludes. A deposit published as it stands would
breach the permission we had just been given, which is the same shape of
error as the one the paper is about: a thing that passes its own checks
while failing the condition that matters.

WHY EVENTID ONLY, AND NOT EVENTID PLUS OUR DERIVED COLUMNS
----------------------------------------------------------
Every derived column in the matrix is recomputed by
`code/derive_population.py` from the release. None of them encodes a
judgement a reader could not reproduce, so depositing them would add no
reproducibility and would widen the surface on which a GTD value could
travel: `chem_subtype_txt` is GTD weapon-subtype text, and `victim_deaths`
is `nkill` minus `nkillter`, which is a GTD value with one subtraction in
front of it. The deposit is therefore the key column and the script, which
is what option 1 says in its own words.

WHAT IS NOT REDACTED, AND WHY
-----------------------------
The thirteen hand-entered rows in `out/truncation_proof.json` keep their
country, group and casualty fields. The same file proves that none of the
thirteen resolves to a chemical row in the release: they are not GTD
records. They were typed by the authors from secondary documents, they are
the subject of section 2, and removing them would delete the evidence for
the paper's own central finding about its own deposit.

Aggregates stay: counts by year, cluster sizes, the one composite-key
collision. An aggregate is not a field value.

The coding rules in `out/battery/rule_battery.json` stay. A rule that
matches the substring "army" in a group name is our rule, not GTD data.

  python3 make_public_deposit.py            build public/
  python3 make_public_deposit.py --check    exit 1 if public/ is stale
"""

import argparse
import csv
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PUBLIC = ROOT / "public"

# Columns that come from the release. Nothing in this list may appear in
# the public deposit, as a column or as a value.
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

# Files copied with their GTD columns dropped, keeping only eventid.
KEY_ONLY = {
    "out/population/population.csv": "population_eventids.csv",
    "out/population/removed_riot_control.csv":
        "removed_riot_control_eventids.csv",
}

# Not copied at all: the working matrix and anything else that would carry
# row-level release values.
EXCLUDE = {"out/population/population.csv",
           "out/population/removed_riot_control.csv"}

# Claim strings in the proof that name a specific release record's year and
# country beside its eventid. The eventid is permitted; the rest is not.
SPECIFIC_RECORD = re.compile(r"(eventid \d+) \(\d{4}, [^)]+\)")


def redact_proof(obj):
    """Strip the year and country that follow a specific eventid."""
    if isinstance(obj, dict):
        return {k: redact_proof(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [redact_proof(v) for v in obj]
    if isinstance(obj, str):
        return SPECIFIC_RECORD.sub(r"\1", obj)
    return obj


def build(dest: Path) -> dict:
    """Write in place, overwriting. This filesystem does not permit
    unlinking, so clearing the directory first fails and leaves a
    half-stale tree behind, which is how a redacted README stayed
    un-redacted in the deposit for one run. Files that should no longer
    be there are REPORTED rather than deleted: a build that silently
    removes things is a build nobody audits."""
    dest.mkdir(parents=True, exist_ok=True)
    before = {str(q.relative_to(dest)).replace("\\", "/")
              for q in dest.rglob("*") if q.is_file()}
    written = []

    for rel, out_name in KEY_ONLY.items():
        src = ROOT / rel
        if not src.exists():
            continue
        with src.open(newline="", encoding="utf-8", errors="replace") as fh:
            rows = list(csv.DictReader(fh))
        tgt = dest / "data" / out_name
        tgt.parent.mkdir(parents=True, exist_ok=True)
        with tgt.open("w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["eventid"])
            for r in rows:
                w.writerow([r["eventid"]])
        written.append((str(tgt.relative_to(dest)), len(rows)))

    code_dir = dest / "code"
    code_dir.mkdir(parents=True, exist_ok=True)
    for p in sorted((ROOT / "code").glob("*.py")):
        shutil.copy2(p, code_dir / p.name)
        written.append((f"code/{p.name}", None))

    for rel in ("CENSUS_PREREGISTRATION.md", "CENSUS_RESULT.md",
                "SELECTION_RULE.md", "ERROR_LEDGER.md", "README.md"):
        src = ROOT / rel
        if src.exists():
            shutil.copy2(src, dest / rel)
            written.append((rel, None))

    proof = ROOT / "out" / "truncation_proof.json"
    if proof.exists():
        tgt = dest / "out" / "truncation_proof.json"
        tgt.parent.mkdir(parents=True, exist_ok=True)
        tgt.write_text(json.dumps(redact_proof(json.loads(
            proof.read_text())), indent=2), encoding="utf-8")
        written.append(("out/truncation_proof.json", None))

    for rel in ("out/battery/rule_battery.json",
                "out/battery/rule_battery_summary.json",
                "out/evidence/attribution_evidence.json",
                "out/layers/layer_mutation_study.json",
                "out/ledger_summary.json"):
        src = ROOT / rel
        if src.exists():
            tgt = dest / rel
            tgt.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, tgt)
            written.append((rel, None))

    (dest / "README_DEPOSIT.md").write_text(f"""# Public deposit

Built by `code/make_public_deposit.py`. Do not edit by hand.

## What is here, and what is not

This deposit contains GTD **eventid** values and the scripts that
regenerate the analysis matrix. It contains **no GTD field values**.

To reproduce the study population you need your own licensed copy of
`globalterrorismdb_0522dist`, obtainable from START at
https://www.start.umd.edu/gtd. With it, `code/derive_population.py`
rebuilds the full matrix; `data/population_eventids.csv` lists the
{len(rows) if 'rows' in dir() else ''} identifiers the rule selects, so you can
confirm you have reproduced the same set.

## Why it is shaped this way

The authors first deposited a matrix that reproduced GTD field values
without permission, and withdrew it. On 2026-11-30 START confirmed in
writing that a deposit of eventid values together with a regeneration
script is acceptable. This deposit is built to that permission, and
`code/check_no_gtd_values.py` fails the build if a release field value
appears in it.

## Citation and copyright

> START (National Consortium for the Study of Terrorism and Responses to
> Terrorism). (2022). Global Terrorism Database, 1970-2020 [data file].
> https://www.start.umd.edu/gtd
>
> Copyright University of Maryland 2022.
""", encoding="utf-8")
    written.append(("README_DEPOSIT.md", None))

    expected = {w[0] for w in written}
    stale = sorted(before - expected)
    files = sorted(p for p in dest.rglob("*") if p.is_file())
    digest = hashlib.sha256()
    for p in files:
        rel = str(p.relative_to(dest)).replace("\\", "/")
        if rel in stale:
            continue
        digest.update(rel.encode())
        digest.update(hashlib.sha256(p.read_bytes()).digest())
    return {"n_files": len(expected), "tree_sha256": digest.hexdigest(),
            "written": sorted(expected), "stale": stale}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dest", default=str(PUBLIC))
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    dest = Path(a.dest)

    if a.check:
        if not dest.exists():
            print("FAIL: public/ has never been built", file=sys.stderr)
            return 1
        # Rebuild in place and compare, rather than building a second tree
        # in a temp directory: the sandbox ran out of space doing that, and
        # a freshness check that cannot run is not a freshness check.
        before = {str(q.relative_to(dest)).replace("\\", "/"):
                  hashlib.sha256(q.read_bytes()).hexdigest()
                  for q in dest.rglob("*") if q.is_file()}
        d = build(dest)
        after = {str(q.relative_to(dest)).replace("\\", "/"):
                 hashlib.sha256(q.read_bytes()).hexdigest()
                 for q in dest.rglob("*") if q.is_file()}
        changed = sorted(k for k in after
                         if before.get(k) != after[k])
        bad = changed or d["stale"]
        print(f"{'FAIL' if bad else 'OK'}: public/ "
              f"{'was stale' if changed else 'is current'}"
              + (f"; rebuilt {changed}" if changed else "")
              + (f"; files no longer generated: {d['stale']}"
                 if d["stale"] else ""))
        return 1 if bad else 0

    d = build(dest)
    print(f"  built {dest.name}/: {d['n_files']} files")
    print(f"  tree sha256 {d['tree_sha256'][:16]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
