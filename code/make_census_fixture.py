#!/usr/bin/env python3
"""
make_census_fixture.py — constructed packages with known answers, so the
census instrument has a measured miss rate instead of an assurance.

WHY THIS EXISTS
---------------
Every other instrument in this project was run against cases whose answers
were known, and every one of them revealed a bug that way: the rule battery
against four defects found by other means, the derivation against a 30-row
mock, the truncation proof against five fault injections. The census was the
exception — the only instrument carrying a prevalence number and the only
one never calibrated — and it was wrong twice, both times in the direction
favouring the claim.

So: fourteen fabricated packages, ground truth published here, sensitivity
and specificity reported for every indicator and for the read detector.

GROUND TRUTH IS PER THE REGISTERED RULE, NOT PER THE CONSTRUCT
--------------------------------------------------------------
This distinction is the point of the exercise and is easy to get backwards.
`if (length(cluster) > 2) stop(...)` is argument validation, not an
assertion about an input — but the pre-registered rule for indicator B is a
count token within 200 characters of an assertion token, and that rule fires
here. Ground truth therefore says **B = true**. An indicator that failed
this case would be violating its own registration.

Cases where the construct and the rule come apart are marked
`construct_differs` and are the measure's known, registered blind spots.
They are reported, not fixed: fixing them after seeing the frame would be
exactly the post hoc tuning the pre-registration exists to prevent.

OUTPUT IS LABELLED FABRICATED, as the GTD fixture is. Every file carries
MOCK_NOT_REAL in its first line.

Usage:
  python3 make_census_fixture.py --out ../fixture/census
  python3 census_input_assertions.py --packages ../fixture/census \
                                     --out ../out/census/fixture_result
"""

import argparse
import json
import re
import sys
from pathlib import Path

MARK = "MOCK_NOT_REAL — fabricated fixture, not a real replication package"

