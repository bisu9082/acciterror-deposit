#!/usr/bin/env python3
"""
census_fetch.py — fix the frame, draw the sample, fetch the packages.

Implements steps 1-3 of ../CENSUS_PREREGISTRATION.md. The classification is
a separate script on purpose: a reader who has the packages can re-run the
classification without re-running the fetch, and the fetch is the part that
rots as repositories change.

Standard library only. No pip install. Polite by default (1 s between
requests); do not lower it.

THREE MODES, run in this order
------------------------------
  # 1. resolve the journal collections, confirm which one meets the
  #    pre-registered eligibility condition (>= 60 datasets, 2023-2024)
  python3 census_fetch.py --find

  # 2. fix the frame: build the ordered eligible list and the seeded draw.
  #    Writes frame.json. Does NOT download anything.
  python3 census_fetch.py --frame <alias> --out ./census

  # 3. fetch the drawn packages
  python3 census_fetch.py --fetch ./census

Then classify:
  python3 census_input_assertions.py --packages ./census/packages \
                                     --out ./census/result

WHAT IT RECORDS, because the pre-registration requires it
---------------------------------------------------------
  * the full ordered eligible list, before the draw
  * the seed and the drawn indices
  * every package that could not be downloaded, as UNAVAILABLE -- never
    silently replaced
  * every package replaced for being data-only, with a count
  * a manifest with the SHA-256 of every file written
"""

import argparse
import hashlib
import json
import random
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

BASE = "https://dataverse.harvard.edu"
UA = "acciterror-census/1.0 (research; contact via corresponding author)"
SLEEP = 1.0
SEED = 20261121          # fixed in the pre-registration
TARGET_N = 40
YEARS = (2023, 2024)
MIN_COLLECTION_SIZE = 60

# Fixed in the pre-registration, in this order. The first collection that
# meets the size condition is used.
JOURNALS = [
    "American Journal of Political Science",
    "Political Analysis",
    "Journal of Politics",
    "Quarterly Journal of Political Science",
]

SCRIPT_EXT = {".r", ".rmd", ".py", ".ipynb", ".do", ".ado", ".m", ".jl",
              ".sas", ".sh", ".bash", ".sql", ".f", ".f90", ".cpp"}


def get(url, binary=False, tries=2):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=120) as r:
                data = r.read()
            time.sleep(SLEEP)
            return data if binary else json.loads(data.decode("utf-8"))
        except Exception as e:                       # noqa: BLE001
            last = e
            time.sleep(SLEEP * (i + 2))
    raise RuntimeError(f"{url} -> {last}")


def search(params):
    return get(BASE + "/api/search?" + urllib.parse.urlencode(params))


# ------------------------------------------------------------------ find
def find() -> int:
    print("=" * 72)
    print("RESOLVING COLLECTIONS  (pre-registered order, first match wins)")
    print("=" * 72)
    print("Nothing is downloaded and no package is inspected here.\n")
    for name in JOURNALS:
        print(f"-- {name}")
        try:
            r = search({"q": f'"{name}"', "type": "dataverse",
                        "per_page": 5})
            items = r.get("data", {}).get("items", [])
        except Exception as e:                       # noqa: BLE001
            print(f"   search failed: {e}\n")
            continue
        if not items:
            print("   no collection found\n")
            continue
        for it in items[:3]:
            alias = it.get("identifier") or it.get("name")
            print(f"   candidate alias: {alias!r}  ({it.get('name')})")
            try:
                c = search({"q": "*", "type": "dataset", "subtree": alias,
                            "per_page": 1,
                            "fq": f"dateSort:[{YEARS[0]}-01-01T00:00:00Z "
                                  f"TO {YEARS[1]}-12-31T23:59:59Z]"})
                n = c.get("data", {}).get("total_count", 0)
            except Exception as e:                   # noqa: BLE001
                print(f"      count failed: {e}")
                continue
            ok = n >= MIN_COLLECTION_SIZE
            print(f"      datasets {YEARS[0]}-{YEARS[1]}: {n}  "
                  f"{'MEETS' if ok else 'below'} the "
                  f"{MIN_COLLECTION_SIZE} threshold")
            if ok:
                print(f"\n>>> USE: python3 census_fetch.py --frame {alias} "
                      f"--out ./census")
                print(">>> Then record the choice as amendment 3 in the "
                      "pre-registration, with today's date.")
                return 0
        print()
    print("No collection met the threshold. Fall back to the secondary "
          "frame in the pre-registration and record that.")
    return 1


