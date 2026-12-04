#!/usr/bin/env python3
"""
rule_battery.py — mechanical tests for name-versus-rule mismatch.

WHY NOT TWO CODERS
------------------
The standard remedy for "the authors audited themselves" is two independent
coders and a kappa. That measures whether two people agreed about a judgment.
It does not make the judgment correct, and it cannot be re-run by a reader.

Most of what "the name does not describe the rule" means is decidable without
judgment. This battery decides those parts mechanically, from the rule's own
source and from the data it produced. Anyone can re-run it and get the same
answer. The residue that is genuinely semantic is reported as a flag for the
reader rather than settled by a verdict.

THE TESTS
---------
  T1  outcome dependence    does the rule read a field the outcome reads?
  T2  branch coverage       does every branch of a disjunctive rule fire?
  T3  single-field identity is the variable a function of one source field?
  T4  variation             does the variable vary at all?
  T5  substring exposure    enumerate what a substring rule actually matched
  T6  derived duplication   is one coded variable a function of another?
  T7  name-field support    do the name's concepts appear in the fields read?

T1, T3, T4, T5, T6 are decisions. T2 is a decision where the branch's inputs
are available. T7 is a FLAG, not a verdict, and is labelled as such.

VALIDATION
----------
The battery is run against the original, superseded coding rules — the ones
whose four defects were found by other means over several months. If it finds
them without being told they exist, it works. If it misses one, that is a
result about the battery and is reported as such.

Usage:
  python3 rule_battery.py --script analysis_main.py --matrix raw_results.csv
"""

import argparse
import ast
import json
import re
import sys
from itertools import combinations
from pathlib import Path

import pandas as pd

OUTCOME = "lethality"


# ---------------------------------------------------------------- static
class RuleGraph:
    """Resolve each returned variable to the set of source fields it reads,
    following assignments through local variables."""

    def __init__(self, fn: ast.FunctionDef):
        self.fn = fn
        self.assign: dict[str, ast.AST] = {}
        self.returned: dict[str, str] = {}
        self._walk()

    def _walk(self):
        for node in self.fn.body:
            for sub in ast.walk(node):
                if isinstance(sub, ast.Assign):
                    for t in sub.targets:
                        if isinstance(t, ast.Name):
                            # later assignment wins only if the earlier one
                            # is not a branch of the same if-chain
                            self.assign.setdefault(t.id, [])
                            self.assign[t.id].append(sub.value)
                elif isinstance(sub, ast.AnnAssign) and isinstance(
                        sub.target, ast.Name):
                    self.assign.setdefault(sub.target.id, []).append(sub.value)
            if isinstance(node, ast.Return) and isinstance(node.value,
                                                           ast.Dict):
                for k, v in zip(node.value.keys, node.value.values):
                    if isinstance(k, ast.Constant) and isinstance(v, ast.Name):
                        self.returned[k.value] = v.id
                    elif isinstance(k, ast.Constant):
                        self.returned[k.value] = ast.dump(v)[:0] or None

    @staticmethod
    def _fields(node) -> set:
        out = set()
        for s in ast.walk(node):
            if isinstance(s, ast.Call):
                f = s.func
                if isinstance(f, ast.Attribute) and f.attr == "get" and \
                        isinstance(f.value, ast.Name) and f.value.id == "row":
                    if s.args and isinstance(s.args[0], ast.Constant):
                        out.add(s.args[0].value)
            if isinstance(s, ast.Subscript) and isinstance(s.value, ast.Name) \
                    and s.value.id == "row":
                if isinstance(s.slice, ast.Constant):
                    out.add(s.slice.value)
        return out

    def _names(self, node) -> set:
        return {s.id for s in ast.walk(node) if isinstance(s, ast.Name)}

    def resolve(self, local: str, seen=None) -> set:
        """Transitive set of source fields feeding this local."""
        seen = seen or set()
        if local in seen or local not in self.assign:
            return set()
        seen.add(local)
        fields = set()
        for expr in self.assign[local]:
            fields |= self._fields(expr)
            for n in self._names(expr):
                if n != local:
                    fields |= self.resolve(n, seen)
        return fields

    def exprs(self, local: str):
        return self.assign.get(local, [])


def find_fn(src: str, name: str):
    for node in ast.walk(ast.parse(src)):
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return node
    return None


