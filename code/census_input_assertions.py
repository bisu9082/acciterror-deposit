#!/usr/bin/env python3
"""
census_input_assertions.py — do deposited replication packages assert
anything about their own inputs?

ONE FACT PER PACKAGE, grep-level, no judgment:

  A  a checksum of an input is computed
  B  an expected count is asserted against a literal
  C  a source identifier is carried through a join and the result asserted
  UNION = A or B or C

The patterns, the decision rules and the frame are fixed in
../CENSUS_PREREGISTRATION.md, written before any package was drawn. This
script implements that document verbatim. If the two disagree, the
pre-registration is correct and this is a bug.

DESIGN NOTES, because they are the point
----------------------------------------
* Packages are the unit, not files. Any matching file makes the package
  positive.
* Matches inside comments COUNT. Excluding them would need parsing and would
  be a judgment.
* No manual review. The output is the result.
* Every matched line is written out, so a reader can audit the classifier
  and recompute with different patterns rather than trusting this one.
* Unavailable packages are reported, never silently replaced.

This file contains the sentinel CENSUS_CLASSIFIER_SELF_EXCLUDE so that it
is skipped when it appears inside a scanned tree.

USAGE
-----
  # 1. self-test the classifier against known cases
  python3 census_input_assertions.py --selftest

  # 2. scan a directory of already-downloaded packages
  #    (one subdirectory or archive per package)
  python3 census_input_assertions.py --packages ./downloaded --out ./census

Downloading is deliberately NOT part of this script. Fetch the packages with
whatever the repository provides, keep one directory or archive per package
named by its persistent identifier, then point this at them. Separating the
fetch from the classification keeps the classification re-runnable by anyone
who has the packages, including a reader who fetches them years later.
"""

import argparse
import json
import re
import sys
import tarfile
import zipfile
from pathlib import Path

SCRIPT_EXT = {".r", ".rmd", ".py", ".ipynb", ".do", ".ado", ".m", ".jl",
              ".sas", ".sh", ".bash", ".sql", ".f", ".f90", ".cpp"}

# Files this tooling writes into the package directories. They are not
# corpus and must never enter a denominator. An ad hoc `find | wc -l`
# counted the 40 MANIFEST files as scanned files and produced a published
# denominator of 366 against the deposited 326 — the instrument counting
# its own bookkeeping as data.
OWN_ARTIFACTS = {"MANIFEST.sha256.json"}
ARCHIVE_EXT = {".zip", ".tar", ".gz", ".tgz"}

# A sentinel so this file excludes itself from scans. A file that DEFINES
# the patterns will match them; that is not a finding about anyone's
# replication package.
SELF_EXCLUDE = "CENSUS" + "_CLASSIFIER_SELF_EXCLUDE"

# ---- patterns, as amended 2026-11-21 (see pre-registration amendment 1) ---
A_CHECKSUM = re.compile(
    r"md5sum|sha1sum|sha256sum|hashlib|digest::digest|tools::md5sum|"
    r"openssl::|checksum|hash_file|Get-FileHash", re.I)

COUNT_TOK = r"nrow|ncol|len\(|length\(|_N\b|count\(|shape\[0\]"

# AMENDED. The original ASSERT_TOK included `if .*!=` and `==\s*[0-9]{2,}`,
# which match any two-digit comparison anywhere in a file and fired on a
# bare `say(f"N = {len(r)}")`. Printing a count is not asserting one. Only
# explicit assertion constructs now count.
ASSERT_TOK = r"\bassert\b|stopifnot|\bstop\s*\(|\braise\b|\bexit\s*\("