# ----------------------------------------------------------------- frame
def frame(alias: str, out: Path) -> int:
    out.mkdir(parents=True, exist_ok=True)
    print("=" * 72)
    print(f"FIXING THE FRAME — collection {alias!r}, {YEARS[0]}-{YEARS[1]}")
    print("=" * 72)
    items, start = [], 0
    while True:
        r = search({"q": "*", "type": "dataset", "subtree": alias,
                    "per_page": 100, "start": start,
                    "fq": f"dateSort:[{YEARS[0]}-01-01T00:00:00Z "
                          f"TO {YEARS[1]}-12-31T23:59:59Z]"})
        d = r.get("data", {})
        batch = d.get("items", [])
        items += batch
        total = d.get("total_count", 0)
        print(f"  fetched {len(items)}/{total}")
        start += len(batch)
        if not batch or len(items) >= total:
            break

    # ordered by persistent identifier, ascending, lexicographic
    rows = sorted(
        ({"global_id": it.get("global_id"), "name": it.get("name"),
          "published": it.get("published_at")}
         for it in items if it.get("global_id")),
        key=lambda x: x["global_id"])
    print(f"\n  eligible-by-metadata list: {len(rows)} datasets")
    if len(rows) < TARGET_N:
        print(f"  FATAL: fewer than the target {TARGET_N}", file=sys.stderr)
        return 2

    rng = random.Random(SEED)
    order = list(range(len(rows)))
    rng.shuffle(order)                 # draw order; eligibility checked later

    fr = {"collection": alias, "years": list(YEARS), "seed": SEED,
          "target_n": TARGET_N, "n_ordered": len(rows),
          "ordered_list": rows, "draw_order": order}
    p = out / "frame.json"
    p.write_text(json.dumps(fr, indent=2))
    print(f"  seed {SEED}, draw order fixed")
    print(f"\n-> {p}")
    print("   Deposit this file. It is what makes the draw reproducible.")
    print("   Nothing has been downloaded yet.")
    return 0


# ----------------------------------------------------------------- fetch
def fetch(out: Path) -> int:
    fr = json.loads((out / "frame.json").read_text())
    rows, order = fr["ordered_list"], fr["draw_order"]
    pkgdir = out / "packages"
    pkgdir.mkdir(parents=True, exist_ok=True)
    log_p = out / "fetch_log.json"
    log = json.loads(log_p.read_text()) if log_p.exists() else {
        "drawn": [], "unavailable": [], "data_only_replaced": []}
    done = {d["global_id"] for d in log["drawn"]}
    seen = (done | {d["global_id"] for d in log["unavailable"]}
            | {d["global_id"] for d in log["data_only_replaced"]})

    print("=" * 72)
    print(f"FETCHING — target {fr['target_n']}, have {len(done)}")
    print("=" * 72)

    for idx in order:
        if len(done) >= fr["target_n"]:
            break
        row = rows[idx]
        gid = row["global_id"]
        if gid in seen:
            continue
        print(f"\n[{len(done)+1}/{fr['target_n']}] {gid}")
        try:
            fl = get(BASE + "/api/datasets/:persistentId/versions/:latest/"
                     "files?persistentId=" + urllib.parse.quote(gid))
            files = fl.get("data", [])
        except Exception as e:                       # noqa: BLE001
            print(f"   UNAVAILABLE (file list): {e}")
            log["unavailable"].append({"global_id": gid, "reason": str(e)[:200]})
            seen.add(gid); log_p.write_text(json.dumps(log, indent=2)); continue

        wanted = []
        for f in files:
            df = f.get("dataFile", {})
            nm = df.get("filename") or f.get("label") or ""
            if Path(nm).suffix.lower() in SCRIPT_EXT:
                wanted.append((df.get("id"), nm))
        if not wanted:
            print("   data-only, replaced per the pre-registration")
            log["data_only_replaced"].append({"global_id": gid,
                                              "n_files": len(files)})
            seen.add(gid); log_p.write_text(json.dumps(log, indent=2)); continue

        safe = gid.replace("/", "_").replace(":", "_")
        d = pkgdir / safe
        d.mkdir(parents=True, exist_ok=True)
        got, man = 0, {}
        for fid, nm in wanted:
            if fid is None:
                continue
            try:
                blob = get(f"{BASE}/api/access/datafile/{fid}", binary=True)
            except Exception as e:                   # noqa: BLE001
                print(f"   file {nm}: {e}")
                continue
            tgt = d / Path(nm).name
            tgt.write_bytes(blob)
            man[tgt.name] = hashlib.sha256(blob).hexdigest()
            got += 1
        if got == 0:
            print("   UNAVAILABLE (no file downloaded)")
            log["unavailable"].append({"global_id": gid,
                                       "reason": "all file downloads failed"})
            seen.add(gid); log_p.write_text(json.dumps(log, indent=2)); continue
        (d / "MANIFEST.sha256.json").write_text(json.dumps(man, indent=2))
        print(f"   {got} script files")
        log["drawn"].append({"global_id": gid, "dir": safe, "n_files": got})
        done.add(gid); seen.add(gid)
        log_p.write_text(json.dumps(log, indent=2))

    print("\n" + "=" * 72)
    print(f"  drawn and fetched   {len(log['drawn'])}")
    print(f"  data-only replaced  {len(log['data_only_replaced'])}")
    print(f"  UNAVAILABLE         {len(log['unavailable'])}  "
          f"(reported, not replaced)")
    print("=" * 72)
    print(f"\nNext:\n  python3 census_input_assertions.py "
          f"--packages {pkgdir} --out {out/'result'}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--find", action="store_true")
    ap.add_argument("--frame", metavar="ALIAS")
    ap.add_argument("--fetch", metavar="DIR")
    ap.add_argument("--out", default="./census")
    a = ap.parse_args()
    if a.find:
        return find()
    if a.frame:
        return frame(a.frame, Path(a.out))
    if a.fetch:
        return fetch(Path(a.fetch))
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
