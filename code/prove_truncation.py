#!/usr/bin/env python3
"""
prove_truncation.py — evidence that the published 203-row coding matrix was
built from a truncated input, and that thirteen of its rows are not from the
stated source.

WHAT THIS PROVES
----------------
The analysis script that produced the matrix declares its input like this
(analysis_main.py, lines 53-57):

    xlsx = '.../uploads/globalterrorismdb_0522dist-*.xlsx'
    files = glob.glob(xlsx)
    if files:
        subprocess.run([sys.executable, '-m', 'xlsx2csv', files[0], ...])

The glob pattern carries a '-*' suffix matching the parts of a split upload,
and only files[0] is converted. Part one ended in mid-May 2010.

Claim 1 (TRUNCATION). Rows 0..189 of the matrix are, in file order, exactly
  the first 190 rows of the release that match the script's own chemical
  filter. Established by ordered-sequence equality on
  (year, country, nkill, nwound), 190 against 190.

Claim 2 (CUT POINT). The row after the cut is a real chemical row in the
  release that the pipeline never saw. 157 chemical rows, all 2010-2020,
  were never read.

Claim 3 (OUT-OF-SOURCE ROWS). Rows 190..202 are hand-written literals in
  the analysis script, sourced to OPCW / HRW / CTC documents. None of them
  is a chemical row of the release. Three of them are shown absent by
  checks that do not depend on the composite key at all: no row anywhere in
  the release names a Syrian state force, none has 1429 fatalities, and
  there is no United Kingdom chemical row in 2018.

  The composite key is reported here but is NOT treated as establishing
  identity, because it cannot: one of the thirteen collides with fourteen
  unrelated non-chemical rows on (year, country, nkill, nwound). That
  collision is itself part of the finding — the matrix carries no eventid,
  so no key available to a reader can settle what these rows are.

Claim 4 (COMPLETE EARLY WINDOW). For 1970-2009 the matrix holds the whole
  chemical population of the release: 185 source rows, 185 matrix rows.

WHY IT MATTERS
--------------
All four defects are upstream of the coded matrix. The verification suite
shipped with the original deposit recomputes reported quantities from that
matrix and compares them to the manuscript. Its inputs never reach the
release, so it cannot see any of this, and it passed 105 of 105 checks.

CONTRACT
--------
This script enumerates its inputs explicitly. It does not glob. It does not
touch the network. It verifies the SHA-256 of every input before reading it
and exits non-zero on any mismatch. Every claim is asserted, not printed.

  exit 0  all claims hold
  exit 2  an input is missing, or its checksum does not match
  exit 3  a claim failed
  exit 4  --prove mode: an injected fault was NOT detected

USAGE
-----
  python3 prove_truncation.py --gtd <0522dist.csv> --matrix <raw_results.csv>
  python3 prove_truncation.py ... --prove      # fault injection self-test
  python3 prove_truncation.py ... --json out.json

The 2021 Jan-June supplement is deliberately NOT an input: the original
pipeline reads it but never appends it to `frames`, so it contributed
nothing to the matrix. That is itself recorded below as an observation.
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

# --------------------------------------------------------------------------
# Pinned inputs. A reader with a different release will see a checksum
# failure rather than a silently different answer. That is the intent.
# --------------------------------------------------------------------------
EXPECTED = {
    "gtd": {
        "name": "globalterrorismdb_0522dist.csv",
        "sha256": "70de6efbd817d4f4119237664b058e80de29afc744a7d076ae8984cc3c9ecbc9",
        "bytes": 193_242_016,
        "rows": 209_706,
        "note": "converted from globalterrorismdb_0522dist.xlsx, sha256 "
                "4f372d996ba31365f69a13b15a1e72507c7d8b65faad430e9343b44a538c2b07",
    },
    "matrix": {
        "name": "raw_results_fixed.csv",
        "sha256": "8aeceb3df2ba8e55920dd89b02bb0b267e399e3ac0f18ff1cd98ea15a39ee4b5",
        "bytes": None,
        "rows": 203,
        "note": "the frozen coded matrix as deposited; carries no eventid",
    },
}

# Expected results. Asserted, not discovered.
N_CHEM_IN_RELEASE = 347
N_GTD_ROWS_IN_MATRIX = 190
N_MANUAL_ROWS = 13
N_NEVER_READ = 157
CUT_LAST_INCLUDED_EVENTID = 201005110007
CUT_FIRST_DROPPED_EVENTID = 201006110005
CUT_ABSOLUTE_ROW = 96_445          # 0-based position in the release
N_CHEM_1970_2009 = 185

USECOLS = ["eventid", "iyear", "country_txt", "gname", "nkill", "nwound",
           "weaptype1_txt"]


class ProofFailure(Exception):
    pass


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def check_input(path: Path, spec: dict, skip_hash: bool) -> dict:
    if not path.exists():
        print(f"FATAL: input not found: {path}", file=sys.stderr)
        sys.exit(2)
    got = sha256(path)
    rec = {"path": str(path), "sha256": got, "expected_sha256": spec["sha256"]}
    if skip_hash:
        rec["hash_checked"] = False
        print(f"  {path.name}\n    sha256 {got}  (NOT CHECKED, --prove mode)")
        return rec
    rec["hash_checked"] = True
    if got != spec["sha256"]:
        print(f"FATAL: checksum mismatch for {path.name}", file=sys.stderr)
        print(f"  expected {spec['sha256']}", file=sys.stderr)
        print(f"  got      {got}", file=sys.stderr)
        print("\nThis script is pinned to one release. A different release is "
              "not a different answer, it is a different question.",
              file=sys.stderr)
        sys.exit(2)
    print(f"  {path.name}\n    sha256 {got}  OK")
    return rec


def load_release(path: Path) -> pd.DataFrame:
    head = pd.read_csv(path, nrows=0, encoding="latin-1", low_memory=False)
    missing = [c for c in USECOLS if c not in head.columns]
    if missing:
        raise ProofFailure(f"release is missing expected columns: {missing}")
    df = pd.read_csv(path, usecols=USECOLS, encoding="latin-1",
                     low_memory=False)
    df["_abs_row"] = range(len(df))
    return df


def chemical_subset(df: pd.DataFrame) -> pd.DataFrame:
    """The original script's own rule, reproduced verbatim.

        chem_base = df_gtd[df_gtd['weaptype1_txt'].str.contains('Chemical',
                                                                na=False)]

    Deliberately not 'improved'. The point is what that rule returned.
    """
    sel = df["weaptype1_txt"].astype(str).str.contains("Chemical", na=False)
    return df[sel].reset_index(drop=True)


def key(df, year, country, nkill, nwound):
    """Composite key. The matrix carries no eventid, so this is the only
    join available — which is itself one of the findings."""
    return list(zip(
        df[year].astype("int64"),
        df[country].astype(str).str.strip().str.lower(),
        df[nkill].fillna(-1).astype("float64").astype("int64"),
        df[nwound].fillna(-1).astype("float64").astype("int64"),
    ))


def run_proof(gtd_path: Path, matrix_path: Path, strict: bool = True) -> dict:
    rel = load_release(gtd_path)
    chem = chemical_subset(rel)
    mat = pd.read_csv(matrix_path)
    res = {"claims": {}, "observations": {}}

    def claim(name, ok, detail):
        res["claims"][name] = {"holds": bool(ok), "detail": detail}
        mark = "PASS" if ok else "FAIL"
        print(f"  [{mark}] {name}: {detail}")
        if strict and not ok:
            raise ProofFailure(f"{name}: {detail}")

    print("\nCLAIM 0 — the release and the matrix are the expected size")
    claim("release_chemical_count",
          len(chem) == N_CHEM_IN_RELEASE,
          f"chemical rows in release = {len(chem)} "
          f"(expected {N_CHEM_IN_RELEASE})")
    claim("matrix_row_count",
          len(mat) == N_GTD_ROWS_IN_MATRIX + N_MANUAL_ROWS,
          f"matrix rows = {len(mat)} "
          f"(expected {N_GTD_ROWS_IN_MATRIX + N_MANUAL_ROWS})")

    print("\nCLAIM 1 — the matrix's first 190 rows are the release's first 190"
          " chemical rows, in file order")
    n = N_GTD_ROWS_IN_MATRIX
    a = key(mat.iloc[:n], "year", "country", "nkill", "nwound")
    b = key(chem.iloc[:n], "iyear", "country_txt", "nkill", "nwound")
    mism = [i for i, (x, y) in enumerate(zip(a, b)) if x != y]
    claim("ordered_sequence_equality",
          len(mism) == 0,
          f"{n} vs {n} on (year, country, nkill, nwound): "
          f"{len(mism)} mismatches")
    res["observations"]["first_mismatches"] = [
        {"index": i, "matrix": a[i], "release": b[i]} for i in mism[:5]
    ]

    print("\nCLAIM 2 — the cut point, and what was never read")
    last_in = chem.iloc[n - 1]
    first_out = chem.iloc[n]
    claim("cut_last_included",
          int(last_in.eventid) == CUT_LAST_INCLUDED_EVENTID,
          f"last row read = eventid {int(last_in.eventid)} "
          f"({int(last_in.iyear)}, {last_in.country_txt}), "
          f"absolute row {int(last_in._abs_row)}")
    claim("cut_absolute_row",
          int(last_in._abs_row) == CUT_ABSOLUTE_ROW,
          f"absolute row of the cut = {int(last_in._abs_row)} "
          f"(expected {CUT_ABSOLUTE_ROW})")
    claim("cut_first_dropped",
          int(first_out.eventid) == CUT_FIRST_DROPPED_EVENTID,
          f"first row never read = eventid {int(first_out.eventid)} "
          f"({int(first_out.iyear)}, {first_out.country_txt})")
    dropped = chem.iloc[n:]
    claim("never_read_count",
          len(dropped) == N_NEVER_READ,
          f"chemical rows never read = {len(dropped)} "
          f"(expected {N_NEVER_READ})")
    by_year = dropped.iyear.value_counts().sort_index()
    claim("never_read_all_2010_plus",
          int(by_year.index.min()) >= 2010,
          f"earliest year among them = {int(by_year.index.min())}")
    res["observations"]["never_read_by_year"] = {
        int(k): int(v) for k, v in by_year.items()}

    print("\nCLAIM 3 — the last thirteen matrix rows are not chemical rows "
          "of the release")
    tail = mat.iloc[n:]
    claim("manual_row_count",
          len(tail) == N_MANUAL_ROWS,
          f"trailing rows = {len(tail)} (expected {N_MANUAL_ROWS})")

    chem_keys = set(key(chem, "iyear", "country_txt", "nkill", "nwound"))
    tail_keys = key(tail, "year", "country", "nkill", "nwound")
    in_chem = [k for k in tail_keys if k in chem_keys]
    claim("manual_rows_absent_from_chemical_subset",
          len(in_chem) == 0,
          f"{len(in_chem)} of {len(tail)} resolve to a chemical row "
          f"(expected 0)")

    # Key-independent checks. These do not rely on the composite key and are
    # the ones that actually establish absence.
    gname_all = rel["gname"].astype(str)
    claim("no_syrian_state_force_anywhere",
          int(gname_all.str.contains("syrian arab", case=False,
                                     na=False).sum()) == 0,
          "rows naming a Syrian state force, any weapon type = "
          f"{int(gname_all.str.contains('syrian arab', case=False, na=False).sum())}"
          " (expected 0; the source applies a non-state criterion)")
    claim("no_1429_fatality_row",
          int((rel["nkill"] == 1429).sum()) == 0,
          f"rows with nkill == 1429 = {int((rel['nkill'] == 1429).sum())} "
          "(expected 0)")
    uk18 = chem[(chem.country_txt == "United Kingdom") & (chem.iyear == 2018)]
    claim("no_uk_2018_chemical_row",
          len(uk18) == 0,
          f"United Kingdom chemical rows in 2018 = {len(uk18)} (expected 0)")

    # The composite key cannot establish identity. Record why.
    rel_keys = set(key(rel, "iyear", "country_txt", "nkill", "nwound"))
    collide = [k for k in tail_keys if k in rel_keys]
    print(f"  [note] {len(collide)} of {len(tail)} collide with some "
          f"non-chemical row on the composite key")
    res["observations"]["composite_key_collisions"] = []
    if collide:
        rk = key(rel, "iyear", "country_txt", "nkill", "nwound")
        for ck in collide:
            hits = [i for i, x in enumerate(rk) if x == ck]
            wt = rel.iloc[hits]["weaptype1_txt"].value_counts().to_dict()
            print(f"         {ck} -> {len(hits)} rows, weapon types {wt}")
            res["observations"]["composite_key_collisions"].append(
                {"key": list(ck), "n_rows": len(hits),
                 "weapon_types": {str(a): int(b) for a, b in wt.items()}})
        print("         The matrix carries no eventid, so no key available "
              "to a reader can settle what these rows are.")
    res["observations"]["manual_rows"] = [
        {"year": int(r.year), "country": str(r.country),
         "gname": str(r.gname), "nkill": None if pd.isna(r.nkill)
         else float(r.nkill),
         "nwound": None if pd.isna(r.nwound) else float(r.nwound)}
        for r in tail.itertuples()
    ]

    print("\nCLAIM 4 — 1970-2009 is complete")
    # Count only the GTD-derived portion. Five of the thirteen hand-entered
    # rows are dated 2006-2007, so counting the whole matrix would silently
    # inflate this to 190 — the kind of mistake this script exists to catch.
    src_early = int((chem.iyear <= 2009).sum())
    mat_early = int((mat.iloc[:n].year <= 2009).sum())
    claim("early_window_complete",
          src_early == mat_early == N_CHEM_1970_2009,
          f"release {src_early} vs matrix's GTD portion {mat_early} "
          f"(expected {N_CHEM_1970_2009} each)")
    n_2010_in = int((mat.iloc[:n].year == 2010).sum())
    n_2010_src = int((chem.iyear == 2010).sum())
    claim("partial_2010",
          n_2010_in == 5 and n_2010_src == 8,
          f"2010: release has {n_2010_src} chemical rows, the matrix holds "
          f"the first {n_2010_in} of them; nothing but file position "
          f"separates the {n_2010_src - n_2010_in} that were dropped")

    print("\nOBSERVATIONS — recorded, not asserted")
    print("  The matrix carries no eventid. The composite key above is the "
          "only join available.")
    print("  The 2021 supplement is read by the original script but never "
          "appended to `frames`, so it contributed 0 rows.")
    print("  The riot-control screen in the original script tests "
          "weapsubtype1_txt, whose values on chemical rows are only "
          "{Poisoning, Explosive, null}. It removed 0 rows.")
    res["observations"]["matrix_has_eventid"] = (
        "eventid" in [c.lower() for c in mat.columns])
    return res


# --------------------------------------------------------------------------
# Fault injection. A suite that cannot be made to fail has not been shown to
# test anything — which is this script's own subject.
# --------------------------------------------------------------------------
def prove_mode(gtd_path: Path, matrix_path: Path) -> int:
    import tempfile

    rel = load_release(gtd_path)
    chem = chemical_subset(rel)
    mat = pd.read_csv(matrix_path)

    def attempt(label, mutate_matrix, expect_detect=True):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "mutant.csv"
            mutate_matrix(mat.copy()).to_csv(p, index=False)
            try:
                run_proof(gtd_path, p, strict=True)
                detected = False
            except ProofFailure:
                detected = True
            ok = detected == expect_detect
            verdict = ("killed" if detected else "survived")
            tag = "OK " if ok else "BAD"
            print(f"\n[{tag}] injection '{label}' -> {verdict} "
                  f"(expected {'killed' if expect_detect else 'survived'})")
            return ok

    print("=" * 72)
    print("FAULT INJECTION")
    print("=" * 72)
    print("Each mutant must be detected. A negative control must not be.")

    results = []

    # negative control: an untouched copy must pass
    results.append(attempt("negative control (unmodified)",
                           lambda d: d, expect_detect=False))

    # 1. truncate further
    results.append(attempt("drop the last GTD row (shifts the sequence)",
                           lambda d: d.drop(index=189).reset_index(drop=True)))

    # 2. perturb a casualty value inside the compared window
    def perturb(d):
        d.loc[42, "nkill"] = (d.loc[42, "nkill"] or 0) + 1
        return d
    results.append(attempt("perturb nkill on row 42", perturb))

    # 3. reorder — the claim is about order, so order must matter
    def shuffle(d):
        head = d.iloc[:190].iloc[::-1].reset_index(drop=True)
        return pd.concat([head, d.iloc[190:]], ignore_index=True)
    results.append(attempt("reverse the first 190 rows", shuffle))

    # 4. make a manual row resolvable — claim 3 must notice
    def launder(d):
        src = chem.iloc[0]
        d.loc[195, ["year", "country", "nkill", "nwound"]] = [
            int(src.iyear), str(src.country_txt),
            float(src.nkill if pd.notna(src.nkill) else 0),
            float(src.nwound if pd.notna(src.nwound) else 0)]
        return d
    results.append(attempt("rewrite a hand-entered row as a real one",
                           launder))

    # 5. add a row — counts must notice
    results.append(attempt("append a duplicate row",
                           lambda d: pd.concat([d, d.iloc[[0]]],
                                               ignore_index=True)))

    print("\n" + "=" * 72)
    killed = sum(results) - 1  # the negative control is not a kill
    total = len(results) - 1
    print(f"RESULT: {killed}/{total} injected faults detected, "
          f"negative control {'passed' if results[0] else 'FAILED'}")
    print("=" * 72)
    return 0 if all(results) else 4


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Prove the input truncation in the acciterror pipeline.")
    ap.add_argument("--gtd", required=True,
                    help="globalterrorismdb_0522dist.csv")
    ap.add_argument("--matrix", required=True,
                    help="the 203-row coded matrix")
    ap.add_argument("--prove", action="store_true",
                    help="run fault injection against this script itself")
    ap.add_argument("--json", default=None, help="write results as JSON")
    a = ap.parse_args()

    gtd, matrix = Path(a.gtd), Path(a.matrix)

    print("=" * 72)
    print("INPUTS")
    print("=" * 72)
    check_input(gtd, EXPECTED["gtd"], skip_hash=False)
    rec_m = check_input(matrix, EXPECTED["matrix"], skip_hash=a.prove)

    if a.prove:
        return prove_mode(gtd, matrix)

    print("\n" + "=" * 72)
    print("CLAIMS")
    print("=" * 72)
    try:
        res = run_proof(gtd, matrix, strict=True)
    except ProofFailure as exc:
        print(f"\nPROOF FAILED: {exc}", file=sys.stderr)
        return 3

    res["inputs"] = {"gtd": str(gtd), "matrix": rec_m}
    if a.json:
        Path(a.json).write_text(json.dumps(res, indent=2, sort_keys=True))
        print(f"\n-> {a.json}")

    print("\n" + "=" * 72)
    print("ALL CLAIMS HOLD")
    print("=" * 72)
    print("The published matrix was built from the first 190 chemical rows of")
    print("the release and thirteen rows that are not in it. 157 chemical")
    print("rows were never read. Every defect above is upstream of the coded")
    print("matrix, and the verification suite that passed 105 of 105 checks")
    print("reads nothing upstream of that matrix.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