def substring_rules(fn) -> dict:
    """Locate `any(k in HAYSTACK for k in [...])` and record the literals."""
    found = {}
    for node in ast.walk(fn):
        if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "any":
            if node.args and isinstance(node.args[0], ast.GeneratorExp):
                g = node.args[0]
                lits = []
                for comp in g.generators:
                    if isinstance(comp.iter, (ast.List, ast.Tuple)):
                        lits = [e.value for e in comp.iter.elts
                                if isinstance(e, ast.Constant)]
                hay = ""
                if isinstance(g.elt, ast.Compare) and g.elt.comparators:
                    hay = ast.unparse(g.elt.comparators[0])
                if lits:
                    found.setdefault(hay, []).append(lits)
    return found


class _Vectorise(ast.NodeTransformer):
    """Rewrite `a and b` / `a or b` as `(a) & (b)` / `(a) | (b)`.

    Python's `and`/`or` call __bool__, which a pandas Series refuses. The
    first version of this battery returned 'n/a' for exactly the branch the
    study most needed — `agent_class == 2 and tgt_sel <= 1`, the disjunct
    that never fires. A test that silently reports 'could not evaluate' on
    its own target is worse than no test.
    """

    def visit_BoolOp(self, node):
        self.generic_visit(node)
        op = ast.BitAnd() if isinstance(node.op, ast.And) else ast.BitOr()
        cur = node.values[0]
        for nxt in node.values[1:]:
            cur = ast.BinOp(left=cur, op=op, right=nxt)
        return ast.copy_location(cur, node)


def vectorise(text: str) -> str:
    return ast.unparse(_Vectorise().visit(ast.parse(text, mode="eval")))


def top_disjuncts(expr) -> list:
    """The top-level OR branches of a rule, as source text."""
    if isinstance(expr, ast.IfExp):
        expr = expr.test
    if isinstance(expr, ast.BoolOp) and isinstance(expr.op, ast.Or):
        return [ast.unparse(v) for v in expr.values]
    return []