# AMENDED, twice. The original JOIN_TOK was a bare `join`, which matched
# the string method `"\n".join(LOG)` and made every script that writes a
# log file look like it performs a keyed merge. The first fix excluded any
# `join`/`merge` preceded by a dot — which also excluded `df.merge(src,
# on=...)`, the standard pandas idiom, i.e. a real data merge. Both errors
# were caught by running the classifier against cases whose answers were
# known.
#
# The discriminator is not "preceded by a dot". It is that `.join()` has a
# common string-method homonym and `merge()` does not. So: `merge(` matches
# with or without a receiver; bare `join(` is dropped entirely and only the
# named data-join forms are kept. Dropping bare `.join(` loses the pandas
# `df.join(other)` idiom, which under-counts C. That is the conservative
# direction — it can only make the reported prevalence of input assertions
# lower, never higher — and it is recorded rather than tuned away.
JOIN_TOK = (r"\bmerge\s*\(|left_join|inner_join|full_join|right_join|"
            r"outer_join|\bm:1\b|\b1:1\b")

WINDOW_B = 200
WINDOW_C = 400


def _near(text, pat1, pat2, window):
    """All positions of pat1 that have a pat2 within `window`, AND all
    positions of pat2 that have a pat1 within `window`.

    The first version paired each pat1 with the first pat2 in range and
    broke, so for a file with several assertions only one assertion line
    per count token entered the record. `stopifnot(L == 1)` — quoted in the
    write-up as a headline positive — was therefore still absent from the
    deposit even after the caps were removed and both sides of the pair
    were being recorded. The fix is not to pair at all: record every token
    on either side that has a partner in range.

    Returns (counts_with_partner, asserts_with_partner).
    """
    p1 = [m.start() for m in re.finditer(pat1, text, re.I)]
    p2 = [m.start() for m in re.finditer(pat2, text, re.I)]
    if not p1 or not p2:
        return [], []
    left = [a for a in p1 if any(abs(a - b) <= window for b in p2)]
    right = [b for b in p2 if any(abs(a - b) <= window for a in p1)]
    return left, right


def line_of(text, pos):
    start = text.rfind("\n", 0, pos) + 1
    end = text.find("\n", pos)
    return text[start:end if end != -1 else len(text)].strip()[:200]


def classify_text(text: str) -> dict:
    out = {"A": [], "B": [], "C": []}
    for m in A_CHECKSUM.finditer(text):
        out["A"].append(line_of(text, m.start()))
    # Record BOTH lines of the pair. The first version recorded only the
    # position of the count/join token, so `stopifnot(L == 1)` — quoted in
    # the write-up as a headline positive — was absent from the deposit it
    # was quoted from, and `L <- length(beta)` stood in its place. A
    # deposit that cannot be grepped for a line the paper quotes is the
    # defect this project is about.
    lo, ro = _near(text, COUNT_TOK, ASSERT_TOK, WINDOW_B)
    for pos in lo + ro:
        out["B"].append(line_of(text, pos))
    lo, ro = _near(text, JOIN_TOK, ASSERT_TOK, WINDOW_C)
    for pos in lo + ro:
        out["C"].append(line_of(text, pos))
    # The pre-registration promises that "every matched line is written to
    # the per-package record so a reader can audit the classifier". The
    # first version capped the record at 10 lines per indicator per file
    # and then at 3 per package, so it deposited 38 of 51 stopifnot
    # occurrences and a line quoted in the write-up could not be found in
    # the deposit it was supposedly quoted from. A deposit that silently
    # truncates is the paper's own subject. No caps.
    # Within-file duplicates are deduped; this is disclosed because the
    # code comment below says "no caps" and dedup is not a cap but is also
    # not nothing.
    for k in out:
        seen, uniq = set(), []
        for ln in out[k]:
            if ln not in seen:
                seen.add(ln); uniq.append(ln)
        out[k] = uniq
    return out


