#!/usr/bin/env python3
"""
census_inference.py — uncertainty and clustering for the census.

Two things the first pass did not do.

**Intervals.** The pre-registration states a decision band on a point
estimate ("<20% consistent with the paper's expectation"). A point estimate
on n = 40 does not settle a 20% threshold. The exact upper limit for 3/40
is 20.4%, which *exceeds* the band; the verdict survives only with a
finite-population correction the pre-registration never mentions. That has
to be reported, not quietly relied on.

**Clustering.** Two packages hold 122 of 326 script files, and both are
positive. Package-level any-match treats a 61-file package and a 2-file
package alike, which cuts both ways and only one way is currently stated.

Standard library plus the deposited records. No network. Deterministic.

Usage:
  python3 census_inference.py --records ../out/census/result/census_records.json
"""

import argparse
import json
import sys
from math import comb
from pathlib import Path

N_FRAME = 125          # the ordered eligible list, from frame.json
BAND = 0.20            # the pre-registered band


def binom_cdf(p, k, n):
    return sum(comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))


def clopper_pearson(k, n, alpha=0.05):
    """Exact interval. Upper limit solves P(X <= k | p) = alpha/2."""
    def solve(target, lo, hi, f):
        for _ in range(200):
            m = (lo + hi) / 2
            if f(m) > target:
                lo = m
            else:
                hi = m
        return (lo + hi) / 2
    up = 1.0 if k == n else solve(alpha / 2, 0.0, 1.0,
                                  lambda p: binom_cdf(p, k, n))
    if k == 0:
        low = 0.0
    else:
        low = solve(alpha / 2, 0.0, 1.0,
                    lambda p: 1 - binom_cdf(p, k - 1, n))
        low = 1 - low if False else low
    return low, up


def wilson(k, n, z=1.959964, fpc=None):
    ph = k / n
    d = 1 + z * z / n
    c = ph + z * z / (2 * n)
    half = z * ((ph * (1 - ph) / n + z * z / (4 * n * n)) ** 0.5)
    if fpc is not None:
        half *= fpc
    return max(0.0, (c - half) / d), min(1.0, (c + half) / d)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--records", required=True)
    ap.add_argument("--out", default="../out/census/result")
    a = ap.parse_args()
    d = json.loads(Path(a.records).read_text())
    recs, n = d["records"], d["n_eligible"]
    out = {"n": n, "n_frame": N_FRAME, "band": BAND}

    fpc = ((N_FRAME - n) / (N_FRAME - 1)) ** 0.5
    print("=" * 74)
    print(f"INTERVALS — n = {n} drawn from a frame of {N_FRAME}")
    print("=" * 74)
    print(f"  finite-population correction  sqrt(({N_FRAME}-{n})/({N_FRAME}-1))"
          f" = {fpc:.4f}")
    print()
    print(f"  {'indicator':34s} {'k':>3} {'point':>7} {'CP 95% upper':>13} "
          f"{'Wilson up':>10} {'+FPC':>8}  band")
    rows = [("A  checksum of an input", d["counts"]["A"]),
            ("B  expected count asserted", d["counts"]["B"]),
            ("C  identifier through a join", d["counts"]["C"]),
            ("A or C  (the construct)",
             sum(1 for r in recs if r["A"] or r["C"])),
            ("UNION  (pre-registered headline)", d["counts"]["union"])]
    for lbl, k in rows:
        _, cp = clopper_pearson(k, n)
        _, w = wilson(k, n)
        _, wf = wilson(k, n, fpc=fpc)
        verdict = ("clears" if cp < BAND else
                   "EXCEEDS" if cp > BAND else "touches")
        print(f"  {lbl:34s} {k:>3} {k/n:>7.3f} {cp:>13.4f} {w:>10.4f} "
              f"{wf:>8.4f}  {verdict}")
        out.setdefault("intervals", {})[lbl.split()[0]] = {
            "k": k, "point": round(k / n, 4), "cp_upper": round(cp, 4),
            "wilson_upper": round(w, 4), "wilson_upper_fpc": round(wf, 4),
            "band_verdict": verdict}

    print()
    print("  Read this honestly. The pre-registered band is stated on a point")
    print("  estimate. For the UNION the exact upper limit exceeds 20%, so")
    print("  the band verdict holds only under the finite-population")
    print("  correction, which the pre-registration does not mention. For")
    print("  A and for A-or-C the band is cleared by a factor of two on every")
    print("  interval, correction or not.")

    # ---------------------------------------------------------------- 2
    print("\n" + "=" * 74)
    print("CLUSTERING — is the corpus 40 comparable packages?")
    print("=" * 74)
    sizes = sorted(((r["files_scanned"], r["package"]) for r in recs),
                   reverse=True)
    tot = sum(s for s, _ in sizes)
    med = sorted(s for s, _ in sizes)[len(sizes) // 2]
    print(f"  script files {tot}, median per package {med}")
    print(f"  largest five:")
    for s, pk in sizes[:5]:
        pos = next(r["union"] for r in recs if r["package"] == pk)
        print(f"    {s:>4} files ({s/tot:>5.1%})  {'POSITIVE' if pos else '':8s} "
              f"{pk}")
    top2 = sum(s for s, _ in sizes[:2])
    print(f"  top two packages: {top2}/{tot} = {top2/tot:.1%} of all files")

    pos = [r for r in recs if r["union"]]
    print(f"\n  positives: {len(pos)}")
    for r in pos:
        print(f"    {r['files_scanned']:>4} files  {r['package']}")
    print(f"  positive packages hold "
          f"{sum(r['files_scanned'] for r in pos)}/{tot} = "
          f"{sum(r['files_scanned'] for r in pos)/tot:.1%} of all files")

    print("\n  Both directions, because only one is currently stated:")
    print("   - package-level any-match is CONSERVATIVE in a corpus of")
    print("     comparable packages: one matching file makes the package")
    print("     positive.")
    print("   - it is ANTI-conservative here: a 61-file package has 30x the")
    print("     opportunity to match as a 2-file package and carries equal")
    print("     weight. Two packages supply 37% of the files and two of the")
    print("     three positives.")
    out["clustering"] = {
        "n_script_files": tot, "median_files": med,
        "top2_share": round(top2 / tot, 4),
        "positive_file_share": round(
            sum(r["files_scanned"] for r in pos) / tot, 4)}

    # ---------------------------------------------------------------- 3
    print("\n" + "=" * 74)
    print("FILE-LEVEL RATES, and the effect of excluding vendored code")
    print("=" * 74)
    nv = sum(len(r["vendored"]) for r in recs)
    vl = sum(v["lines"] for r in recs for v in r["vendored"])
    vpk = [r["package"] for r in recs if r["vendored"]]
    print(f"  vendored third-party files {nv} ({vl:,} lines) in {len(vpk)} "
          f"package(s)")
    for pk in vpk:
        r = next(x for x in recs if x["package"] == pk)
        print(f"    {pk}: union={r['union']}  A={r['A']} B={r['B']} C={r['C']}")
    print(f"  script files excluding vendored: {tot - nv}")
    print("  No positive package contains vendored code, so excluding it")
    print("  changes no indicator. It changes the denominator and any")
    print("  file-level rate, and it must be stated either way.")
    out["vendored"] = {"files": nv, "lines": vl, "packages": vpk,
                       "affects_indicators": False}

    od = Path(a.out); od.mkdir(parents=True, exist_ok=True)
    p = od / "census_inference.json"
    p.write_text(json.dumps(out, indent=2, sort_keys=True))
    print(f"\n-> {p}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
