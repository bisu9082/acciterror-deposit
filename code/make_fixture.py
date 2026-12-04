#!/usr/bin/env python3
"""
make_fixture.py — build MOCK_NOT_GTD, a fabricated stand-in for the release.

WHY
---
The derivation cannot ship the GTD. A reviewer without a licence therefore
cannot run it, and a pipeline nobody can run is a claim, not evidence. This
builds a small file with the GTD's column names, dtypes and code values and
entirely invented content, so that the whole derivation — every step, the
riot screen, the slot logic, the fault injections — executes end to end for
anyone.

READ THIS FIRST
---------------
The output is NOT GTD data and contains no GTD data. Every row is invented.
Every row carries `MOCK_NOT_GTD = 1`. The eventids are in a 9999xxxx range
that cannot collide with real ones. The file is named `MOCK_NOT_GTD.csv` and
its first data column says so.

The authors of this project once shipped a file of plausible-looking invented
rows without saying so. That is the defect this whole repository documents.
This fixture is invented on purpose, labelled in six places, and must never
be used for anything but exercising code.

DESIGN
------
The fixture is built to make each selection step remove a known, non-zero
number of rows, so that a step which silently stops working is visible. The
expected counts are asserted here and published, so the fixture is itself a
test of the derivation rather than only an input to it.
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

SEED = 20261121
MOCK_ID_BASE = 999900000000

WT = [f"weaptype{i}" for i in (1, 2, 3, 4)]
WS = [f"weapsubtype{i}" for i in (1, 2, 3, 4)]
WST = [f"weapsubtype{i}_txt" for i in (1, 2, 3, 4)]
COLS = (["eventid", "iyear", "imonth", "iday", "country_txt", "region_txt",
         "city", "gname", "gname2", "gname3", "gsubname", "guncertain1",
         "guncertain2", "guncertain3", "individual", "nperps", "claimed",
         "success", "suicide", "attacktype1_txt", "targtype1_txt", "nkill",
         "nkillter", "nwound", "specificity", "doubtterr", "crit1", "crit2",
         "crit3", "weapdetail", "multiple", "related"]
        + WT + WS + WST)

# Each spec is one row. Fields left out get neutral defaults. The comment on
# each says which selection step it is there to exercise.
ROWS = [
    # --- kept: ordinary chemical rows, slot 1, various eras -----------
    dict(y=1974, c="Atlantis", g="Coral Front", wt1=2, ws1=1,
         wd="Unidentified irritant substance released in a stairwell.",
         nk=0, nw=3),
    dict(y=1983, c="Atlantis", g="Coral Front", wt1=2, ws1=1,
         wd="Contaminated beverage shipment.", nk=2, nw=11),
    dict(y=1991, c="Borduria", g="Unknown", wt1=2, ws1=1,
         wd="Industrial solvent poured into a ventilation intake.",
         nk=0, nw=0),
    dict(y=1999, c="Borduria", g="Unknown", wt1=2, ws1=1,
         wd="Unknown toxic liquid.", nk=1, nw=4),
    dict(y=2004, c="Syldavia", g="Black Pelican Brigade", wt1=2, ws1=1,
         wd="Agricultural pesticide concentrate.", nk=3, nw=20),
    dict(y=2013, c="Syldavia", g="Black Pelican Brigade", wt1=2, ws1=30,
         wd="Improvised device incorporating an industrial gas cylinder.",
         nk=6, nw=40),
    dict(y=2016, c="Syldavia", g="Black Pelican Brigade", wt1=2, ws1=30,
         wd="Device with a chlorine canister.", nk=9, nw=55),
    dict(y=2018, c="Syldavia", g="Unknown", wt1=2, ws1=1,
         wd="Unidentified gas in a market.", nk=0, nw=12),
    dict(y=2019, c="Ruritania", g="Unknown", wt1=2, ws1=1,
         wd="Suspected toxic powder in envelopes.", nk=0, nw=2),
    dict(y=2020, c="Ruritania", g="Ruritanian Liberation Council", wt1=2,
         ws1=1, wd="Poisoned water container at a checkpoint.", nk=4, nw=9),

    # --- kept: chemical recorded in slot 2 and slot 3 ------------------
    # Exercises the any-slot rule. weapsubtype1 here describes a DIFFERENT
    # weapon, which is the trap the derivation must avoid.
    dict(y=2014, c="Syldavia", g="Black Pelican Brigade", wt1=6, ws1=16,
         wt2=2, ws2=30, wd="Explosive device with a chemical payload.",
         nk=7, nw=31),
    dict(y=2017, c="Borduria", g="Unknown", wt1=5, ws1=2, wt2=2, ws2=1,
         wd="Shooting followed by release of a toxic substance.",
         nk=2, nw=6),
    dict(y=2015, c="Atlantis", g="Coral Front", wt1=9, ws1=11, wt2=8,
         wt3=2, ws3=1, wd="Assault and a poisoned food supply.",
         nk=1, nw=5),

    # --- removed at step 2: outside the window ------------------------
    dict(y=2021, c="Syldavia", g="Unknown", wt1=2, ws1=1,
         wd="Toxic substance, half-year supplement.", nk=1, nw=2),
    dict(y=2021, c="Ruritania", g="Unknown", wt1=2, ws1=1,
         wd="Unknown chemical.", nk=0, nw=1),

    # --- removed at step 3: inclusion criteria ------------------------
    dict(y=2002, c="Atlantis", g="Profit Syndicate", wt1=2, ws1=1,
         wd="Product tampering for extortion.", nk=0, nw=8, crit1=0),
    dict(y=2006, c="Borduria", g="Unknown", wt1=2, ws1=1,
         wd="Unclear motive.", nk=1, nw=0, crit3=0),

    # --- removed at step 4: doubtterr == 1 ----------------------------
    dict(y=2012, c="Syldavia", g="Unknown", wt1=2, ws1=1,
         wd="Possible chemical release during an armed clash.",
         nk=5, nw=14, doubt=1),
    dict(y=1995, c="Borduria", g="Unknown", wt1=2, ws1=1,
         wd="Disputed poisoning.", nk=2, nw=3, doubt=1),

    # --- retained at step 4: doubtterr == -9 (unknown is not doubt) ---
    dict(y=1979, c="Atlantis", g="Unknown", wt1=2, ws1=1,
         wd="Historical case, classification not recorded.",
         nk=0, nw=1, doubt=-9),

    # --- removed at step 5: unaffiliated individual -------------------
    dict(y=2008, c="Ruritania", g="Unknown", wt1=2, ws1=1,
         wd="Lone actor, household chemical.", nk=1, nw=1, indiv=1),

    # --- removed at step 6: riot-control text -------------------------
    dict(y=1986, c="Atlantis", g="Coral Front", wt1=2, ws1=1,
         wd="Tear gas canisters thrown into a hall.", nk=0, nw=22),
    dict(y=2011, c="Borduria", g="Unknown", wt1=2, ws1=1,
         wd="Pepper spray used against a queue.", nk=0, nw=7),
    dict(y=2015, c="Ruritania", g="Unknown", wt1=2, ws1=1,
         wd="Smoke bomb and CS gas.", nk=0, nw=4),

    # --- removed at step 7: nkill missing -----------------------------
    dict(y=1997, c="Syldavia", g="Unknown", wt1=2, ws1=1,
         wd="Toxic fumes, casualties not reported.", nk=None, nw=None),

    # --- never selected: not chemical in any slot ---------------------
    dict(y=2000, c="Atlantis", g="Coral Front", wt1=6, ws1=16,
         wd="Explosive device.", nk=3, nw=10),
    dict(y=2005, c="Borduria", g="Unknown", wt1=5, ws1=2,
         wd="Firearms attack.", nk=2, nw=2),
    dict(y=2010, c="Syldavia", g="Unknown", wt1=1, ws1=None,
         wd="Biological agent suspected.", nk=0, nw=0),
    dict(y=2012, c="Ruritania", g="Unknown", wt1=3, ws1=None,
         wd="Radiological material.", nk=0, nw=0),
    dict(y=2016, c="Atlantis", g="Unknown", wt1=8, ws1=None,
         wd="Incendiary attack.", nk=1, nw=3),
]

SUBTXT = {1: "Poisoning", 2: "Unknown Gun Type", 11: "Blunt Object",
          16: "Projectile (rockets, mortars, RPGs, etc.)", 30: "Explosive"}
WTTXT = {1: "Biological", 2: "Chemical", 3: "Radiological", 5: "Firearms",
         6: "Explosives", 8: "Incendiary", 9: "Melee"}
REGION = {"Atlantis": "Mock Region A", "Borduria": "Mock Region B",
          "Syldavia": "Mock Region C", "Ruritania": "Mock Region D"}

# Published expectations. The fixture is a test, not just an input.
#
# Derived by hand from the ROWS table above, then checked against the code.
# The first version of this dict said 24 / 22 / 20 / 18 / 17 / 14 / 13 and
# the self-check failed on every line by exactly one. The error was mine:
# the chemical rows are 10 (slot 1, kept) + 3 (slots 2-3) + 2 (step 2)
# + 2 (step 3) + 2 (step 4) + 1 (step 4, the -9 row, retained) + 1 (step 5)
# + 3 (step 6) + 1 (step 7) = 25, not 24. The counts below are hand-verified
# against that enumeration; they were not copied from the code's output.
EXPECTED = {
    "1_chemical_any_slot": 25,   # 30 rows minus the 5 non-chemical
    "2_window_1970_2020": 23,    # minus 2 rows dated 2021
    "3_inclusion_criteria": 21,  # minus crit1=0 and crit3=0
    "4_not_doubtterr": 19,       # minus 2 doubt=1; the -9 row stays
    "5_not_individual": 18,      # minus 1 lone actor
    "6_not_riot_text": 15,       # minus tear gas, pepper spray, smoke bomb
    "7_nkill_present": 14,       # minus 1 row with nkill missing
}


def build() -> pd.DataFrame:
    recs = []
    for i, r in enumerate(ROWS, 1):
        rec = {c: None for c in COLS}
        rec.update({
            "eventid": MOCK_ID_BASE + i,
            "iyear": r["y"], "imonth": (i % 12) + 1, "iday": (i % 28) + 1,
            "country_txt": r["c"], "region_txt": REGION[r["c"]],
            "city": f"Mocktown {i}",
            "gname": r["g"], "gname2": None, "gname3": None,
            "gsubname": None, "guncertain1": 0, "guncertain2": None,
            "guncertain3": None,
            "individual": r.get("indiv", 0), "nperps": r.get("nperps", -99),
            "claimed": 0, "success": r.get("success", 1), "suicide": 0,
            "attacktype1_txt": "Unarmed Assault",
            "targtype1_txt": "Private Citizens & Property",
            "nkill": r.get("nk"), "nkillter": r.get("nkt", 0),
            "nwound": r.get("nw"), "specificity": 1,
            "doubtterr": r.get("doubt", 0),
            "crit1": r.get("crit1", 1), "crit2": r.get("crit2", 1),
            "crit3": r.get("crit3", 1),
            "weapdetail": r["wd"], "multiple": 0, "related": None,
            "MOCK_NOT_GTD": 1,
        })
        for k in (1, 2, 3, 4):
            wt = r.get(f"wt{k}")
            ws = r.get(f"ws{k}")
            rec[f"weaptype{k}"] = wt
            rec[f"weaptype{k}_txt"] = WTTXT.get(wt) if wt else None
            rec[f"weapsubtype{k}"] = ws
            rec[f"weapsubtype{k}_txt"] = SUBTXT.get(ws) if ws else None
        recs.append(rec)
    df = pd.DataFrame(recs)
    cols = ["MOCK_NOT_GTD", "eventid"] + [c for c in df.columns
                                          if c not in ("MOCK_NOT_GTD",
                                                       "eventid")]
    return df[cols].sort_values("eventid").reset_index(drop=True)


def self_check(df: pd.DataFrame) -> dict:
    """Walk the same steps the derivation walks and assert the published
    counts. If this fails the fixture is wrong, not the derivation."""
    got, d = {}, df.copy()
    wtc = [c for c in WT if c in d.columns]
    d = d[d[wtc].eq(2).any(axis=1)];  got["1_chemical_any_slot"] = len(d)
    d = d[d.iyear.between(1970, 2020)];  got["2_window_1970_2020"] = len(d)
    d = d[(d.crit1 == 1) & (d.crit2 == 1) & (d.crit3 == 1)]
    got["3_inclusion_criteria"] = len(d)
    d = d[d.doubtterr != 1];  got["4_not_doubtterr"] = len(d)
    d = d[d.individual != 1];  got["5_not_individual"] = len(d)
    riot = (r"tear ?gas|cs gas|cn gas|pepper spray|riot control|"
            r"smoke bomb|smoke grenade|\bmace\b|capsaicin")
    d = d[~d.weapdetail.fillna("").str.contains(riot, case=False, regex=True)]
    got["6_not_riot_text"] = len(d)
    d = d[d.nkill.notna()];  got["7_nkill_present"] = len(d)
    return got


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="../fixture")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    df = build()
    got = self_check(df)

    print("=" * 68)
    print("MOCK_NOT_GTD — fabricated fixture, contains no GTD data")
    print("=" * 68)
    print(f"  rows {len(df)}, columns {len(df.columns)}")
    ok = True
    for k, exp in EXPECTED.items():
        g = got[k]
        mark = "PASS" if g == exp else "FAIL"
        if g != exp:
            ok = False
        print(f"  [{mark}] {k:24s} {g:>3}  (expected {exp})")
    if not ok:
        print("\nFIXTURE IS WRONG — the published expectations do not match "
              "what the fixture produces.", file=sys.stderr)
        return 3

    p = out / "MOCK_NOT_GTD.csv"
    df.to_csv(p, index=False)
    h = hashlib.sha256(p.read_bytes()).hexdigest()
    meta = {"warning": "FABRICATED DATA. Contains no GTD records. "
                       "Every row is invented. For exercising code only.",
            "rows": len(df), "sha256": h, "expected_steps": EXPECTED,
            "eventid_range": [int(df.eventid.min()), int(df.eventid.max())]}
    (out / "MOCK_NOT_GTD.json").write_text(json.dumps(meta, indent=2))
    (out / "README.md").write_text(
        "# MOCK_NOT_GTD — fabricated, not data\n\n"
        "**Every row in `MOCK_NOT_GTD.csv` is invented.** It contains no\n"
        "Global Terrorism Database records and must never be used for any\n"
        "analysis. It exists so that a reader without a GTD licence can\n"
        "execute the derivation and the fault injections end to end.\n\n"
        "Countries are Atlantis, Borduria, Syldavia and Ruritania. Event IDs\n"
        "are in a 9999… range that cannot collide with real ones. Every row\n"
        "carries `MOCK_NOT_GTD = 1`.\n\n"
        "The fixture is also a test: each selection step is built to remove a\n"
        "known, non-zero number of rows, so a step that silently stops\n"
        "working is visible. Expected counts are in `MOCK_NOT_GTD.json` and\n"
        "are asserted by `code/make_fixture.py`.\n\n"
        f"`MOCK_NOT_GTD.csv` sha256 `{h}`\n")
    print(f"\n  sha256 {h}")
    print(f"  -> {p}")
    print("\n  Labelled in six places: filename, first column, README, JSON "
          "warning, eventid range, invented country names.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