def iter_scripts(root: Path):
    """Yield (relative_name, text) for every scannable file, expanding
    archives one level as the pre-registration specifies."""
    def read(p: Path):
        try:
            return p.read_text(encoding="utf-8", errors="replace")
        except Exception:
            return None

    def excluded(t):
        return SELF_EXCLUDE in t

    if root.is_file():
        items = [root]
    else:
        items = sorted(p for p in root.rglob("*") if p.is_file())

    for p in items:
        if p.name in OWN_ARTIFACTS:
            continue
        sfx = p.suffix.lower()
        if sfx in SCRIPT_EXT:
            t = read(p)
            if t is not None and not excluded(t):
                yield str(p.relative_to(root) if root.is_dir() else p.name), t
        elif sfx in ARCHIVE_EXT or p.name.lower().endswith(".tar.gz"):
            try:
                if zipfile.is_zipfile(p):
                    with zipfile.ZipFile(p) as z:
                        for n in z.namelist():
                            if Path(n).suffix.lower() in SCRIPT_EXT:
                                try:
                                    yield f"{p.name}!{n}", z.read(n).decode(
                                        "utf-8", "replace")
                                except Exception:
                                    continue
                elif tarfile.is_tarfile(p):
                    with tarfile.open(p) as t_:
                        for mem in t_.getmembers():
                            if (mem.isfile() and
                                    Path(mem.name).suffix.lower() in SCRIPT_EXT):
                                f = t_.extractfile(mem)
                                if f:
                                    yield f"{p.name}!{mem.name}", f.read().decode(
                                        "utf-8", "replace")
            except Exception:
                continue


def scan_package(path: Path) -> dict:
    rec = {"package": path.name, "files_scanned": 0,
           "A": False, "B": False, "C": False, "union": False,
           "matches": {"A": [], "B": [], "C": []}}
    for name, text in iter_scripts(path):
        rec["files_scanned"] += 1
        c = classify_text(text)
        for k in ("A", "B", "C"):
            if c[k]:
                rec[k] = True
                for ln in c[k]:
                    rec["matches"][k].append({"file": name, "line": ln})
    rec["union"] = rec["A"] or rec["B"] or rec["C"]
    rec["eligible"] = rec["files_scanned"] > 0
    return rec


# Third-party code vendored into a package is not the depositor's
# verification practice. Detected by the convention these distributions use
# in their first lines, so the rule is mechanical and auditable.
VENDOR_MARK = re.compile(r"^\s*\*!\s*version\s+[\d.]+", re.M)


def vendored_files(path: Path) -> list:
    out = []
    for name, text in iter_scripts(path):
        if VENDOR_MARK.search(text[:400]):
            m = VENDOR_MARK.search(text[:400])
            out.append({"file": name,
                        "banner": text[m.start():m.start() + 70].strip(),
                        "lines": text.count("\n") + 1})
    return out


# ---------------------------------------------------------------- selftest
SELFTEST = [
    ("no assertion at all",
     "df = pd.read_csv('input.csv')\nx = df.nkill.mean()\nprint(x)\n",
     {"A": False, "B": False, "C": False}),
    ("checksum present",
     "import hashlib\nh = hashlib.sha256(open(f,'rb').read()).hexdigest()\n",
     {"A": True, "B": False, "C": False}),
    ("count asserted",
     "df = read.csv('in.csv')\nstopifnot(nrow(df) == 209706)\n",
     {"A": False, "B": True, "C": False}),
    ("count computed but not asserted",
     "n <- nrow(df)\ncat('rows:', n, '\\n')\n",
     {"A": False, "B": False, "C": False}),
    ("join with assertion",
     "m <- merge(a, b, by='eventid')\nstopifnot(nrow(m) == nrow(a))\n",
     {"A": False, "B": True, "C": True}),
    ("join without assertion",
     "m <- merge(a, b, by='eventid')\nwrite.csv(m, 'out.csv')\n",
     {"A": False, "B": False, "C": False}),
    ("stata count assertion",
     "use data.dta, clear\nassert _N == 1203\n",
     {"A": False, "B": True, "C": False}),
    ("match inside a comment still counts",
     "# stopifnot(nrow(df) == 100) -- disabled for now\n",
     {"A": False, "B": True, "C": False}),
    # the two amendments, pinned
    ("string .join() is not a data join",
     "LOG = ['a','b']\nopen('out.txt','w').write('\\n'.join(LOG))\n"
     "assert len(LOG) == 2\n",
     {"A": False, "B": True, "C": False}),
    ("printing a count is not asserting one",
     "say(f'N = {len(r)}')\nprint(nrow(df))\n",
     {"A": False, "B": False, "C": False}),
    ("real keyed merge with assertion still counts",
     "m = df.merge(src, on='eventid')\nassert len(m) == len(df)\n",
     {"A": False, "B": True, "C": True}),
]


