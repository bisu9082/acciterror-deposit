#!/usr/bin/env python3
"""count_suite_checks.py — how many checks the deposited suite executes.

WHY THIS EXISTS
---------------
Section 4 of the manuscript says the deposited suite is 375 lines with 60
check call sites, both recorded by parsing it. Elsewhere the figure 105 is
quoted: the deposit's README says the suite "prints OK or FAIL for each of
105 quantities" and that "as deposited it reports 105/105".

60 and 105 are different quantities. 60 is a static count of call sites;
105 would be a count of executions, which is larger because call sites sit
inside loops. The 105 had no producer: it came from the README, and E2's
standing condition after two producer-less figures turned out to be wrong
(a median published as 5 against a true 4.5, and `assert` at file level
published as 3 against a true 2) was that such a figure gets a producer or
gets deleted.

So this runs the deposited suite and counts, by profiling rather than by
trusting what the suite prints about itself.

WHAT THIS DOES AND DOES NOT TAKE FROM THE RUN
---------------------------------------------
It takes three things: how many times `check` and `check_int` were called,
how many of those appended True, and how many appended False. It takes NO
scientific quantity. The suite recomputes the original, defective analysis;
its estimates are not used here, are not reported here, and must not be
quoted from this script's output. The point of running it is to count its
own checks, which is an audit of the suite, not a reuse of the pipeline.

The audited file is pinned by sha256. The suite entered the deposit only at
commit c57978d (2026-11-15), 44 days into the 49-day public window, and a
second copy exists outside the deposit with different expected values; see
the manuscript's section 4 open items. This script refuses to run against a
file whose digest it does not recognise unless --any-version is passed.

Usage:
  python3 count_suite_checks.py --suite ../repo/code/verify_manuscript.py
  python3 count_suite_checks.py --check          exit 1 if the deposited
                                                 JSON disagrees
"""

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "out" / "layers" / "suite_check_count.json"

# The version of the suite that is in the deposit, at commit c57978d.
DEPOSITED_SHA = None  # filled on first run with --record-sha
KNOWN = {
    "76e88c529ae9b28e": "code/verify_manuscript.py at c57978d, 375 lines, "
                        "the version in the public deposit",
}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def read_pins(req: Path) -> dict:
    """The deposit's own pins, as written. Returns {name: exact_version or
    None} where None means the line was a minimum rather than a pin."""
    out = {}
    if not req.exists():
        return out
    for line in req.read_text(encoding="utf-8").splitlines():
        line = line.split("#")[0].strip()
        if not line:
            continue
        if "==" in line:
            n, v = line.split("==", 1)
            out[n.strip().lower()] = v.strip()
        else:
            n = re.split(r"[><=!~]", line, 1)[0]
            out[n.strip().lower()] = None
    return out


def installed_versions(pins: dict) -> dict:
    import importlib.metadata as md
    out = {}
    for name in pins:
        try:
            out[name] = md.version(name)
        except Exception:                                   # noqa: BLE001
            out[name] = None
    return out


