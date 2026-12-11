"""Holds of v100 (ident_rows.json): right vs wrong by distance from the ledger man's last place and time since."""
import json, math, collections, sys
rows = json.load(open("/tmp/claude-0/-workspace/744727d2-6cd3-4ff2-b757-b358276d31e1/scratchpad/ident_rows.json"))
def res(x):
    k = x["true"]
    if not isinstance(k, int) or not isinstance(x["who"], int): return None
    j = x["led"][x["who"]] if x["who"] < len(x["led"]) else "?"
    if j == k: return "right"
    if j is None: return "phantom"
    return "wrongM" if not x["got"] else "wrongL"
DB = ((0, 3), (3, 6), (6, 12), (12, 25), (25, 50), (50, 1e9))
TB = ((0, 5), (5, 20), (20, 60), (60, 150), (150, 1e9))
for night in (False, True):
    for why in ("close look", "look"):
        T = collections.defaultdict(collections.Counter)
        for x in rows:
            if x["night"] != night or x["why"] != why: continue
            r = res(x)
            if r is None: continue
            c = next((c for c in (x["cands"] or []) if c[0] == x["who"]), None)
            if c is None: continue
            dist, dt = c[2], c[3]
            db = next(i for i, (lo, hi) in enumerate(DB) if lo <= dist < hi)
            tb = next(i for i, (lo, hi) in enumerate(TB) if lo <= dt < hi)
            T[(db, tb)][r] += 1
        print("====", "NIGHT" if night else "DAY", why, " cells: right / wrong-missed / wrong-got-later   (rows: metres from his last place; columns: seconds since)")
        print("            " + "".join(f"{lo:>5.0f}-{hi if hi < 1e8 else 999:<5.0f}s    " for lo, hi in TB))
        for i, (lo, hi) in enumerate(DB):
            print(f"  {lo:>3.0f}-{hi if hi < 1e8 else 999:<4.0f}m  " + "".join(f"{T[(i, j)]['right']:5d}/{T[(i, j)]['wrongM']:3d}/{T[(i, j)]['wrongL']:3d}   " for j in range(len(TB))))