# (name, filename, body, {A,B,C,reads}, note, construct_differs)
CASES = [
    ("01_clean_negative", "analysis.R", f"""# {MARK}
df <- read.csv("input/raw.csv")
m  <- lm(y ~ x, data = df)
summary(m)
""", dict(A=False, B=False, C=False, reads=True),
     "reads a file, asserts nothing — the modal package", False),

    ("02_checksum_md5", "load.R", f"""# {MARK}
library(tools)
stopifnot(md5sum("input/raw.csv") == "9f86d081884c7d65")
df <- read.csv("input/raw.csv")
""", dict(A=True, B=False, C=False, reads=True),
     # GROUND TRUTH CORRECTED 2026-11-21. First written as B=True on the
     # reasoning that a `stopifnot` is present. Indicator B requires a
     # COUNT token within 200 characters of an assertion token, and
     # `md5sum` is not a count. The instrument was right and the expected
     # value was wrong. Recorded here because the point of a fixture is
     # that a disagreement is resolved on the merits and the resolution is
     # written down, not that the instrument is adjusted until it agrees.
     "checksum of an input, with no count anywhere — A only", False),

    ("03_checksum_python", "prep.py", f"""# {MARK}
import hashlib, pandas as pd
h = hashlib.sha256(open("raw.csv", "rb").read()).hexdigest()
df = pd.read_csv("raw.csv")
""", dict(A=True, B=False, C=False, reads=True),
     "checksum only, no count assertion", False),

    ("04_count_after_read", "load.R", f"""# {MARK}
df <- read.csv("input/raw.csv")
stopifnot(nrow(df) == 209706)
""", dict(A=False, B=True, C=False, reads=True),
     "the construct: a count asserted on a file as read", False),

    ("05_count_printed_only", "desc.R", f"""# {MARK}
df <- read.csv("input/raw.csv")
cat("rows:", nrow(df), "\\n")
print(nrow(df))
""", dict(A=False, B=False, C=False, reads=True),
     "printing a count is not asserting one — amendment 1(b)", False),

    ("06_merge_asserted", "join.R", f"""# {MARK}
a <- read.csv("a.csv"); b <- read.csv("b.csv")
m <- merge(a, b, by = "id")
stopifnot(nrow(m) == nrow(a))
""", dict(A=False, B=True, C=True, reads=True),
     "identifier carried through a join, result asserted", False),

    ("07_merge_unasserted", "join2.R", f"""# {MARK}
a <- read.csv("a.csv"); b <- read.csv("b.csv")
m <- merge(a, b, by = "id")
write.csv(m, "out.csv")
""", dict(A=False, B=False, C=False, reads=True),
     "a join with no assertion is not a check", False),

    ("08_string_join", "report.R", f"""# {MARK}
LOG <- c("a", "b")
writeLines(paste(LOG, collapse = "\\n"), "log.txt")
df <- read.csv("in.csv")
""", dict(A=False, B=False, C=False, reads=True),
     "the amendment 1(a) case: a string join is not a data join", False),

    ("09_arg_validation", "fun.R", f"""# {MARK}
f <- function(cluster, dat) {{
  if (length(cluster) > 2) stop("max 2 clusters")
  dat
}}
d <- read.csv("in.csv")
""", dict(A=False, B=True, C=False, reads=True),
     "argument validation, NOT an input assertion — the rule fires anyway",
     True),

    ("10_stata_count", "clean.do", f"""* {MARK}
use "raw.dta", clear
assert _N == 1203
""", dict(A=False, B=True, C=False, reads=True),
     "Stata count assertion on a file as read", False),

    ("11_stata_isid", "clean2.do", f"""* {MARK}
use "raw.dta", clear
isid countryyear
duplicates report countryyear
""", dict(A=False, B=False, C=False, reads=True),
     "isid IS the C construct and no indicator matches it — "
     "a registered blind spot", True),

    ("12_all_equal_bare", "prep.R", f"""# {MARK}
w_ids <- readRDS("ids.rds")
idx <- read.csv("idx.csv")
all.equal(w_ids, idx$w_id)  # Check conformity
""", dict(A=False, B=False, C=False, reads=True),
     "a bare all.equal returns a value and does not stop — excluded by "
     "amendment 1(b), correctly, and it is a real idiom found in the frame",
     True),

    ("13_commented_out", "old.R", f"""# {MARK}
# stopifnot(nrow(df) == 100)   # disabled during revision
df <- read.csv("in.csv")
""", dict(A=False, B=True, C=False, reads=True),
     "a commented-out assertion counts, by registered decision", True),

    ("14_reads_rds_and_spatial", "geo.R", f"""# {MARK}
pts <- readRDS("points.rds")
shp <- st_read("boundaries.shp")
g   <- read_rds("graph.rds")
""", dict(A=False, B=False, C=False, reads=True),
     "reads nothing the first read detector could see — the case that "
     "produced the retracted claim", False),

    ("15_no_read_at_all", "sim.R", f"""# {MARK}
set.seed(1)
x <- rnorm(1000)
hist(x)
""", dict(A=False, B=False, C=False, reads=False),
     "a package that reads nothing — the read detector must say so", False),
]

READ_PATTERNS = (
    r"read\.csv|read_csv|read\.dta|read_dta|fread|read\.table|readRDS|"
    r"read_rds|load\(|read_excel|readxl|haven::|rio::import|use\s+.*\.dta|"
    r"import delimited|insheet|pd\.read_|np\.load|read\.delim|st_read|readOGR"
)


def build(out: Path) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    truth = {}
    for name, fn, body, gt, note, differs in CASES:
        d = out / name
        d.mkdir(exist_ok=True)
        (d / fn).write_text(body, encoding="utf-8")
        truth[name] = {"expected": gt, "file": fn, "note": note,
                       "construct_differs_from_rule": differs}
    (out / "GROUND_TRUTH.json").write_text(json.dumps(truth, indent=2))
    (out / "README.md").write_text(
        "# Census fixture — fabricated\n\n"
        f"**{MARK}.** Fifteen constructed packages with published expected\n"
        "codes, used to measure the census instrument's sensitivity and\n"
        "specificity. Ground truth is stated **per the pre-registered rule**,\n"
        "not per the construct; cases where the two differ are flagged\n"
        "`construct_differs_from_rule` and are the measure's registered\n"
        "blind spots.\n\nSee `GROUND_TRUTH.json`.\n")
    return truth


