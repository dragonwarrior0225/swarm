"""Gathered looks of v100 (extra close-ups of a reported man's track that join his file of looks): whose look was it
really?  A look of ANOTHER man joining the file makes that man "him" for good.  Per gather read: truth of the box vs the
thief behind the ledger man the track held (rebuilt from the reads in order), by look distance to the file.
Then: wrong holds ("look"/"close look" onto ledger man j although the box was thief X) that came AFTER a look of X had
joined j's file.   python gather_audit.py [day|night]"""
import json, glob, os, sys, collections
os.chdir("/root/swarm_dev")
when = sys.argv[1] if len(sys.argv) > 1 else "day"
BINS = (0.25, 0.5, 0.75, 1.0)
def b(v): return sum(v >= e for e in BINS)
tab = collections.defaultdict(collections.Counter)
wrong = collections.Counter(); seeds = 0; missed_behind = collections.Counter()
seen = set()
ex = []
for d in ("a100", "f5_v100", "f6_v100"):
    for f in sorted(glob.glob(f"c40/{d}/*.json")):
        s = os.path.basename(f)
        if s in seen: continue
        seen.add(s)
        r = json.load(open(f))
        if r["night"] != (when == "night") or r["threats"] < 2: continue
        seeds += 1
        led = [(q.get("who") or {}).get("thief") for q in r["truth_reports"]]          # ledger id -> thief (None: bad box)
        got = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q.get("who")}
        held = {}                    # track -> ledger man
        nrep = 0
        joined = collections.defaultdict(set)      # ledger man -> thieves whose looks joined his file by a gather
        for x in r["reads"]:
            tr = x.get("track")
            if x.get("report"):
                held[tr] = nrep; nrep += 1
                continue
            if isinstance(x.get("who"), int):
                j = x["who"]; k = x.get("true")
                if isinstance(k, int) and j < len(led) and led[j] is not None and led[j] != k:
                    key = "after a look of his joined that file" if k in joined[j] else "file clean of him"
                    wrong[key] += 1
                    if k not in got: missed_behind[key] += 1
                held[tr] = j
                continue
            if "gather_d" in x:
                j = held.get(tr); k = x.get("true")
                if j is None or j >= len(led): tab["?"][b(x["gather_d"])] += 1; continue
                kind = "him" if k == led[j] else ("another thief" if isinstance(k, int) else "no thief / bad box")
                if led[j] is None: kind = "file of a bad-box report"
                tab[kind][b(x["gather_d"])] += 1
                if x["gather_d"] < 1.0 and isinstance(k, int) and led[j] is not None and k != led[j]:
                    joined[j].add(k)
                    if len(ex) < 12: ex.append((s[:8], x["t"], "ledger", j, "is thief", led[j], "look of thief", k, "d", x["gather_d"]))
print(when, "crew seeds", seeds)
print("gather reads by look distance to the file  (<0.25, 0.25-0.5, 0.5-0.75, 0.75-1.0, >=1.0 = not kept)")
for kind in tab:
    print(f"   {kind:28s}", [tab[kind][i] for i in range(5)])
print("wrong holds:", dict(wrong), " of them the man was never reported:", dict(missed_behind))
for e in ex: print("   ", e)