def selftest() -> int:
    print("=" * 70)
    print("CLASSIFIER SELF-TEST")
    print("=" * 70)
    ok = True
    for label, text, want in SELFTEST:
        got = classify_text(text)
        got_b = {k: bool(got[k]) for k in ("A", "B", "C")}
        good = got_b == want
        ok &= good
        print(f"  [{'PASS' if good else 'FAIL'}] {label}")
        if not good:
            print(f"         want {want}")
            print(f"         got  {got_b}")
    print("=" * 70)
    print("The last case is intentional: a commented-out assertion counts.")
    print("Excluding comments would require parsing and would be a judgment,")
    print("so the pre-registration counts it and this test pins that choice.")
    return 0 if ok else 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--packages", help="directory of package dirs/archives")
    ap.add_argument("--out", default="../out/census")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()

    if a.selftest:
        return selftest()
    if not a.packages:
        print("FATAL: --packages or --selftest required", file=sys.stderr)
        return 2
    if selftest() != 0:
        print("FATAL: classifier self-test failed; not scanning",
              file=sys.stderr)
        return 3

    root = Path(a.packages)
    pkgs = sorted(p for p in root.iterdir())
    if not pkgs:
        print(f"FATAL: nothing in {root}", file=sys.stderr)
        return 2

    recs = []
    for p in pkgs:
        r = scan_package(p)
        r["vendored"] = vendored_files(p)
        recs.append(r)
    elig = [r for r in recs if r["eligible"]]
    inelig = [r for r in recs if not r["eligible"]]

    n = len(elig)
    res = {k: sum(r[k] for r in elig) for k in ("A", "B", "C", "union")}

    print("\n" + "=" * 70)
    print("CENSUS RESULT")
    print("=" * 70)
    nfiles = sum(r["files_scanned"] for r in recs)
    nvend = sum(len(r["vendored"]) for r in recs)
    vlines = sum(v["lines"] for r in recs for v in r["vendored"])
    print(f"  packages supplied        {len(recs)}")
    print(f"  eligible (≥1 script)     {n}")
    print(f"  ineligible (data only)   {len(inelig)}")
    print(f"  SCRIPT FILES SCANNED     {nfiles}   "
          f"(the only denominator; instrument artifacts excluded)")
    print(f"  of which vendored        {nvend} files, {vlines:,} lines, "
          f"in {sum(1 for r in recs if r['vendored'])} package(s)")
    if n:
        print()
        for k, lbl in (("A", "checksum of an input"),
                       ("B", "expected count asserted"),
                       ("C", "identifier carried through a join")):
            print(f"  {lbl:36s} {res[k]:>3} / {n}  ({res[k]/n:.0%})")
        print(f"  {'UNION — any input assertion':36s} "
              f"{res['union']:>3} / {n}  ({res['union']/n:.0%})")
        u = res["union"] / n
        band = ("≥50%: counts AGAINST the paper's expectation" if u >= .5
                else "20-50%: mixed" if u >= .2
                else "<20%: consistent with the paper's expectation")
        print(f"\n  pre-registered band: {band}")

    od = Path(a.out); od.mkdir(parents=True, exist_ok=True)
    (od / "census_records.json").write_text(
        json.dumps({"n_supplied": len(recs), "n_eligible": n,
                    "n_script_files": nfiles,
                    "n_vendored_files": nvend, "n_vendored_lines": vlines,
                    "counts": res, "records": recs}, indent=2))
    print(f"\n-> {od/'census_records.json'}")
    print("  every matched line is in that file; a reader can audit the")
    print("  classifier and recompute with different patterns.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
