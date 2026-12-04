#!/usr/bin/env python3
"""make_digests.py — regenerate DIGESTS.sha256 over the whole tree.

WHY THIS EXISTS
---------------
DIGESTS.sha256 was written once, by hand, and nothing regenerated it and
nothing checked it. By 2026-11-21 it listed 51 files while the tree held 53,
and several listed digests no longer matched their files. A deposited
manifest that does not match its own deposit, with no check that would say
so, is the defect class this project is about; it had it.

  --write   rewrite DIGESTS.sha256 from the tree
  (default) verify, exit 1 on any mismatch, missing or extra entry

Excluded: .git, DIGESTS.sha256 itself, __pycache__, and the fetched corpus
under out/census/packages (third-party material, covered by its own
MANIFEST.sha256.json per package).
"""
import argparse
import hashlib
import sys
from pathlib import Path

SKIP_DIRS = {".git", "__pycache__", ".ipynb_checkpoints"}
SKIP_PREFIX = ("out/census/packages/",)
SELF = "DIGESTS.sha256"


def tree_files(root: Path):
    out = []
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(root).as_posix()
        if any(d in p.relative_to(root).parts for d in SKIP_DIRS):
            continue
        if rel == SELF or rel.startswith(SKIP_PREFIX):
            continue
        out.append((rel, hashlib.sha256(p.read_bytes()).hexdigest()))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(Path(__file__).resolve().parent.parent))
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    root = Path(a.root)
    man = root / SELF
    cur = tree_files(root)

    if a.write:
        man.write_text("".join(f"{d}  {r}\n" for r, d in cur), encoding="utf-8")
        print(f"wrote {SELF}: {len(cur)} files")
        return 0

    if not man.exists():
        print(f"FAIL {SELF} missing", file=sys.stderr)
        return 1
    rec = {}
    for line in man.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        d, _, r = line.partition("  ")
        rec[r.strip()] = d.strip()
    have = dict(cur)
    missing = sorted(set(have) - set(rec))
    extra = sorted(set(rec) - set(have))
    changed = sorted(r for r in set(rec) & set(have) if rec[r] != have[r])
    for label, items in (("in the tree, not in the manifest", missing),
                         ("in the manifest, not in the tree", extra),
                         ("digest does not match", changed)):
        if items:
            print(f"  {label}: {len(items)}")
            for r in items[:12]:
                print(f"    {r}")
    bad = missing or extra or changed
    print(f"{'FAIL' if bad else 'OK'}: {len(have)} files in tree, "
          f"{len(rec)} in manifest")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