def score(truth: dict, out: Path) -> int:
    sys.path.insert(0, str(Path(__file__).parent))
    from census_input_assertions import classify_text   # noqa: E402

    print("=" * 76)
    print("CENSUS FIXTURE — measured sensitivity and specificity")
    print("=" * 76)
    tab = {k: {"tp": 0, "fp": 0, "tn": 0, "fn": 0} for k in ("A", "B", "C")}
    rd = {"tp": 0, "fp": 0, "tn": 0, "fn": 0}
    bad = []

    print(f"  {'case':28s} {'A':>5} {'B':>5} {'C':>5} {'read':>6}")
    for name, meta in truth.items():
        d = out / name
        text = (d / meta["file"]).read_text(encoding="utf-8")
        got = {k: bool(v) for k, v in classify_text(text).items()}
        got_rd = bool(re.search(READ_PATTERNS, text, re.I))
        exp = meta["expected"]
        cells = []
        for k in ("A", "B", "C"):
            ok = got[k] == exp[k]
            cells.append(("ok" if ok else "MISS") if exp[k] else
                         ("ok" if ok else "FALSE+"))
            key = ("tp" if got[k] and exp[k] else "fn" if exp[k] else
                   "fp" if got[k] else "tn")
            tab[k][key] += 1
            if not ok:
                bad.append((name, k, exp[k], got[k]))
        okr = got_rd == exp["reads"]
        key = ("tp" if got_rd and exp["reads"] else
               "fn" if exp["reads"] else "fp" if got_rd else "tn")
        rd[key] += 1
        if not okr:
            bad.append((name, "read", exp["reads"], got_rd))
        flag = " *" if meta["construct_differs_from_rule"] else ""
        print(f"  {name:28s} {cells[0]:>5} {cells[1]:>5} {cells[2]:>5} "
              f"{('ok' if okr else 'MISS'):>6}{flag}")

    print("\n  * ground truth differs from the construct; a registered "
          "blind spot, not an error")
    print("\n" + "-" * 76)
    print(f"  {'detector':12s} {'TP':>4} {'FP':>4} {'TN':>4} {'FN':>4} "
          f"{'sens':>7} {'spec':>7}")
    res = {}
    for k, t in list(tab.items()) + [("read", rd)]:
        se = t["tp"] / (t["tp"] + t["fn"]) if (t["tp"] + t["fn"]) else None
        sp = t["tn"] / (t["tn"] + t["fp"]) if (t["tn"] + t["fp"]) else None
        print(f"  {k:12s} {t['tp']:>4} {t['fp']:>4} {t['tn']:>4} "
              f"{t['fn']:>4} "
              f"{('n/a' if se is None else f'{se:.3f}'):>7} "
              f"{('n/a' if sp is None else f'{sp:.3f}'):>7}")
        res[k] = {**t, "sensitivity": se, "specificity": sp}

    print("\n" + "=" * 76)
    if bad:
        print(f"  {len(bad)} DISAGREEMENT(S) with ground truth:")
        for nm, k, e, g in bad:
            print(f"    {nm}  {k}: expected {e}, got {g}")
        print("\n  A disagreement is either an instrument defect or a wrong")
        print("  ground truth. Resolve it before the frame is re-scanned,")
        print("  and record which it was.")
    else:
        print("  No disagreements. Every indicator and the read detector")
        print("  reproduce the published ground truth on all 15 cases.")
    print("=" * 76)

    (out / "FIXTURE_RESULT.json").write_text(
        json.dumps({"detectors": res,
                    "disagreements": [{"case": n, "detector": k,
                                       "expected": e, "got": g}
                                      for n, k, e, g in bad]}, indent=2))
    print(f"\n-> {out/'FIXTURE_RESULT.json'}")
    return 0 if not bad else 4


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="../fixture/census")
    a = ap.parse_args()
    out = Path(a.out)
    truth = build(out)
    print(f"built {len(truth)} fabricated packages in {out}\n")
    return score(truth, out)


if __name__ == "__main__":
    sys.exit(main())
