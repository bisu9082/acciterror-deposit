#!/usr/bin/env python3
"""census_descriptives.py — the post hoc descriptives, with a producer.

WHY THIS EXISTS
---------------
Section 6 and section 7 of CENSUS_RESULT.md report descriptives that were
computed by ad hoc greps at the shell and typed into the document: 40 / 7 /
33, the file-level 29 / 12 / 3, the median package size, and the
concentration of files in the two largest packages. No script produced them
and no check could verify them, so the manuscript's figure checker could
only compare the document's prose to the manuscript's prose and had to
label those figures `transcribed` rather than `recomputed`.

A paper whose census headline is that 0 of 40 deposits assert anything
about an input cannot carry producer-less figures of its own. E2 made
depositing this script a condition on section 7 being final.

These are DESCRIPTIVES, not the pre-registered measure. They were specified
after the draw and are labelled as such wherever they appear. Every pattern
used here comes from a single existing definition and none is new:

  SCRIPT_EXT, OWN_ARTIFACTS, ASSERT_TOK, COUNT_TOK, VENDOR_MARK,
  iter_scripts, vendored_files   from census_input_assertions.py
                                 (the pre-registered instrument)
  READ_PATTERNS                  from make_census_fixture.py
                                 (the broader read detector, defined once
                                 there and reused rather than redefined)

Usage:
  python3 census_descriptives.py                 write out/census/result/
  python3 census_descriptives.py --check         exit 1 if the written
                                                 file disagrees with a
                                                 fresh computation
  python3 census_descriptives.py --selftest      run against known answers
"""

import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from census_input_assertions import (  # noqa: E402
    ASSERT_TOK, COUNT_TOK, WINDOW_B, iter_scripts, vendored_files,
)
from make_census_fixture import READ_PATTERNS  # noqa: E402

PKGS = HERE.parent / "out" / "census" / "packages"
OUT = HERE.parent / "out" / "census" / "result" / "census_descriptives.json"

# The three individual assertion constructs, reported at file level. These
# are the alternatives inside ASSERT_TOK, named separately so the document
# can say which construct carries the count. They are not a new pattern:
# each is a literal from ASSERT_TOK.
CONSTRUCTS = {
    "stopifnot": r"stopifnot",
    "stop(": r"\bstop\s*\(",
    "assert": r"\bassert\b",
}


def describe_text(text: str) -> dict:
    """Per-file indicators. Returns booleans only; counting is the caller's
    job, so a change to how packages are aggregated cannot silently change
    what a file is taken to contain."""
    reads = bool(re.search(READ_PATTERNS, text, re.I))
    asserts = bool(re.search(ASSERT_TOK, text, re.I))
    count_near_read = False
    if reads and re.search(COUNT_TOK, text, re.I):
        for m in re.finditer(READ_PATTERNS, text, re.I):
            window = text[max(0, m.start() - WINDOW_B):m.start() + WINDOW_B]
            if re.search(ASSERT_TOK, window, re.I) and \
               re.search(COUNT_TOK, window, re.I):
                count_near_read = True
                break
    return {
        "reads": reads,
        "asserts": asserts,
        "count_near_read": count_near_read,
        "constructs": {k: bool(re.search(v, text, re.I))
                       for k, v in CONSTRUCTS.items()},
    }


