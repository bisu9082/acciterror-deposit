#!/usr/bin/env python3
"""
verify_rebuild.py — assertions that fail the build.

WHY THIS EXISTS, STATED PLAINLY
--------------------------------
In the review round of 2026-11-21 the apparatus caught **zero** errors.
Six factual errors in the census write-up, a deviation from the registered
sampler, a registered archive rule that never executed, a post-draw change
to the instrument recorded in the wrong document, and a quoted line absent
from the deposit — every one was found by a panel reading the files, and
none by anything that runs.

An error log in which recent entries were all found by someone else is not
evidence of rigour. It is a transcript of supervision. The way back is for
the next finding to come from a check that existed before the error.

So: these are the checks. They encode what the audits found, they run in
seconds, and they exit non-zero.

  exit 0  every check passes
  exit 1  a check failed
  exit 2  the tree is not where this expects it

CHECKS
------
  C1  no reported rate is published without an interval
  C2  every post-draw change to a registered instrument is in an amendment
  C3  every quoted matched line is findable in the deposit
  C4  the denominator is the instrument's, not an ad hoc count
  C5  superseded figures do not survive anywhere in the tree
  C6  the classifier self-test passes before any published number is trusted
  C7  registered provisions that never executed are disclosed
  C8  DIGESTS.sha256 matches the tree it claims to describe
  C9  the post hoc descriptives agree with a fresh run of their producer
  C10 the rule-battery summary agrees with a fresh run of its producer
  C11 the error ledger validates and its summary agrees with a fresh parse
  C12 the public deposit is current and carries no release field value
  C13 the tree still matches the deposit version that was published

Usage:  python3 verify_rebuild.py [--root ..]
"""

import argparse
import os
import json
import re
import subprocess
import sys
from pathlib import Path

FAIL = []
PASS = []


def check(name, ok, detail):
    (PASS if ok else FAIL).append((name, detail))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}: {detail}")


def c1_rates_have_intervals(root: Path):
    """Any rate over a SAMPLED denominator must have an interval in the same
    section. The band episode: a decision rule stated on a point estimate is
    a check that cannot fail.

    Sampled denominators are 40 (the drawn packages) and 125 (the frame).
    326 is excluded because it is not a sample: it is every script file in
    the 40 drawn packages, counted by the instrument. A share of 326 — file
    concentration in sec. 7, say — is a complete count of an observed set,
    and a confidence interval on it would be a statement about sampling
    error that did not occur. Clustering is handled instead by the effective
    n discussion and by the cluster-permutation test in census_inference.py.
    Widen SAMPLED, never narrow it, when a new sampled denominator appears."""
    doc = root / "CENSUS_RESULT.md"
    if not doc.exists():
        return check("C1 rates have intervals", False, "CENSUS_RESULT.md missing")
    text = doc.read_text(encoding="utf-8")
    secs = re.split(r"\n## ", text)
    bad = []
    for s in secs:
        head = s.split("\n", 1)[0][:48]
        SAMPLED = r"(?:40|125)"
        rates = re.findall(r"\b\d+\s*/\s*" + SAMPLED + r"\b", s)
        # Vocabulary is not an interval. The first version of this check
        # searched for the WORDS "interval", "Clopper", "95%" and so passed a
        # section from which the actual bound had been deleted — the fault
        # injection caught that. A section now needs a numeric bound: a
        # decimal in [0,1] or a percentage, next to an interval phrase.
        has_iv = re.search(
            r"(?:upper limit|lower limit|Clopper[- ]Pearson|CP 95|"
            r"95% (?:CI|interval)|\[\s*0?\.\d)"
            r"[^\n]{0,80}?(?:\*{0,2}0?\.\d+|\d+(?:\.\d+)?\s*%)", s, re.I)
        if rates and not has_iv:
            bad.append(f"{head} ({len(rates)} rate(s))")
    check("C1 rates have intervals",
          not bad,
          "every section reporting a rate also reports an interval"
          if not bad else f"sections without one: {bad}")


