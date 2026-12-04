#!/usr/bin/env python3
"""freeze_deposit.py — record exactly what was published, so drift is visible.

WHY THIS EXISTS, AND IT IS NOT THE SAME AS make_public_deposit.py --check
------------------------------------------------------------------------
`make_public_deposit.py --check` answers "is public/ what the builder
would build right now". That is freshness. It cannot answer the question
that matters after submission: **is the tree still what the reader can
download from the DOI.** Those come apart the first time anything in
`code/` changes, and this paper's §8 reports that no deposit in a
40-package sample asserts a checksum over an input. A paper that says so
and then publishes a deposit it cannot identify later has the same hole.

So the freeze is a separate record, written once per published version:
every file, its sha256 and its size, plus one digest over the whole tree.
After that, `--check` says whether the tree still matches what was
published, and names the files that differ.

WHAT A MISMATCH MEANS
---------------------
Not necessarily an error. It means the working tree and the published
version have diverged, and one of two things has to happen: either the
change belongs in a new published version, or it does not belong in the
deposit. What must not happen is that nobody can tell.

The frozen record carries no DOI until there is one. `--set-doi` writes
it after the upload, because a DOI asserted before the deposit exists is
a fabricated identifier, which this project has already made once.

  python3 freeze_deposit.py --freeze          write the record
  python3 freeze_deposit.py --check           compare the tree to it
  python3 freeze_deposit.py --set-doi 10.x/y  record the DOI after upload
"""

import argparse
import hashlib
import json
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PUBLIC = ROOT / "public"
RECORD = ROOT / "DEPOSIT_FROZEN.json"


def scan(dest: Path) -> dict:
    files = {}
    for p in sorted(dest.rglob("*")):
        if not p.is_file():
            continue
        rel = str(p.relative_to(dest)).replace("\\", "/")
        b = p.read_bytes()
        files[rel] = {"sha256": hashlib.sha256(b).hexdigest(),
                      "bytes": len(b)}
    tree = hashlib.sha256()
    for rel, d in files.items():
        tree.update(rel.encode())
        tree.update(bytes.fromhex(d["sha256"]))
    return {"n_files": len(files), "tree_sha256": tree.hexdigest(),
            "files": files}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--public", default=str(PUBLIC))
    ap.add_argument("--freeze", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--set-doi", default="")
    a = ap.parse_args()
    dest = Path(a.public)

    if a.set_doi:
        if not RECORD.exists():
            print("FAIL: nothing frozen, so there is nothing to attach a "
                  "DOI to", file=sys.stderr)
            return 1
        rec = json.loads(RECORD.read_text())
        rec["doi"] = a.set_doi
        rec["doi_recorded"] = date.today().isoformat()
        RECORD.write_text(json.dumps(rec, indent=2), encoding="utf-8")
        print(f"OK: recorded DOI {a.set_doi} against tree "
              f"{rec['tree_sha256'][:16]}")
        return 0

    if a.freeze:
        if not dest.exists():
            print("FAIL: no public deposit to freeze", file=sys.stderr)
            return 1
        rec = scan(dest)
        rec["frozen"] = date.today().isoformat()
        rec["doi"] = None
        rec["note"] = ("The published version of the deposit. A DOI is "
                       "attached by --set-doi after the upload, not "
                       "before it.")
        RECORD.write_text(json.dumps(rec, indent=2), encoding="utf-8")
        print(f"OK: froze {rec['n_files']} files, tree "
              f"{rec['tree_sha256'][:16]}")
        return 0

    if not RECORD.exists():
        print("OK: no deposit has been published yet, so there is nothing "
              "to have drifted. This is reported, not passed over.")
        return 0
    rec = json.loads(RECORD.read_text())
    now = scan(dest)
    if now["tree_sha256"] == rec["tree_sha256"]:
        print(f"OK: the tree is the published version "
              f"({rec['n_files']} files, frozen {rec['frozen']}"
              + (f", DOI {rec['doi']}" if rec.get("doi") else
                 ", no DOI yet") + ")")
        return 0
    old, new = rec["files"], now["files"]
    added = sorted(set(new) - set(old))
    gone = sorted(set(old) - set(new))
    changed = sorted(k for k in set(old) & set(new)
                     if old[k]["sha256"] != new[k]["sha256"])
    print(f"FAIL: the tree has drifted from the published version "
          f"(frozen {rec['frozen']})")
    for label, items in (("changed", changed), ("added", added),
                         ("no longer present", gone)):
        for k in items[:12]:
            print(f"  {label}: {k}")
    print("\nThis is not automatically an error. Either the change belongs "
          "in a new published")
    print("version, or it does not belong in the deposit. Re-freeze only "
          "when the deposit is")
    print("republished, because the record's job is to say what the DOI "
          "resolves to.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