def compute(pkgs: Path) -> dict:
    packages = sorted(p for p in pkgs.iterdir() if p.is_dir())
    per_pkg = []
    file_level = {"total": 0, "reads": 0, "asserts": 0,
                  **{k: 0 for k in CONSTRUCTS}}
    for p in packages:
        # iter_scripts yields (relative_name, text) and has already decoded
        # and filtered. Re-opening the path here would reintroduce the
        # archive-expansion and own-artifact rules by hand, so the text it
        # supplies is used as given.
        files = list(iter_scripts(p))
        agg = {"package": p.name, "n_files": len(files),
               "reads": False, "asserts": False, "count_near_read": False,
               "constructs": {k: False for k in CONSTRUCTS}}
        for _name, text in files:
            d = describe_text(text)
            file_level["total"] += 1
            file_level["reads"] += d["reads"]
            file_level["asserts"] += d["asserts"]
            for k in CONSTRUCTS:
                file_level[k] += d["constructs"][k]
            for key in ("reads", "asserts", "count_near_read"):
                agg[key] = agg[key] or d[key]
            for k in CONSTRUCTS:
                agg["constructs"][k] = agg["constructs"][k] or d["constructs"][k]
        agg["n_vendored"] = len(vendored_files(p))
        per_pkg.append(agg)

    n = len(per_pkg)
    sizes = sorted(r["n_files"] for r in per_pkg)
    median = (sizes[n // 2] if n % 2 else
              (sizes[n // 2 - 1] + sizes[n // 2]) / 2)
    reads = sum(r["reads"] for r in per_pkg)
    asserts = sum(r["asserts"] for r in per_pkg)
    cnr = sum(r["count_near_read"] for r in per_pkg)
    neither = sum(1 for r in per_pkg if r["reads"] and not r["asserts"])

    two_largest = sorted(per_pkg, key=lambda r: -r["n_files"])[:2]
    total_files = file_level["total"]
    conc = sum(r["n_files"] for r in two_largest)

    return {
        "label": "POST HOC DESCRIPTIVES — specified after the draw, not "
                 "part of the pre-registered measure",
        "n_packages": n,
        "n_script_files": total_files,
        "median_files_per_package": median,
        "package_level": {
            "read a file from disk": reads,
            "contain any pre-registered assertion token": asserts,
            "assert a count within 200 characters of a read": cnr,
            "read a file and contain no assertion token": neither,
        },
        "file_level": {k: file_level[k] for k in
                       ("total", "reads", "asserts", *CONSTRUCTS)},
        "concentration": {
            "two_largest": [r["package"] for r in two_largest],
            "two_largest_files": [r["n_files"] for r in two_largest],
            "files_in_two_largest": conc,
            "share_of_files": round(100 * conc / total_files, 1),
        },
        "per_package": per_pkg,
    }


FIXTURE = {
    # (filename, text) -> expected describe_text indicators.
    "reads and asserts a count near the read": (
        "a.R",
        'df <- read.csv("in.csv")\nstopifnot(nrow(df) == 301)\n',
        {"reads": True, "asserts": True, "count_near_read": True},
    ),
    "reads, asserts, but the assertion is far from the read": (
        "b.R",
        'df <- read.csv("in.csv")\n' + "# pad\n" * 60 +
        "stopifnot(nrow(df) == 301)\n",
        {"reads": True, "asserts": True, "count_near_read": False},
    ),
    "reads, no assertion construct at all": (
        "c.R",
        'df <- read.csv("in.csv")\nmessage(nrow(df))\n',
        {"reads": True, "asserts": False, "count_near_read": False},
    ),
    "asserts but never reads": (
        "d.R",
        "stopifnot(length(x) == 3)\n",
        {"reads": False, "asserts": True, "count_near_read": False},
    ),
    "readRDS counts as a read": (
        "e.R",
        'x <- readRDS("x.rds")\nstopifnot(length(x) == 1)\n',
        {"reads": True, "asserts": True, "count_near_read": True},
    ),
    "a count printed near a read is not an assertion": (
        "f.py",
        'df = pd.read_csv("in.csv")\nprint(f"N = {len(df)}")\n',
        {"reads": True, "asserts": False, "count_near_read": False},
    ),
}


def selftest() -> int:
    print("  census_descriptives self-test")
    bad = 0
    for name, (_fn, text, want) in FIXTURE.items():
        got = describe_text(text)
        for k, v in want.items():
            ok = got[k] == v
            if not ok:
                bad += 1
            print(f"    [{'PASS' if ok else 'FAIL'}] {name}: {k}="
                  f"{got[k]}, expected {v}")
    print(f"  {'OK' if not bad else 'FAILED'}: {bad} wrong")
    return 1 if bad else 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--packages", default=str(PKGS))
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if selftest():
        print("FATAL: the self-test fails, so no number below is trusted",
              file=sys.stderr)
        return 1
    pkgs = Path(a.packages)
    if not pkgs.exists():
        print(f"FATAL: no corpus at {pkgs}", file=sys.stderr)
        return 2
    d = compute(pkgs)
    out = Path(a.out)

    if a.check:
        if not out.exists():
            print(f"FAIL: {out.name} has never been written", file=sys.stderr)
            return 1
        old = json.loads(out.read_text())
        drop = ("per_package",)
        same = {k: v for k, v in d.items() if k not in drop} == \
               {k: v for k, v in old.items() if k not in drop}
        print(f"{'OK' if same else 'FAIL'}: written file "
              f"{'agrees with' if same else 'DISAGREES with'} a fresh "
              f"computation")
        return 0 if same else 1

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(d, indent=2), encoding="utf-8")
    pl, fl, c = d["package_level"], d["file_level"], d["concentration"]
    print(f"  packages {d['n_packages']}, script files {d['n_script_files']}, "
          f"median {d['median_files_per_package']} per package")
    print("  package level, of %d:" % d["n_packages"])
    for k, v in pl.items():
        print(f"    {v:>4}  {k}")
    print(f"  file level, of {fl['total']}: " +
          ", ".join(f"{k} {fl[k]}" for k in CONSTRUCTS))
    print(f"  concentration: {c['two_largest_files']} = "
          f"{c['files_in_two_largest']} / {d['n_script_files']} = "
          f"{c['share_of_files']}%")
    print(f"  wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