def c2_instrument_changes_amended(root: Path):
    """Any code file modified after the draw must be named in an amendment."""
    frame = root / "out" / "census" / "frame.json"
    prereg = root / "CENSUS_PREREGISTRATION.md"
    if not (frame.exists() and prereg.exists()):
        return check("C2 post-draw changes amended", False, "inputs missing")
    draw_t = frame.stat().st_mtime
    amend = prereg.read_text(encoding="utf-8")
    later = [p for p in (root / "code").glob("*.py")
             if p.stat().st_mtime > draw_t]
    unnamed = [p.name for p in later if p.name not in amend]
    check("C2 post-draw changes amended",
          not unnamed,
          f"{len(later)} code file(s) modified after the draw, all named in "
          f"an amendment" if not unnamed
          else f"modified after the draw and NOT in any amendment: {unnamed}")


def c3_quoted_lines_in_deposit(root: Path):
    """Every fenced line in the result document that looks like a matched
    line must be findable in the deposited records. A line quoted from a
    deposit that does not contain it is the defect this project is about."""
    doc = (root / "CENSUS_RESULT.md")
    recs = root / "out" / "census" / "result" / "census_records.json"
    if not (doc.exists() and recs.exists()):
        return check("C3 quoted lines in deposit", False, "inputs missing")
    d = json.loads(recs.read_text())
    dep = {re.sub(r"\s+", "", m["line"])
           for r in d["records"] for k in "ABC" for m in r["matches"][k]}
    quoted = re.findall(r"^\s*(stopifnot\([^\n]*|assert [^\n]*|if ?\([^\n]*stop\([^\n]*)$",
                        doc.read_text(encoding="utf-8"), re.M)
    missing = [q.strip() for q in quoted
               if re.sub(r"\s+", "", q) not in dep]
    check("C3 quoted lines in deposit",
          not missing,
          f"{len(quoted)} quoted line(s), all present in the deposit"
          if not missing else f"quoted but ABSENT from the deposit: {missing}")


def c4_denominator_from_instrument(root: Path):
    """The published file count must equal the instrument's own count."""
    recs = root / "out" / "census" / "result" / "census_records.json"
    if not recs.exists():
        return check("C4 denominator from instrument", False, "records missing")
    d = json.loads(recs.read_text())
    n = d.get("n_script_files")
    s = sum(r["files_scanned"] for r in d["records"])
    doc = (root / "CENSUS_RESULT.md").read_text(encoding="utf-8")
    claimed = set(int(x) for x in re.findall(r"\b(\d{3})\s+script files", doc))
    ok = n == s and (not claimed or claimed == {n})
    check("C4 denominator from instrument", ok,
          f"instrument reports {n}, records sum to {s}, document claims "
          f"{sorted(claimed) or 'nothing'}")


