"""Position-only evidence: for every (confirmed sighting of a thief, ledger man) pair in the v100 natural-mix logs,
is the ledger man that very thief?  By distance from the ledger man's last place and seconds since."""
import json, collections
rows = json.load(open("/tmp/claude-0/-workspace/744727d2-6cd3-4ff2-b757-b358276d31e1/scratchpad/ident_rows.json"))
DB = ((0, 2), (2, 4), (4, 7), (7, 12), (12, 20), (20, 35), (35, 60), (60, 1e9))
TB = ((0, 5), (5, 20), (20, 60), (60, 150), (150, 1e9))
for night in (False, True):
    T = collections.defaultdict(lambda: [0, 0])
    for x in rows:
        if x["night"] != night or not isinstance(x["true"], int) or not x["cands"]: continue
        for c in x["cands"]:
            k, dist, dt = c[0], c[2], c[3]
            if k >= len(x["led"]) or x["led"][k] is None: continue
            same = x["led"][k] == x["true"]
            db = next(i for i, (lo, hi) in enumerate(DB) if lo <= dist < hi)
            tb = next(i for i, (lo, hi) in enumerate(TB) if lo <= dt < hi)
            T[(db, tb)][0 if same else 1] += 1
    print("====", "NIGHT" if night else "DAY", "(same man / another man), rows: metres from the ledger man's last place; columns: seconds since he was last seen")
    print("            " + "".join(f"{lo:>6.0f}-{hi if hi < 1e8 else 999:<4.0f}s     " for lo, hi in TB) + "   all")
    for i, (lo, hi) in enumerate(DB):
        tot = [sum(T[(i, j)][0] for j in range(len(TB))), sum(T[(i, j)][1] for j in range(len(TB)))]
        print(f"  {lo:>3.0f}-{hi if hi < 1e8 else 999:<4.0f}m  " + "".join(f"{T[(i, j)][0]:5d}/{T[(i, j)][1]:<5d} {100.0 * T[(i, j)][0] / max(1, sum(T[(i, j)])):3.0f}%  " for j in range(len(TB)))
              + f"  {tot[0]:5d}/{tot[1]:<5d} {100.0 * tot[0] / max(1, sum(tot)):3.0f}%")