def run_and_count(suite: Path, matrix: Path, logfile: Path) -> dict:
    """Execute the suite with a profiler that counts calls to its own two
    check functions. The suite is a script, so it is exec'd rather than
    imported, with argv set as it expects."""
    import types

    counts = {"check": 0, "check_int": 0}

    def profiler(frame, event, arg):
        if event == "call" and frame.f_code.co_name in counts:
            counts[frame.f_code.co_name] += 1
        return None

    g = {"__name__": "__main__", "__file__": str(suite)}
    argv = sys.argv
    sys.argv = [str(suite), "--csv", str(matrix), "--out", str(logfile)]
    src = suite.read_text(encoding="utf-8", errors="replace")
    code = compile(src, str(suite), "exec")
    sys.setprofile(profiler)
    status = "completed"
    try:
        exec(code, g)
    except SystemExit as e:
        status = f"exited with {e.code}"
    except Exception as e:                                  # noqa: BLE001
        status = f"raised {type(e).__name__}: {e}"
    finally:
        sys.setprofile(None)
        sys.argv = argv

    pins = read_pins(suite.parent / "requirements.txt")
    env = installed_versions(pins)
    matches = all(v == pins[k] for k, v in env.items() if pins[k])

    results = g.get("RESULTS")
    if not isinstance(results, list):
        results = []
    executed = counts["check"] + counts["check_int"]
    d = {
        "note": "counts only. no estimate from this run is used anywhere.",
        "suite": str(suite.name),
        "suite_sha256": sha(suite),
        "status": status,
        "calls": counts,
        "checks_executed": executed,
        "results_appended": len(results),
        "pinned_environment": pins,
        "installed_environment": env,
        "environment_matches_pins": matches,
    }
    # A pass/fail tally from an environment that does not match the
    # deposit's pins cannot be compared with the deposit's own claim, and
    # the deposit's requirements.txt says so itself: "Tree-ensemble AUCs
    # move by up to 0.011 across scikit-learn versions, so these are exact
    # pins, not minimums." So the tally is not emitted at all rather than
    # emitted with a caveat: a figure in a file gets quoted eventually.
    if matches:
        d["passed"] = sum(1 for r in results if r)
        d["failed"] = sum(1 for r in results if not r)
    else:
        d["tally_withheld"] = (
            "the installed environment does not match the deposit's pins, "
            "so the pass/fail tally is not reportable and is not recorded "
            "here. Reconstruct the pinned environment to obtain it.")
    return d


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--suite",
                    default=str(HERE.parent.parent / "repo" / "code" /
                                "verify_manuscript.py"))
    ap.add_argument("--matrix",
                    default=str(HERE.parent.parent / "repo" / "data" /
                                "mat_coded_public.csv"))
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--any-version", action="store_true")
    a = ap.parse_args()

    suite, matrix = Path(a.suite), Path(a.matrix)
    for p in (suite, matrix):
        if not p.exists():
            print(f"FATAL: missing {p}", file=sys.stderr)
            return 2
    digest = sha(suite)
    if digest[:16] not in KNOWN and not a.any_version:
        print(f"FATAL: {suite.name} has digest {digest[:16]}, which is not "
              f"the deposited version. Known: {list(KNOWN)}. Pass "
              f"--any-version to audit a different copy.", file=sys.stderr)
        return 2

    import tempfile
    with tempfile.TemporaryDirectory() as td:
        d = run_and_count(suite, matrix, Path(td) / "suite.log")
    d["suite_version"] = KNOWN.get(digest[:16], "unrecognised copy")

    out = Path(a.out)
    if a.check:
        if not out.exists():
            print("FAIL: never written", file=sys.stderr)
            return 1
        old = json.loads(out.read_text())
        same = all(old.get(k) == d.get(k) for k in
                   ("suite_sha256", "checks_executed", "results_appended",
                    "environment_matches_pins"))
        print(f"{'OK' if same else 'FAIL'}: deposited count "
              f"{'agrees with' if same else 'DISAGREES with'} a fresh run")
        return 0 if same else 1

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(d, indent=2), encoding="utf-8")
    print(f"  suite            {d['suite']} ({d['suite_version']})")
    print(f"  status           {d['status']}")
    print(f"  calls            {d['calls']}")
    print(f"  checks executed  {d['checks_executed']}")
    print(f"  results recorded {d['results_appended']}")
    print(f"  pins match       {d['environment_matches_pins']}")
    if not d["environment_matches_pins"]:
        for k, want in d["pinned_environment"].items():
            got = d["installed_environment"].get(k)
            if want and got != want:
                print(f"    {k}: pinned {want}, installed {got}")
        print(f"  tally            withheld ({d['tally_withheld'][:48]}...)")
    else:
        print(f"  passed {d['passed']}  failed {d['failed']}")
    print(f"  wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