def c5_no_superseded_figures(root: Path):
    """Corrections must propagate. Each entry is (pattern, where it is still
    allowed). Added as each supersession is recorded."""
    rules = [
        # ERROR_LEDGER.md is allowed this one because recording what the
        # wrong figure WAS is the ledger's job. The exception is per-rule
        # and per-file, not a blanket one: the ledger is still checked
        # against every other superseded figure below.
        (r"\b366 (?:files|script files)\b",
         {"CENSUS_RESULT.md", "ERROR_LEDGER.md"}),
        (r"\b31\s*/\s*40\b", set()),
        (r"\b36 of 40\b", set()),
        # published medians and counts superseded 2026-11-21, when
        # census_descriptives.py gave these figures a producer
        (r"median \*\*5\*\* per package", set()),
        (r"median of 5 per package", set()),
        (r"`assert` in 3\b", set()),
    ]
    bad = []
    for pat, allowed in rules:
        for p in list(root.rglob("*.md")) + list(root.parent.glob("*.md")):
            if ".git" in p.parts:
                continue
            if p.name in allowed:
                continue
            for i, line in enumerate(
                    p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                if re.search(pat, line):
                    bad.append(f"{p.name}:{i} /{pat}/")
    check("C5 no superseded figures", not bad,
          "no superseded figure survives"
          if not bad else f"{len(bad)} survival(s): {bad[:4]}")


def c6_classifier_selftest(root: Path):
    sc = root / "code" / "census_input_assertions.py"
    if not sc.exists():
        return check("C6 classifier self-test", False, "classifier missing")
    r = subprocess.run([sys.executable, "-I", str(sc), "--selftest"],
                       capture_output=True, text=True, timeout=120)
    check("C6 classifier self-test", r.returncode == 0,
          f"exit {r.returncode}; "
          f"{r.stdout.count('[PASS]')} pass, {r.stdout.count('[FAIL]')} fail")


def c7_inoperative_provisions_disclosed(root: Path):
    """A registered provision that never executed must be disclosed. The
    archive branch is the known case; this check pins it."""
    prereg = (root / "CENSUS_PREREGISTRATION.md").read_text(encoding="utf-8")
    fetch = (root / "code" / "census_fetch.py").read_text(encoding="utf-8")
    pkgs = root / "out" / "census" / "packages"
    archives = [p for p in pkgs.rglob("*")
                if p.suffix.lower() in {".zip", ".tgz", ".gz", ".tar"}] \
        if pkgs.exists() else []
    fetch_takes_archives = bool(re.search(r"SCRIPT_EXT[^}]*\.zip", fetch))
    registered = "Archives" in prereg or "archive" in prereg.lower()
    disclosed = "never executed" in prereg or "never downloads an archive" in prereg
    # This was an OR over four terms, so deleting the disclosure still left
    # it green on another term — the fault injection caught that. The rule is
    # conditional, not disjunctive: a provision that is registered and did
    # not operate must be disclosed. Nothing else substitutes.
    inoperative = registered and not fetch_takes_archives and not archives
    ok = (not registered) or (not inoperative) or disclosed
    check("C7 inoperative provisions disclosed", ok,
          f"archive rule registered={registered}, fetcher takes archives="
          f"{fetch_takes_archives}, archives on disk={len(archives)}, "
          f"disclosed={disclosed}")


# ---------------------------------------------------------------------------
# FAULT INJECTION
#
# A suite that passes proves nothing about its power. That is this project's
# own thesis, and it applies to this file. Each injection below breaks one
# thing in a COPY of the tree and requires the matching check to go red. An
# injection that leaves the build green is reported as a check with no power
# over the defect it was written for.
# ---------------------------------------------------------------------------

INJECTIONS = [
    ("C1 rates have intervals",
     "strip every interval word from a section that reports a rate",
     lambda r: all([_sub(r / "CENSUS_RESULT.md",
                         r"Clopper-Pearson 95% upper limit \*\*0\.2039\*\*",
                         "a point estimate with no bound"),
                    _sub(r / "CENSUS_RESULT.md",
                         r"the interval even though it is met on the point",
                         "the point")])),
    ("C2 post-draw changes amended",
     "add an unamended code file dated after the draw",
     lambda r: _touch_new(r / "code" / "zz_unamended_instrument.py")),
    ("C3 quoted lines in deposit",
     "alter a quoted line so it no longer matches the deposit",
     lambda r: _sub(r / "CENSUS_RESULT.md",
                    r"stopifnot\(L == 1\)",
                    "stopifnot(L == 2)")),
    ("C4 denominator from instrument",
     "publish a file count the instrument did not produce",
     lambda r: _sub(r / "CENSUS_RESULT.md",
                    r"\| script files \|",
                    "| 401 script files |")),
    ("C5 no superseded figures",
     "reintroduce a superseded figure",
     lambda r: _append(r / "CENSUS_RESULT.md", "\nB fired in 31/40 packages.\n")),
    ("C6 classifier self-test",
     "break the classifier's self-test",
     lambda r: _sub(r / "code" / "census_input_assertions.py",
                    r"^WINDOW_B = 200", "WINDOW_B = 0")),
    ("C12 public deposit",
     "put a release field value back into the public deposit",
     lambda r: _append(r / "public" / "README_DEPOSIT.md",
                       "\nExample group: Scottish National Liberation "
                       "Army.\n")),
    ("C13 published version",
     "edit a source file the deposit carries, so the rebuilt tree no "
     "longer matches the version the DOI resolves to",
     # NOT an edit inside public/. C12 runs first and its --check
     # rebuilds public/ in place, which silently repaired the tamper
     # before C13 could see it, and prove() reported C13 as having no
     # power. The power was real; the two checks were coupled through a
     # directory and the injection was written as though they were not.
     # Logged as E83. The drift this check is for comes from a source
     # file in any case: somebody edits the content, the builder
     # propagates it, and the deposit stops being what was published.
     lambda r: _append(r / "README.md",
                       "\nAn edit made after the deposit was published.\n")),
    ("C11 error ledger",
     "put an undeclared value in the ledger's caught_by column",
     lambda r: _sub(r / "ERROR_LEDGER.md",
                    r"\| injection \| fixed \|", "| luck | fixed |")),
    ("C11 error ledger",
     "edit a counted figure so the summary no longer matches the ledger",
     # Matches whatever the count currently is. The first version pinned
     # 48 and silently stopped applying when two rows were added to the
     # ledger, so prove() reported the check as having no power when the
     # injection had simply not been applied.
     lambda r: _sub(r / "out" / "ledger_summary.json",
                    r'"n_own_errors": \d+', '"n_own_errors": 1')),
    ("C10 battery summary reproduces",
     "edit a summarised figure so it no longer matches a fresh run",
     lambda r: _sub(r / "out" / "battery" / "rule_battery_summary.json",
                    r'"equivalent_variable_pairs": 7',
                    '"equivalent_variable_pairs": 5')),
    ("C9 descriptives reproduce",
     "edit a published descriptive so it no longer matches a fresh run",
     lambda r: _sub(r / "out" / "census" / "result" /
                    "census_descriptives.json",
                    r'"median_files_per_package": 4\.5', 
                    '"median_files_per_package": 5')),
    ("C5 no superseded figures",
     "reintroduce the superseded median",
     lambda r: _append(r / "SELECTION_RULE.md",
                       "\n326 script files, median of 5 per package.\n")),
    ("C8 manifest matches tree",
     "change a deposited file without updating its digest",
     lambda r: _append(r / "SELECTION_RULE.md", "\n<!-- injected -->\n")),
    ("C7 inoperative provisions disclosed",
     "withdraw the disclosure of the provision that never executed",
     lambda r: all([_sub(r / "CENSUS_PREREGISTRATION.md", r"never executed",
                         "executed as registered"),
                    _sub(r / "CENSUS_PREREGISTRATION.md",
                         r"never downloads an archive",
                         "downloads archives as registered"),
                    _sub(r / "CENSUS_PREREGISTRATION.md",
                         r"has never executed on", "executed on")])),
]


def _sub(path: Path, pat: str, repl: str) -> bool:
    # A missing target means the injection does not apply, which prove()
    # already reports as "tests nothing". Raising here instead aborts the
    # whole harness and the remaining injections are never run, which is
    # how one bad exclusion hid twelve working injections behind a
    # traceback.
    if not path.exists():
        return False
    t = path.read_text(encoding="utf-8")
    new, n = re.subn(pat, repl, t, count=1, flags=re.M)
    if n:
        path.write_text(new, encoding="utf-8")
    return bool(n)


def _append(path: Path, text: str) -> bool:
    if not path.exists():
        return False
    path.write_text(path.read_text(encoding="utf-8") + text, encoding="utf-8")
    return True


def _touch_new(path: Path) -> bool:
    path.write_text("# an instrument added after the draw, named in no amendment\n",
                    encoding="utf-8")
    import os, time
    os.utime(path, (time.time() + 86400,) * 2)
    return True


# Left out of the per-injection copy. `packages` is the fetched census
# corpus and `__pycache__` is build residue; no check reads either, and
# copying them thirteen times is what exhausted the scratch filesystem.
#
# `public/` was on this list for one run, on the reasoning that it is
# generated and therefore nothing could depend on it. C12's injection
# writes to `public/README_DEPOSIT.md`, so the harness crashed with a
# FileNotFoundError instead of reporting a check. The reasoning was mine
# and I did not check it against the injection list before putting it in
# a comment as justification. It is the paper's own subject: a claim
# about what a check covers, asserted rather than measured.
IGNORE_IN_INJECTION_COPY = (".git", "packages", "__pycache__")


def _tree_mb(n: int) -> str:
    return f"{n / 1e6:.1f} MB"


def _tree_bytes(root: Path) -> int:
    skip = set(IGNORE_IN_INJECTION_COPY)
    total = 0
    for p in root.rglob("*"):
        if any(part in skip for part in p.parts):
            continue
        if p.is_file():
            total += p.stat().st_size
    return total


def _scratch_dir(need: int):
    """Pick a scratch filesystem with room for one injection copy, or
    return None.

    The harness copies the tree per injection. On 2026-12-01 the
    filesystem TMPDIR points at had 144K free, so thirteen injections
    died inside shutil.copytree and the run reported a cryptic copy
    error rather than a failed check. A prover that cannot run must say
    so in those words: it is neither a pass nor a defect in the thing
    being proved. Candidates are tried in order and the first with
    twice the tree's size free is used."""
    import os
    import shutil as _sh
    want = max(need * 2, 32 << 20)
    seen = []
    for cand in (os.environ.get("TMPDIR"), "/tmp", "/var/tmp",
                 str(Path.home())):
        if not cand or not Path(cand).is_dir():
            continue
        free = _sh.disk_usage(cand).free
        seen.append((cand, free))
        if free >= want:
            return cand, want, seen
    return None, want, seen


def prove(root: Path) -> int:
    import shutil
    import tempfile
    print("=" * 72)
    print("FAULT INJECTION — each check must go red for its own defect")
    print("=" * 72)
    need = _tree_bytes(root)
    scratch, want, seen = _scratch_dir(need)
    if scratch is None:
        print(f"  tree to copy per injection {need / 1e6:.1f} MB; "
              f"needs {want / 1e6:.1f} MB free")
        for cand, free in seen:
            print(f"    {cand}: {free / 1e6:.1f} MB free")
        print("\nFATAL: the fault-injection harness could not run for want "
              "of scratch space.")
        print("This is not a pass and not a failed check. The 12 build "
              "checks above stand on their own;")
        print("the claim that each of them has power over its own defect "
              "is unproven on this run.")
        print("=" * 72)
        return 2
    print(f"  scratch {scratch}, {_tree_mb(need)} per injection\n")
    bad = []
    for name, what, inject in INJECTIONS:
        with tempfile.TemporaryDirectory(dir=scratch) as td:
            tree = Path(td) / "rebuild"
            # Copy only what the checks read. public/ is a generated
            # duplicate of the code and outputs, out/census/packages is
            # the fetched corpus, and neither is read by any injection;
            # copying them doubled the tree and the harness ran the
            # sandbox out of disk, which surfaced as thirteen cryptic
            # copy errors rather than as a failed check.
            shutil.copytree(root, tree,
                            ignore=shutil.ignore_patterns(
                                *IGNORE_IN_INJECTION_COPY))
            applied = inject(tree)
            r = subprocess.run([sys.executable, "-I", str(tree / "code" /
                                "verify_rebuild.py"), "--root", str(tree)],
                               capture_output=True, text=True, timeout=300)
            caught = f"[FAIL] {name}" in r.stdout
            ok = applied and caught
            if not ok:
                bad.append(name)
            print(f"  [{'CAUGHT' if ok else 'MISSED'}] {name}")
            print(f"           inject: {what}")
            if not applied:
                print("           injection did not apply — pattern no longer "
                      "present, so this injection tests nothing")
            elif not caught:
                print(f"           build stayed green (exit {r.returncode}); "
                      "the check has no power over this defect")
    print("\n" + "=" * 72)
    print(f"{len(INJECTIONS) - len(bad)}/{len(INJECTIONS)} injections caught"
          + (f"; NO POWER: {bad}" if bad else ""))
    print("=" * 72)
    return 1 if bad else 0


def c8_manifest_matches_tree(root: Path):
    """The deposited manifest must describe the deposit. DIGESTS.sha256 was
    written once by hand and nothing regenerated or checked it: by
    2026-11-21 it listed 51 files against a tree of 53, with four stale
    digests. That is this project's own subject matter, in its own deposit.
    code/make_digests.py --write regenerates it; this runs its verify."""
    sc = root / "code" / "make_digests.py"
    if not sc.exists():
        return check("C8 manifest matches tree", False, "make_digests missing")
    r = subprocess.run([sys.executable, "-I", str(sc), "--root", str(root)],
                       capture_output=True, text=True, timeout=300)
    last = [l for l in r.stdout.splitlines() if l.startswith(("OK:", "FAIL:"))]
    check("C8 manifest matches tree", r.returncode == 0,
          last[-1] if last else f"exit {r.returncode}")


def c9_descriptives_reproduce(root: Path):
    """The section 6 descriptives came from ad hoc greps with no script
    until 2026-11-21. Giving them a producer immediately showed two of them
    wrong: the median was published as 5 against a true 4.5, and `assert`
    at file level as 3 against a true 2. This runs the producer's own
    --check, which recomputes from the corpus and fails if the deposited
    JSON disagrees. The producer self-tests first, so a broken detector
    cannot quietly agree with a stale file."""
    sc = root / "code" / "census_descriptives.py"
    if not sc.exists():
        return check("C9 descriptives reproduce", False, "producer missing")
    r = subprocess.run([sys.executable, "-I", str(sc), "--check"],
                       capture_output=True, text=True, timeout=600)
    last = [l for l in r.stdout.splitlines()
            if l.startswith(("OK:", "FAIL:"))]
    check("C9 descriptives reproduce", r.returncode == 0,
          last[-1] if last else f"exit {r.returncode}")


def c10_battery_summary_reproduces(root: Path):
    """Section 8 quotes countable figures from the rule battery. Under this
    project's rule a quoted figure needs a producer, so the summary is
    computed by a script and this runs that script's own --check."""
    sc = root / "code" / "rule_battery_summary.py"
    if not sc.exists():
        return check("C10 battery summary reproduces", False,
                     "producer missing")
    r = subprocess.run([sys.executable, "-I", str(sc), "--check"],
                       capture_output=True, text=True, timeout=300)
    last = [l for l in r.stdout.splitlines()
            if l.startswith(("OK:", "FAIL:"))]
    check("C10 battery summary reproduces", r.returncode == 0,
          last[-1] if last else f"exit {r.returncode}")


def c11_error_ledger(root: Path):
    """The ledger's rows are a judgement and are hand-written; its counts
    are not. This runs the producer's --check, which also validates the
    ledger: a typo in caught_by would silently shift the ratio that the
    paper's closing argument rests on, so a bad value fails the build
    rather than dropping a row from a sum."""
    sc = root / "code" / "error_ledger.py"
    if not sc.exists():
        return check("C11 error ledger", False, "producer missing")
    r = subprocess.run([sys.executable, "-I", str(sc), "--check"],
                       capture_output=True, text=True, timeout=300)
    last = [l for l in (r.stdout + r.stderr).splitlines()
            if l.startswith(("OK:", "FAIL:"))]
    check("C11 error ledger", r.returncode == 0,
          last[-1] if last else f"exit {r.returncode}")


def c12_public_deposit(root: Path):
    """START's permission of 2026-11-30 allows eventid values and a
    regeneration script, with no GTD field values reproduced. A permission
    nothing checks is a permission that gets broken on the day nobody
    looks, and this one was already broken when it arrived: 43 release
    columns sat in the deposited population matrix."""
    mk = root / "code" / "make_public_deposit.py"
    ck = root / "code" / "check_no_gtd_values.py"
    if not (mk.exists() and ck.exists()):
        return check("C12 public deposit", False, "tooling missing")
    r1 = subprocess.run([sys.executable, "-I", str(mk), "--check"],
                        capture_output=True, text=True, timeout=600)
    # Use the licensed release when one is present, so our own build gets
    # the value scan and not only the column check. A reader without the
    # release still gets the column check, and the script says which mode
    # it ran rather than reporting a full pass either way.
    rel = Path(os.environ.get("GTD_RELEASE", "")) if os.environ.get(
        "GTD_RELEASE") else (
        root.parent.parent / "milmere" / "data" /
        "globalterrorismdb_0522dist.csv")
    cmd = [sys.executable, "-I", str(ck)]
    if rel.exists():
        cmd += ["--release", str(rel)]
    r2 = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    last = [l for l in (r1.stdout + r2.stdout).splitlines()
            if l.startswith(("OK", "FAIL"))]
    check("C12 public deposit", r1.returncode == 0 and r2.returncode == 0,
          " / ".join(last[-2:]) if last else
          f"exit {r1.returncode}, {r2.returncode}")


def c13_published_version(root: Path):
    """What the DOI resolves to has to be identifiable later.

    make_public_deposit.py --check answers whether public/ is what the
    builder would build now. That is freshness, and it goes green the
    moment the builder and the tree agree, including after a change that
    was never republished. §8 of this paper reports that no deposit in a
    40-package sample asserts a checksum over an input; publishing a
    deposit we cannot identify afterwards would leave the same hole here.
    freeze_deposit.py records every file's digest at publication and this
    check compares the tree against that record.

    Before anything is published the record does not exist, and the
    script says that rather than passing: there is nothing to have
    drifted yet, which is a different statement from agreement."""
    sc = root / "code" / "freeze_deposit.py"
    if not sc.exists():
        return check("C13 published version", False, "freeze tool missing")
    r = subprocess.run([sys.executable, "-I", str(sc), "--check"],
                       capture_output=True, text=True, timeout=300)
    last = [l for l in r.stdout.splitlines() if l.startswith(("OK", "FAIL"))]
    check("C13 published version", r.returncode == 0,
          last[-1] if last else f"exit {r.returncode}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(Path(__file__).resolve().parent.parent))
    ap.add_argument("--prove", action="store_true",
                    help="run the checks, then break each one and require it "
                         "to go red")
    a = ap.parse_args()
    root = Path(a.root)
    if not (root / "CENSUS_PREREGISTRATION.md").exists():
        print(f"FATAL: {root} is not the rebuild tree", file=sys.stderr)
        return 2

    print("=" * 72)
    print(f"VERIFY REBUILD — {root}")
    print("=" * 72)
    print("These checks encode what review rounds found. They exist so that")
    print("the next finding comes from something that runs.\n")
    for fn in (c1_rates_have_intervals, c2_instrument_changes_amended,
               c3_quoted_lines_in_deposit, c4_denominator_from_instrument,
               c5_no_superseded_figures, c6_classifier_selftest,
               c7_inoperative_provisions_disclosed,
               c8_manifest_matches_tree, c9_descriptives_reproduce,
               c10_battery_summary_reproduces, c11_error_ledger,
               c12_public_deposit, c13_published_version):
        try:
            fn(root)
        except Exception as exc:                       # noqa: BLE001
            check(fn.__name__, False, f"check itself errored: {exc}")

    print("\n" + "=" * 72)
    print(f"{len(PASS)} passed, {len(FAIL)} failed")
    print("=" * 72)
    if FAIL:
        return 1
    if a.prove:
        print()
        return prove(root)
    return 0


if __name__ == "__main__":
    sys.exit(main())