# ---------------------------------------------------------------- data
def functional_dep(a: pd.Series, b: pd.Series) -> bool:
    """Is b a deterministic function of a? (each value of a maps to one b)"""
    return a.groupby(a.astype(str)).ngroups == \
        pd.DataFrame({"a": a.astype(str), "b": b.astype(str)}) \
          .drop_duplicates().shape[0]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--script", required=True)
    ap.add_argument("--matrix", required=True)
    ap.add_argument("--fn", default="code_acciterror")
    ap.add_argument("--out", default="../out/battery")
    a = ap.parse_args()

    src = Path(a.script).read_text(encoding="utf-8", errors="replace")
    fn = find_fn(src, a.fn)
    if fn is None:
        print(f"FATAL: no function {a.fn}", file=sys.stderr)
        return 2
    g = RuleGraph(fn)
    m = pd.read_csv(a.matrix)
    vs = [c for c in m.columns if re.match(r"^v\d\d_", c)]
    results, flags = {}, []

    print("=" * 76)
    print(f"RULE BATTERY — {Path(a.script).name}:{a.fn}  |  "
          f"matrix {Path(a.matrix).name}, N={len(m)}")
    print("=" * 76)
    print(f"  variables returned: {len(g.returned)}  coded variables: {len(vs)}")

    # ---- outcome field set
    out_local = g.returned.get(OUTCOME)
    out_fields = g.resolve(out_local) if out_local else set()
    print(f"\n  outcome '{OUTCOME}' reads: {sorted(out_fields)}")

    # ---------------------------------------------------------- T1
    print("\n" + "-" * 76)
    print("T1  OUTCOME DEPENDENCE — rule reads a field the outcome reads")
    print("-" * 76)
    t1 = []
    for v in vs:
        loc = g.returned.get(v)
        f = g.resolve(loc) if loc else set()
        shared = f & out_fields
        results.setdefault(v, {})["fields_read"] = sorted(f)
        results[v]["t1_shared_with_outcome"] = sorted(shared)
        if shared:
            t1.append((v, sorted(shared), sorted(f)))
    for v, sh, f in t1:
        print(f"  [FLAG] {v:30s} shares {sh}   (reads {f})")
    if not t1:
        print("  none")

    # ---------------------------------------------------------- T2
    print("\n" + "-" * 76)
    print("T2  BRANCH COVERAGE — does every OR branch of a rule fire?")
    print("-" * 76)
    # branches whose inputs are present in the matrix can be evaluated
    env = {c: m[c] for c in m.columns}
    env.update({"nkill": m["nkill"], "nwound": m["nwound"]})
    alias = {"agent_class": "v01_agent_class", "tgt_sel": "v10_target_selectivity",
             "delivery": "v02_delivery_complexity", "claimed": "v08_claimed_responsibility",
             "mc_intent": "v22_mass_casualty_intent", "in_campaign": "v15_campaign_attacks",
             "actor_type": "v05_actor_type", "coord_attack": "v09_coordinated_attack",
             "ideol": "v21_ideological_motivation"}
    for k, col in alias.items():
        if col in m.columns:
            env[k] = m[col]
    t2 = []
    for v in vs:
        loc = g.returned.get(v)
        for expr in g.exprs(loc or ""):
            ds = top_disjuncts(expr)
            if len(ds) < 2:
                continue
            # A branch that fires but never fires ALONE contributes nothing.
            # Bare firing counts are the wrong measure: v22's agent branch
            # fires twice and adds no positive case, which is the difference
            # between "never fires" (false) and "never decides" (true).
            masks, fired = [], []
            for d in ds:
                try:
                    r = eval(vectorise(d), {"__builtins__": {}}, env)  # noqa: S307
                    mk = pd.Series(r).fillna(False).astype(bool)
                    masks.append(mk)
                    fired.append(int(mk.sum()))
                except Exception:
                    masks.append(None)
                    fired.append(None)
            unique = []
            for i, mk in enumerate(masks):
                if mk is None:
                    unique.append(None); continue
                others = [o for j, o in enumerate(masks)
                          if j != i and o is not None]
                if others:
                    any_other = others[0]
                    for o in others[1:]:
                        any_other = any_other | o
                    unique.append(int((mk & ~any_other).sum()))
                else:
                    unique.append(int(mk.sum()))
            t2.append((v, ds, fired, unique))
            break
    for v, ds, fired, unique in t2:
        dead = [i for i, n in enumerate(unique) if n == 0]
        mark = "NEVER DECIDES" if dead else "ok"
        print(f"  [{mark:^13s}] {v}")
        for d, n, u in zip(ds, fired, unique):
            print(f"        fires {('n/a' if n is None else n):>5}   "
                  f"decides alone {('n/a' if u is None else u):>5}   {d}")
        results.setdefault(v, {})["t2_branch_fires"] = fired
        results[v]["t2_branch_decides_alone"] = unique
        results[v]["t2_branches"] = ds
    if not t2:
        print("  no multi-branch rules evaluable from the matrix")

    # ---------------------------------------------------------- T3
    print("\n" + "-" * 76)
    print("T3  SINGLE-FIELD IDENTITY — variable is a function of one field")
    print("-" * 76)
    srcs = [c for c in ("year", "country", "gname", "agent_label",
                        "nkill", "nwound") if c in m.columns]
    # Functional dependence is vacuous for a source value that appears
    # once. The discriminator is therefore consistency across source values
    # with at least two rows, and how many rows those groups cover.
    #
    # A rows-per-value threshold was tried first and was wrong in exactly
    # the case that mattered: it demoted v14 = f(country) — the known
    # defect — to "weak", because 55 countries over 203 rows is 3.7 rows
    # each. Counting informative groups puts it back where it belongs.
    def informative(src_col, tgt_col):
        g = pd.DataFrame({"s": m[src_col].astype(str),
                          "t": m[tgt_col].astype(str)})
        sizes = g.groupby("s").size()
        multi = sizes[sizes >= 2]
        if len(multi) == 0:
            return None
        sub = g[g.s.isin(multi.index)]
        if not sub.groupby("s").t.nunique().eq(1).all():
            return None
        return int(len(multi)), int(multi.sum())

    t3 = []
    for v in vs:
        if m[v].nunique() < 2:
            continue
        for s in srcs:
            r = informative(s, v)
            if r:
                t3.append((v, s, r[0], r[1]))
    t3.sort(key=lambda r: -r[3])
    for v, s, ng, nr in t3:
        cov = nr / len(m)
        print(f"  [FLAG] {v:30s} = f('{s}')   consistent across {ng:>3} "
              f"multi-row groups covering {nr:>4} rows ({cov:.0%})")
        results.setdefault(v, {}).setdefault("t3_determined_by", []).append(
            {"field": s, "informative_groups": ng, "rows_covered": nr})
    if not t3:
        print("  none")

    # ---------------------------------------------------------- T4
    print("\n" + "-" * 76)
    print("T4  VARIATION")
    print("-" * 76)
    for v in vs:
        vc = m[v].value_counts(normalize=True)
        modal = float(vc.iloc[0])
        results.setdefault(v, {})["t4_modal_share"] = round(modal, 4)
        results[v]["t4_distinct"] = int(m[v].nunique())
        if m[v].nunique() == 1:
            print(f"  [CONSTANT] {v:30s} single value {m[v].iloc[0]}")
        elif modal >= 0.95:
            print(f"  [NEAR-CONST] {v:28s} modal share {modal:.1%} "
                  f"({m[v].nunique()} values)")

    # ---------------------------------------------------------- T5
    print("\n" + "-" * 76)
    print("T5  SUBSTRING EXPOSURE — what the match lists actually contain")
    print("-" * 76)
    subs = substring_rules(fn)
    for hay, lists in subs.items():
        for lits in lists:
            print(f"  haystack {hay!r}")
            print(f"    literals {lits}")
            if hay == "gname" and "gname" in m.columns:
                names = m["gname"].astype(str)
                for lit in lits:
                    hit = sorted(set(names[names.str.lower()
                                           .str.contains(re.escape(lit),
                                                         na=False)]))
                    if hit:
                        print(f"    {lit!r:18s} matched {len(hit)} distinct "
                              f"names: {hit}")
    results["_substring_rules"] = {k: v for k, v in subs.items()}

    # ---------------------------------------------------------- T6
    print("\n" + "-" * 76)
    print("T6  DERIVED DUPLICATION — one coded variable determines another")
    print("-" * 76)
    t6 = []
    for x, y in combinations(vs, 2):
        if m[x].nunique() == 1 or m[y].nunique() == 1:
            continue
        xy, yx = functional_dep(m[x], m[y]), functional_dep(m[y], m[x])
        if xy and yx:
            t6.append((x, y, f"{x} and {y} are equivalent"))
        elif xy:
            t6.append((x, y, f"{x} determines {y}"))
        elif yx:
            t6.append((x, y, f"{y} determines {x}"))
    for x, y, how in t6:
        print(f"  [FLAG] {how}")
    if not t6:
        print("  none")
    results["_duplication"] = [[x, y, h] for x, y, h in t6]

    # ---------------------------------------------------------- T7
    print("\n" + "-" * 76)
    print("T7  NAME-FIELD SUPPORT — a FLAG for the reader, not a verdict")
    print("-" * 76)
    STOP = {"v", "of", "the", "level", "type", "class", "score", "index",
            "attack", "attacks", "evidence", "intent", "pattern"}
    for v in vs:
        toks = [t for t in re.split(r"[_\d]+", v) if t and t not in STOP]
        f = results.get(v, {}).get("fields_read", [])
        ftoks = set()
        for x in f:
            ftoks |= set(re.split(r"[_\d]+", x.lower()))
        missing = [t for t in toks
                   if not any(t.startswith(ft[:4]) or ft.startswith(t[:4])
                              for ft in ftoks if len(ft) >= 3)]
        results.setdefault(v, {})["t7_unsupported_name_tokens"] = missing
        if missing and f:
            print(f"  [FLAG] {v:30s} name promises {missing}")
            print(f"         but the rule reads only {f}")

    # ---------------------------------------------------------- summary
    print("\n" + "=" * 76)
    print("SUMMARY — variables flagged by at least one decision test")
    print("=" * 76)
    for v in vs:
        r = results.get(v, {})
        hits = []
        if r.get("t1_shared_with_outcome"):
            hits.append("T1 outcome-dependent")
        if r.get("t2_branch_decides_alone") and \
                0 in (r["t2_branch_decides_alone"] or []):
            hits.append("T2 branch never decides")
        if r.get("t3_determined_by"):
            hits.append("T3 = f("
                        + ",".join(d["field"] for d in r["t3_determined_by"])
                        + ")")
        if r.get("t4_distinct") == 1:
            hits.append("T4 constant")
        elif (r.get("t4_modal_share") or 0) >= 0.95:
            hits.append("T4 near-constant")
        if hits:
            print(f"  {v:30s} {'; '.join(hits)}")

    od = Path(a.out); od.mkdir(parents=True, exist_ok=True)
    p = od / "rule_battery.json"
    p.write_text(json.dumps(results, indent=2, sort_keys=True, default=str))
    print(f"\n-> {p}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
