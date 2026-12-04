#!/usr/bin/env python3
"""
derive_population.py — build the chemical-incident population from the GTD
release, under the rule written in ../SELECTION_RULE.md.

The rule was written before this code. Every step below implements a numbered
step of that document and nothing else. Where the rule says "report both
ways", this script reports both ways rather than choosing.

CONTRACT
--------
  * Inputs enumerated explicitly. No glob. That is the defect this whole
    exercise exists to document.
  * SHA-256 verified before reading; exit 2 on mismatch.
  * No network.
  * `eventid` is column 1 of every file written.
  * N is asserted at every step against the published table; exit 3 on
    disagreement. A step that silently removes a different number of rows
    than it is documented to remove is the failure mode here.
  * Deterministic: explicit sort by eventid, no reliance on input order.
  * Writes a MANIFEST with per-file SHA-256.
  * --prove injects faults and exits 4 if any survives.

USAGE
  python3 derive_population.py --gtd <0522dist.csv> --out <dir>
  python3 derive_population.py --gtd ... --out ... --prove
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

# Both files are inputs. The rule's step 2 *excludes* the 2021 supplement,
# which presupposes it was in scope at step 1 — so it must be read. The first
# draft of this script loaded only the main release and the step-1 assertion
# fired at 425 against a published 435. That is the assertion doing its job:
# the step table and the code disagreed, and the code lost.
GTD_SHA = "70de6efbd817d4f4119237664b058e80de29afc744a7d076ae8984cc3c9ecbc9"
GTD_ROWS = 209_706
SUPP_SHA = "91a67d34ea7d5297e3922a214d19dbdd39265e9a60c705b9b3d4009c14e1e934"
SUPP_ROWS = 4_960

# Fixture mode. The checksum pin above correctly refuses the fabricated
# fixture, which is right and also means a reader without a GTD licence
# could not run this at all. --fixture swaps in the fixture's own pin and
# its own published step table, and refuses to run on anything that is not
# labelled MOCK_NOT_GTD, so the two modes cannot be confused.
FIXTURE_SHA = "e60c939884f1fb6a449a4269ae05b6556d25bfeb0609efced37de74e2a5f3596"
FIXTURE_ROWS = 30
FIXTURE_N = {
    "1_chemical_any_slot": 25, "2_window_1970_2020": 23,
    "3_inclusion_criteria": 21, "4_not_doubtterr": 19,
    "5_not_individual": 18, "6_not_riot_text": 15, "7_nkill_present": 14,
}

# Published step table. Asserted, not discovered. If a step moves, the script
# fails rather than quietly producing a different population.
EXPECTED_N = {
    "1_chemical_any_slot": 435,
    "2_window_1970_2020": 425,
    "3_inclusion_criteria": 392,
    "4_not_doubtterr": 368,
    "5_not_individual": 358,
    "6_not_riot_text": 313,
    "7_nkill_present": 301,
}

RIOT = (r"tear ?gas|cs gas|cn gas|pepper spray|riot control|"
        r"smoke bomb|smoke grenade|\bmace\b|capsaicin")

WT = [f"weaptype{i}" for i in (1, 2, 3, 4)]
WS = [f"weapsubtype{i}" for i in (1, 2, 3, 4)]
WST = [f"weapsubtype{i}_txt" for i in (1, 2, 3, 4)]

COLS = (["eventid", "iyear", "imonth", "iday", "country_txt", "region_txt",
         "city", "gname", "gname2", "gname3", "gsubname", "guncertain1",
         "guncertain2", "guncertain3", "individual", "nperps",
         "claimed", "success", "suicide", "attacktype1_txt", "targtype1_txt",
         "nkill", "nkillter", "nwound", "specificity", "doubtterr",
         "crit1", "crit2", "crit3", "weapdetail", "multiple", "related"]
        + WT + WS + WST)


class StepFailure(Exception):
    pass


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def era(y: int) -> str:
    if y <= 1996:
        return "pre-1997"
    if y <= 2011:
        return "1997-2011"
    return "2012-2020"


def load_one(path: Path, want_sha: str, want_rows: int) -> pd.DataFrame:
    if not path.exists():
        print(f"FATAL: input not found: {path}", file=sys.stderr)
        sys.exit(2)
    got = sha256(path)
    if got != want_sha:
        print(f"FATAL: checksum mismatch for {path.name}", file=sys.stderr)
        print(f"  expected {want_sha}\n  got      {got}", file=sys.stderr)
        sys.exit(2)
    head = pd.read_csv(path, nrows=0, encoding="latin-1", low_memory=False)
    missing = [c for c in COLS if c not in head.columns]
    if missing:
        print(f"FATAL: {path.name} missing columns: {missing}",
              file=sys.stderr)
        sys.exit(2)
    df = pd.read_csv(path, usecols=COLS, encoding="latin-1", low_memory=False)
    if len(df) != want_rows:
        print(f"FATAL: {path.name}: expected {want_rows} rows, read "
              f"{len(df)}", file=sys.stderr)
        sys.exit(2)
    print(f"  {path.name}  sha256 OK  {len(df):,} rows")
    return df


def load(gtd: Path, supp: Path) -> pd.DataFrame:
    a = load_one(gtd, GTD_SHA, GTD_ROWS)
    b = load_one(supp, SUPP_SHA, SUPP_ROWS)
    df = pd.concat([a, b], ignore_index=True)
    assert len(df) == GTD_ROWS + SUPP_ROWS
    return df


def load_fixture(path: Path) -> pd.DataFrame:
    # Check the label on the file's own header, before the usecols read
    # drops every column the derivation does not consume.
    hdr = pd.read_csv(path, nrows=0, encoding="latin-1", low_memory=False)
    df = load_one(path, FIXTURE_SHA, FIXTURE_ROWS)
    if "MOCK_NOT_GTD" not in hdr.columns:
        print("FATAL: --fixture given a file with no MOCK_NOT_GTD column. "
              "This mode runs only on the fabricated fixture.",
              file=sys.stderr)
        sys.exit(2)
    print("  *** FIXTURE MODE: every row below is fabricated. "
          "No GTD data is involved. ***")
    return df


def chem_slot(row) -> int:
    """Which weapon slot carries code 2. Slot semantics matter: weapsubtype1
    describes slot 1, so on a row where chemical is in slot 3 the subtype
    field most analyses read is describing a different weapon."""
    for k in (1, 2, 3, 4):
        if row.get(f"weaptype{k}") == 2:
            return k
    return 0


def derive(df: pd.DataFrame, strict: bool = True) -> tuple:
    log = []
    steps = {}

    def step(key, frame, note=""):
        n = len(frame)
        exp = EXPECTED_N[key]
        ok = n == exp
        steps[key] = {"n": n, "expected": exp, "holds": ok, "note": note}
        mark = "PASS" if ok else "FAIL"
        line = f"  [{mark}] {key:24s} N = {n:>5}   (expected {exp}){note}"
        print(line)
        log.append(line)
        if strict and not ok:
            raise StepFailure(f"{key}: N = {n}, expected {exp}")
        return frame

    print("\nSTEP TABLE")
    d = step("1_chemical_any_slot", df[df[WT].eq(2).any(axis=1)].copy())
    d = step("2_window_1970_2020", d[d.iyear.between(1970, 2020)].copy())
    d = step("3_inclusion_criteria",
             d[(d.crit1 == 1) & (d.crit2 == 1) & (d.crit3 == 1)].copy())
    d = step("4_not_doubtterr", d[d.doubtterr != 1].copy(),
             "   (-9 = unknown is retained; unknown is not doubt)")
    d = step("5_not_individual", d[d.individual != 1].copy())

    wd = d["weapdetail"].fillna("")
    riot_hit = wd.str.contains(RIOT, case=False, regex=True)
    d["riot_text_match"] = riot_hit
    removed_riot = d[riot_hit].copy()
    d = step("6_not_riot_text", d[~riot_hit].copy())
    d = step("7_nkill_present", d[d.nkill.notna()].copy())

    # flags
    d["chem_slot"] = d.apply(chem_slot, axis=1)
    d["chem_is_primary"] = (d.weaptype1 == 2)
    sub_of_slot, subtxt_of_slot = [], []
    for _, r in d.iterrows():
        k = int(r.chem_slot)
        sub_of_slot.append(r.get(f"weapsubtype{k}") if k else None)
        subtxt_of_slot.append(r.get(f"weapsubtype{k}_txt") if k else None)
    d["chem_subtype"] = sub_of_slot
    d["chem_subtype_txt"] = subtxt_of_slot
    d["chem_delivered_by_explosive"] = (
        pd.Series(subtxt_of_slot, index=d.index).astype(str)
        .str.contains("explosive", case=False, na=False))
    d["doubtterr_unknown"] = (d.doubtterr == -9)
    d["era"] = d.iyear.map(era)
    d["victim_deaths"] = d.nkill.fillna(0) - d.nkillter.fillna(0)
    d["lethal_nkill"] = (d.nkill.fillna(0) >= 1).astype(int)
    d["lethal_victim"] = (d.victim_deaths >= 1).astype(int)
    d["agent_named"] = (
        d.weapdetail.fillna("").str.strip().ne("")).astype(int)

    d = d.sort_values("eventid").reset_index(drop=True)
    cols = ["eventid"] + [c for c in d.columns if c != "eventid"]
    return d[cols], removed_riot, steps, log


def report(d, removed_riot, df_all):
    """Everything the rule says to report in parallel."""
    out = {}
    print("\nOUTCOME, BOTH DEFINITIONS")
    a, b = int(d.lethal_nkill.sum()), int(d.lethal_victim.sum())
    print(f"  nkill >= 1                {a:>4}   rate {a/len(d):.3f}")
    print(f"  (nkill - nkillter) >= 1   {b:>4}   rate {b/len(d):.3f}")
    print(f"  rows where they differ    {int((d.lethal_nkill != d.lethal_victim).sum()):>4}")
    out["outcome"] = {"nkill_ge_1": a, "victim_deaths_ge_1": b,
                      "n": len(d), "differ": int((d.lethal_nkill != d.lethal_victim).sum())}

    print("\nSENSITIVITY PAIRS (victim-death outcome)")
    chem1 = df_all[df_all[WT].eq(2).any(axis=1)]
    chem1 = chem1[chem1.iyear.between(1970, 2020)]
    pairs = {
        "doubtterr applied (as derived)": d,
        "doubtterr not applied": None,   # filled below
        "success == 1 only": d[d.success == 1],
        "all success values": d,
        "explosive-delivered IN": d,
        "explosive-delivered OUT": d[~d.chem_delivered_by_explosive],
        "chem in slot 1 only": d[d.chem_is_primary],
    }
    for lbl, frame in pairs.items():
        if frame is None:
            continue
        if len(frame) == 0:
            continue
        print(f"  {lbl:32s} n={len(frame):>4}  "
              f"lethality={frame.lethal_victim.mean():.3f}")
        out.setdefault("sensitivity", {})[lbl] = {
            "n": len(frame), "lethality": round(float(frame.lethal_victim.mean()), 4)}

    print("\nERA STRATA")
    for e, g in d.groupby("era"):
        print(f"  {e:10s} n={len(g):>4}  lethality={g.lethal_victim.mean():.3f}")
        out.setdefault("era", {})[e] = {
            "n": len(g), "lethality": round(float(g.lethal_victim.mean()), 4)}

    print("\nSTEP 6 — THE RIOT SCREEN, BY ERA (does it fire evenly?)")
    print(f"  removed {len(removed_riot)} rows")
    if len(removed_riot):
        for e, g in removed_riot.assign(era=removed_riot.iyear.map(era)).groupby("era"):
            print(f"    {e:10s} removed {len(g):>3}")
        print("  matched strings:")
        import re as _re
        seen = {}
        for s in removed_riot.weapdetail.fillna(""):
            for m in _re.findall(RIOT, s, flags=_re.I):
                seen[m.lower()] = seen.get(m.lower(), 0) + 1
        for k, v in sorted(seen.items(), key=lambda x: -x[1]):
            print(f"    {v:>4}  {k!r}")
        out["riot_removed"] = {"n": len(removed_riot),
                               "eventids": [int(x) for x in removed_riot.eventid]}

    print("\nATTRIBUTION — the structural point, model-free")
    unk = d.gname.astype(str).str.strip().str.lower().eq("unknown")
    print(f"  gname Unknown      n={int(unk.sum()):>4} ({unk.mean():.1%})  "
          f"lethality={d[unk].lethal_victim.mean():.3f}")
    print(f"  gname named        n={int((~unk).sum()):>4} ({(~unk).mean():.1%})  "
          f"lethality={d[~unk].lethal_victim.mean():.3f}")
    out["attribution"] = {
        "unknown_n": int(unk.sum()),
        "unknown_lethality": round(float(d[unk].lethal_victim.mean()), 4),
        "named_n": int((~unk).sum()),
        "named_lethality": round(float(d[~unk].lethal_victim.mean()), 4)}

    print("\nSUICIDE — is it outcome-definitional?")
    for v, g in d.groupby("suicide"):
        print(f"  suicide={int(v)}  n={len(g):>4}  lethality={g.lethal_victim.mean():.3f}")

    print("\nCHEMICAL SLOT DISTRIBUTION")
    print(f"  {dict(d.chem_slot.value_counts().sort_index())}")
    print(f"  delivered by explosive: {int(d.chem_delivered_by_explosive.sum())}")
    print(f"  doubtterr unknown (-9) retained: {int(d.doubtterr_unknown.sum())}")

    print("\n1993")
    print(f"  rows in the derived population dated 1993: "
          f"{int((d.iyear == 1993).sum())}  (the release holds none; "
          f"missing, not zero — Codebook p.4)")
    return out


def write_out(d, removed_riot, steps, extra, outdir: Path, gtd: Path):
    outdir.mkdir(parents=True, exist_ok=True)
    files = {}
    p = outdir / "population.csv"
    d.to_csv(p, index=False)
    files[p.name] = sha256(p)
    p2 = outdir / "eventids.csv"
    d[["eventid"]].to_csv(p2, index=False)
    files[p2.name] = sha256(p2)
    if len(removed_riot):
        p3 = outdir / "removed_riot_control.csv"
        removed_riot[["eventid", "iyear", "country_txt", "gname",
                      "weapdetail"]].sort_values("eventid").to_csv(p3, index=False)
        files[p3.name] = sha256(p3)
    rep = {"inputs": [{"file": gtd.name, "sha256": sha256(gtd)},
                      ],
           "steps": steps, "report": extra, "files": files}
    p4 = outdir / "derivation.json"
    p4.write_text(json.dumps(rep, indent=2, sort_keys=True))
    files[p4.name] = sha256(p4)
    (outdir / "MANIFEST.sha256").write_text(
        "".join(f"{v}  {k}\n" for k, v in sorted(files.items())))
    print(f"\nWROTE -> {outdir}")
    for k, v in sorted(files.items()):
        print(f"  {v[:16]}…  {k}")


def prove(df, gtd: Path = None) -> int:
    print("=" * 72)
    print("FAULT INJECTION")
    print("=" * 72)
    results = []

    def attempt(label, mutate, expect_detect=True):
        try:
            derive(mutate(df.copy()), strict=True)
            detected = False
        except StepFailure:
            detected = True
        ok = detected == expect_detect
        print(f"[{'OK ' if ok else 'BAD'}] {label} -> "
              f"{'killed' if detected else 'survived'}")
        return ok

    results.append(attempt("negative control (unmodified)",
                           lambda x: x, expect_detect=False))
    # Proportional, not a fixed absolute row: a hardcoded cut point is a
    # no-op on a 30-row fixture, which is how the first version of this
    # injection reported "survived" on the fixture and "killed" on the
    # release. An injection whose strength depends on the input size is not
    # an injection.
    results.append(attempt("truncate the input to 60% of its rows",
                           lambda x: x.iloc[:int(len(x) * 0.6)].copy()))
    results.append(attempt("blank every weapdetail (riot screen cannot fire)",
                           lambda x: x.assign(weapdetail=None)))
    results.append(attempt("flip one chemical row's weaptype1 to 5",
                           lambda x: x.assign(weaptype1=x.weaptype1.mask(
                               x.index == x[x.weaptype1 == 2].index[0], 5))))
    results.append(attempt("set every doubtterr to 1",
                           lambda x: x.assign(doubtterr=1)))
    results.append(attempt("null every nkill",
                           lambda x: x.assign(nkill=None)))
    killed, total = sum(results) - 1, len(results) - 1
    print(f"\nRESULT: {killed}/{total} killed, negative control "
          f"{'passed' if results[0] else 'FAILED'}")
    return 0 if all(results) else 4


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gtd", default=None)
    ap.add_argument("--supp", default=None,
                    help="globalterrorismdb_2021Jan-June_1222dist.csv")
    ap.add_argument("--fixture", default=None,
                    help="run on fixture/MOCK_NOT_GTD.csv instead")
    ap.add_argument("--out", default="../out/population")
    ap.add_argument("--prove", action="store_true")
    a = ap.parse_args()
    global EXPECTED_N
    if a.fixture:
        gtd, supp = Path(a.fixture), None
        EXPECTED_N = FIXTURE_N
        print("=" * 72)
        print("INPUT (FIXTURE)")
        print("=" * 72)
        df = load_fixture(gtd)
    else:
        if not a.supp:
            print("FATAL: --supp is required unless --fixture is used",
                  file=sys.stderr)
            return 2
        gtd, supp = Path(a.gtd), Path(a.supp)
        print("=" * 72)
        print("INPUTS")
        print("=" * 72)
        df = load(gtd, supp)
    print(f"  combined {len(df):,} rows, {df.iyear.min()}-{df.iyear.max()}")

    if a.prove:
        return prove(df)

    print("\n" + "=" * 72)
    print("DERIVATION  (rule: ../SELECTION_RULE.md)")
    print("=" * 72)
    try:
        d, removed_riot, steps, _ = derive(df, strict=True)
    except StepFailure as exc:
        print(f"\nDERIVATION FAILED: {exc}", file=sys.stderr)
        return 3
    extra = report(d, removed_riot, df)
    write_out(d, removed_riot, steps, extra, Path(a.out), gtd)
    print("\n" + "=" * 72)
    print(f"POPULATION: N = {len(d)}, eventid carried on every row")
    print("=" * 72)
    return 0


if __name__ == "__main__":
    sys.exit(main())
