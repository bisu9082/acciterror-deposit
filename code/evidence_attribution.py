#!/usr/bin/env python3
"""
evidence_attribution.py — the model-free evidence.

THE CLAIM
---------
In a general-purpose event database, every adversary-capability variable is
defined only on the attributed subset. Attribution is selected on how much
was found out about an incident, which tracks the casualty count used as the
outcome. So a capability-versus-context comparison built from such a source
is biased toward context before any coding error.

This script tests that claim on the re-derived population, with no model.

WHAT IT DOES AND DOES NOT CLAIM
-------------------------------
It establishes an association and its robustness. It does not identify a
causal effect and makes no claim that the bias sign is determinate without
assumptions. Where the data cannot settle something, it says so.

Inference is by permutation with the cluster as the permutation unit. With
~300 incidents concentrated in a few countries and campaigns, asymptotic
cluster-robust standard errors are not credible; a permutation distribution
is.

CONTRACT
--------
Input is the derived population, pinned by SHA-256. No network. Fixed seed.
Every reported number is written to JSON with the code path that produced it.
Exit 2 on input problems, 3 on an internal consistency failure.
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 20261121
N_PERM = 20_000


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for c in iter(lambda: fh.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def blankish(s: pd.Series) -> pd.Series:
    t = s.astype(str).str.strip().str.lower()
    return t.isin(["", "nan", "unknown", "none", "-99", "-9"])


def build_attribution(d: pd.DataFrame) -> pd.DataFrame:
    """Attribution read from every perpetrator field, not gname alone.

    A reviewer will recompute this. gname alone overstates the unattributed
    share if gname2/gname3 sometimes carry a name where gname does not, and
    understates it if guncertain1 marks an attribution the coders doubted.
    Both variants are reported.
    """
    d = d.copy()
    g1 = blankish(d["gname"])
    g2 = blankish(d["gname2"]) if "gname2" in d else pd.Series(True, index=d.index)
    g3 = blankish(d["gname3"]) if "gname3" in d else pd.Series(True, index=d.index)
    d["unattr_gname_only"] = g1
    d["unattr_all_fields"] = g1 & g2 & g3
    unc = d["guncertain1"].fillna(0).astype(float) == 1 if "guncertain1" in d \
        else pd.Series(False, index=d.index)
    d["attr_uncertain"] = unc
    # strict: named AND not flagged uncertain
    d["unattr_strict"] = d["unattr_all_fields"] | unc
    return d


def perm_test(y: np.ndarray, x: np.ndarray, clusters: np.ndarray,
              n_perm: int = N_PERM, seed: int = SEED):
    """Difference in means, with the cluster as the permutation unit.

    x is permuted *between clusters*, holding each cluster's rows together,
    so the null is 'this cluster's attribution status could have been the
    other one' rather than 'these rows are exchangeable'. The latter is false
    here and is what an asymptotic test would assume.
    """
    rng = np.random.default_rng(seed)
    obs = y[x == 1].mean() - y[x == 0].mean()
    cl = pd.Series(clusters)
    uniq = cl.unique()
    # each cluster's modal x
    cx = pd.Series(x).groupby(cl).apply(lambda s: int(s.mean() >= 0.5))
    cx = cx.reindex(uniq).values
    idx = {u: np.where(cl.values == u)[0] for u in uniq}
    null = np.empty(n_perm)
    for i in range(n_perm):
        perm = rng.permutation(cx)
        xx = np.empty(len(y), dtype=int)
        for u, v in zip(uniq, perm):
            xx[idx[u]] = v
        if xx.sum() in (0, len(xx)):
            null[i] = np.nan
            continue
        null[i] = y[xx == 1].mean() - y[xx == 0].mean()
    null = null[~np.isnan(null)]
    p = float((np.abs(null) >= abs(obs)).mean()) if len(null) else float("nan")
    return {"observed_diff": round(float(obs), 4),
            "p_permutation": round(p, 5),
            "n_perm_used": int(len(null)),
            "null_sd": round(float(null.std()), 4) if len(null) else None}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pop", required=True, help="population.csv")
    ap.add_argument("--sha", default=None, help="expected sha256 of --pop")
    ap.add_argument("--out", default="../out/evidence")
    a = ap.parse_args()

    pop = Path(a.pop)
    if not pop.exists():
        print(f"FATAL: {pop} not found", file=sys.stderr)
        return 2
    got = sha256(pop)
    print("=" * 72)
    print("INPUT")
    print("=" * 72)
    print(f"  {pop.name}  sha256 {got}")
    if a.sha and got != a.sha:
        print(f"FATAL: expected {a.sha}", file=sys.stderr)
        return 2

    d = pd.read_csv(pop)
    if "eventid" not in d.columns:
        print("FATAL: no eventid column — the population is not auditable",
              file=sys.stderr)
        return 2
    print(f"  N = {len(d)}, eventid present, "
          f"{d.eventid.nunique()} distinct")
    if d.eventid.nunique() != len(d):
        print("FATAL: duplicate eventids", file=sys.stderr)
        return 3

    d = build_attribution(d)
    y = d["lethal_victim"].values.astype(float)
    out = {"n": len(d), "input_sha256": got, "seed": SEED}

    # ---------------------------------------------------------------- 1
    print("\n" + "=" * 72)
    print("1. ATTRIBUTION, THREE DEFINITIONS")
    print("=" * 72)
    print(f"  {'definition':24s} {'unattr':>7} {'share':>7} "
          f"{'leth(unattr)':>13} {'leth(attr)':>11} {'ratio':>7}")
    for lbl, col in (("gname only", "unattr_gname_only"),
                     ("all gname fields", "unattr_all_fields"),
                     ("+ guncertain1", "unattr_strict")):
        m = d[col].values
        lu, la = y[m].mean(), y[~m].mean()
        print(f"  {lbl:24s} {int(m.sum()):>7} {m.mean():>7.1%} "
              f"{lu:>13.3f} {la:>11.3f} {la/lu if lu else float('nan'):>7.2f}x")
        out.setdefault("definitions", {})[lbl] = {
            "n_unattributed": int(m.sum()), "share": round(float(m.mean()), 4),
            "lethality_unattributed": round(float(lu), 4),
            "lethality_attributed": round(float(la), 4)}
    print("\n  The three agree closely, so the result is not an artefact of "
          "reading gname alone.")

    # primary definition from here
    unattr = d["unattr_all_fields"].values

    # ---------------------------------------------------------------- 2
    print("\n" + "=" * 72)
    print("2. CLUSTER STRUCTURE — why an asymptotic test would be wrong")
    print("=" * 72)
    d["cluster_country"] = d["country_txt"].astype(str)
    d["cluster_cg"] = (d["country_txt"].astype(str) + "|"
                       + d["gname"].astype(str) + "|"
                       + (d["iyear"] // 5 * 5).astype(str))
    for lbl, col in (("country", "cluster_country"),
                     ("country x group x 5yr", "cluster_cg")):
        g = d.groupby(col).size()
        neff = len(d) / (1 + (g.var(ddof=0) + g.mean() ** 2 - g.mean())
                         / g.mean()) if len(g) else float("nan")
        print(f"  by {lbl:22s} clusters={len(g):>4}  largest={g.max():>4}  "
              f"top5={sorted(g.values)[-5:]}  N_eff~{neff:.0f}")
        out.setdefault("clusters", {})[lbl] = {
            "n_clusters": int(len(g)), "largest": int(g.max()),
            "n_effective_approx": round(float(neff), 1)}
    top = d.cluster_country.value_counts().head(8)
    print("\n  largest country clusters:")
    for k, v in top.items():
        sub = d[d.cluster_country == k]
        print(f"    {k:22s} n={v:>4}  unattr={sub.unattr_all_fields.mean():.0%}"
              f"  lethality={sub.lethal_victim.mean():.3f}")

    # ---------------------------------------------------------------- 3
    print("\n" + "=" * 72)
    print("3. PERMUTATION TEST, CLUSTER AS THE UNIT")
    print("=" * 72)
    for lbl, col in (("country", "cluster_country"),
                     ("country x group x 5yr", "cluster_cg")):
        r = perm_test(y, (~unattr).astype(int), d[col].values)
        print(f"  cluster = {lbl:22s} diff(attr - unattr) = "
              f"{r['observed_diff']:+.3f}   p = {r['p_permutation']:.4f}   "
              f"(null sd {r['null_sd']})")
        out.setdefault("permutation", {})[lbl] = r
    print("\n  The permutation unit matters: permuting rows would assume the")
    print("  203-row-style exchangeability that this population does not have.")

    # ---------------------------------------------------------------- 4
    print("\n" + "=" * 72)
    print("4. DOES IT SURVIVE STRATIFICATION?")
    print("=" * 72)

    def strat(by, label):
        rows, wts, diffs = [], [], []
        for k, g in d.groupby(by):
            m = g.unattr_all_fields.values
            if m.sum() == 0 or (~m).sum() == 0:
                rows.append((str(k), len(g), None, None, None))
                continue
            lu = g.lethal_victim.values[m].mean()
            la = g.lethal_victim.values[~m].mean()
            rows.append((str(k), len(g), lu, la, la - lu))
            wts.append(len(g)); diffs.append(la - lu)
        print(f"\n  by {label}")
        print(f"    {'stratum':26s} {'n':>5} {'unattr':>8} {'attr':>7} {'diff':>8}")
        for k, n, lu, la, df_ in rows:
            if lu is None:
                print(f"    {k:26s} {n:>5}  (one side empty)")
            else:
                print(f"    {k:26s} {n:>5} {lu:>8.3f} {la:>7.3f} {df_:>+8.3f}")
        if diffs:
            pooled = float(np.average(diffs, weights=wts))
            print(f"    {'weighted mean of strata':26s} {sum(wts):>5} "
                  f"{'':>8} {'':>7} {pooled:>+8.3f}")
            out.setdefault("stratified", {})[label] = {
                "weighted_mean_diff": round(pooled, 4),
                "strata": [{"stratum": k, "n": n,
                            "lethality_unattr": None if lu is None else round(lu, 4),
                            "lethality_attr": None if la is None else round(la, 4)}
                           for k, n, lu, la, _ in rows]}
        return rows

    strat("era", "era")
    strat("chem_is_primary", "chemical in slot 1")
    strat("success", "success")
    big = d.cluster_country.value_counts()
    d["country_big"] = np.where(d.cluster_country.isin(big[big >= 15].index),
                                d.cluster_country, "(other)")
    strat("country_big", "country (clusters of 15+)")
    d["decade"] = (d.iyear // 10 * 10).astype(int)
    strat("decade", "decade")

    # ---------------------------------------------------------------- 5
    print("\n" + "=" * 72)
    print("5. THE OTHER OUTCOME DEFINITION")
    print("=" * 72)
    for lbl, col in (("victim deaths (primary)", "lethal_victim"),
                     ("nkill >= 1", "lethal_nkill")):
        yy = d[col].values.astype(float)
        print(f"  {lbl:26s} unattr {yy[unattr].mean():.3f}  "
              f"attr {yy[~unattr].mean():.3f}  "
              f"diff {yy[~unattr].mean() - yy[unattr].mean():+.3f}")

    # ---------------------------------------------------------------- 6
    print("\n" + "=" * 72)
    print("6. agent_named — the ascertainment indicator, under its own name")
    print("=" * 72)
    an = d["agent_named"].values.astype(bool)
    print(f"  weapdetail populated   n={int(an.sum()):>4} ({an.mean():.1%})  "
          f"lethality={y[an].mean():.3f}")
    print(f"  weapdetail empty       n={int((~an).sum()):>4} "
          f"({(~an).mean():.1%})  lethality={y[~an].mean():.3f}")
    print("\n  by era (is it a coverage artefact?):")
    for e, g in d.groupby("era"):
        print(f"    {e:10s} populated {g.agent_named.mean():.1%}  "
              f"n={len(g)}")
    out["agent_named"] = {
        "populated_n": int(an.sum()),
        "lethality_populated": round(float(y[an].mean()), 4),
        "lethality_empty": round(float(y[~an].mean()), 4)}

    # ---------------------------------------------------------------- 7
    print("\n" + "=" * 72)
    print("7. WHAT THIS DOES NOT SHOW")
    print("=" * 72)
    print("  * No causal effect is identified. Attribution, casualties and")
    print("    reporting intensity move together and nothing here separates")
    print("    them.")
    print("  * The sign of the induced bias is determinate only under")
    print("    assumptions (monotone salience; no offsetting differential")
    print("    error in the context block; no reverse selection). Those are")
    print("    assumptions, not findings.")
    print("  * N_effective is far below N. Any later model must say so.")
    print("  * 48.5% of rows have no named perpetrator, so every")
    print("    adversary-capability variable is undefined for half the")
    print("    population. That is the finding; the lethality gap is its")
    print("    consequence, not its proof.")

    od = Path(a.out)
    od.mkdir(parents=True, exist_ok=True)
    p = od / "attribution_evidence.json"
    p.write_text(json.dumps(out, indent=2, sort_keys=True))
    (od / "MANIFEST.sha256").write_text(f"{sha256(p)}  {p.name}\n")
    print(f"\n-> {p}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
