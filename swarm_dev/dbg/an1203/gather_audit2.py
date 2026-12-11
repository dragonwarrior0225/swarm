"""Per never-reported man lost to wrong holds (v100 logs): did a look of his join the held man's file by a gather, was
that before or after his first wrong hold, on which kind of track (the reporter's own or a held one), at which look
distance, and how many close-ups of him came after it (chances lost).   python gather_audit2.py [day|night]"""
import json, glob, os, sys, collections
os.chdir("/root/swarm_dev")
when = sys.argv[1] if len(sys.argv) > 1 else "day"
seen = set(); out = collections.Counter(); first_d = []; later = []; kinds = collections.Counter()
him_by = collections.defaultdict(collections.Counter)
nmen = 0
for d in ("a100", "f5_v100", "f6_v100"):
    for f in sorted(glob.glob(f"c40/{d}/*.json")):
        s = os.path.basename(f)
        if s in seen: continue
        seen.add(s)
        r = json.load(open(f))
        if r["night"] != (when == "night") or r["threats"] < 2: continue
        led = [(q.get("who") or {}).get("thief") for q in r["truth_reports"]]
        got = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q.get("who")}
        held, kind, nrep = {}, {}, 0
        ev = collections.defaultdict(list)          # thief -> events (t, what, ...)
        for x in r["reads"]:
            tr = x.get("track"); k = x.get("true")
            if x.get("report"):
                held[tr] = nrep; kind[tr] = "reporter"; nrep += 1; continue
            if isinstance(x.get("who"), int):
                j = x["who"]
                if isinstance(k, int) and j < len(led) and led[j] is not None and led[j] != k:
                    ev[k].append((x["t"], "wrong hold", j, x.get("why")))
                elif isinstance(k, int):
                    ev[k].append((x["t"], "right hold", j, x.get("why")))
                if held.get(tr) != j: kind[tr] = "held"
                held[tr] = j; continue
            if "gather_d" in x:
                j = held.get(tr)
                if j is None or j >= len(led) or led[j] is None: continue
                b = "<.5" if x["gather_d"] < 0.5 else "<.75" if x["gather_d"] < 0.75 else "<1" if x["gather_d"] < 1.0 else ">=1"
                if isinstance(k, int) and k != led[j]:
                    ev[k].append((x["t"], "joined" if x["gather_d"] < 1.0 else "gather refused", j, kind.get(tr), x["gather_d"]))
                elif k == led[j]:
                    him_by[kind.get(tr)][b] += 1
            elif isinstance(k, int) and x.get("p", 0) >= 0.6:
                ev[k].append((x["t"], "close-up", None, x.get("why")))
        for k in range(r["threats"]):
            if k in got: continue
            E = ev.get(k, [])
            wh = [e for e in E if e[1] == "wrong hold"]
            jn = [e for e in E if e[1] == "joined"]
            if not wh and not jn: continue
            nmen += 1
            if not jn: out["wrong holds, file never got his look"] += 1; continue
            t_j = jn[0][0]
            before = [e for e in wh if e[0] < t_j]
            out[("his look joined a file AFTER his first wrong hold" if before else "his look joined a file BEFORE any wrong hold (track hop)")] += 1
            kinds[(jn[0][3], "<.5" if jn[0][4] < 0.5 else "<.75" if jn[0][4] < 0.75 else "<1")] += 1
            first_d.append(jn[0][4])
            later.append(sum(1 for e in E if e[0] > t_j and e[1] in ("wrong hold", "close-up", "joined")))
print(when, "never-reported men with a wrong hold or a look in another man's file:", nmen)
for k, v in out.items(): print("   ", v, k)
print("first joining look: track kind x look distance:", dict(kinds))
print("close-ups of him after his look joined (chances lost): ", sorted(later))
print("gathered looks of the right man by track kind and look distance:", {k: dict(v) for k, v in him_by.items()})
