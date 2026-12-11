"""Missed night men who were plain in thermal frames while inside: the state of the agent's track on him at each such
frame (held as a man / dead / zooms / unsure / deferred), his close-ups, and the reports made near that time.
  python plain_missed.py DIRS [MIN_FRAMES]"""
import json, glob, os, sys, collections, math
os.chdir("/root/swarm_dev")
MINF = int(sys.argv[2]) if len(sys.argv) > 2 else 2
tot = collections.Counter()
for d in sys.argv[1].split(","):
    for f in sorted(glob.glob(f"c40/{d}/*.json")):
        r = json.load(open(f))
        if not r["threats"] or not r["night"]: continue
        reps = r["truth_reports"]
        got = {q["who"]["thief"] for q in reps if q["verdict"] == "valid" and q["who"]}
        for k, st in r["stages"].items():
            k = int(k)
            if k in got: continue
            plain = [(wd, m) for wd in r["wide"] if wd["net"] == "thermal" for m in wd["men"]
                     if m[0] == k and m[3] == 1 and len(m) > 7 and m[5] == 0 and m[6] >= 0.80 and m[7] >= 0.5]
            if len(plain) < MINF: continue
            tot["men"] += 1
            states = collections.Counter()
            rows = []
            for wd, m in plain:
                if len(m) > 8:
                    idx, dist, man, zooms, dead, reporter, unsure, deferred, bestp, hits = m[8:18]
                    key = ("held as %s" % man if man is not None else "dead" if dead else "free") + (" unsure%d" % unsure if unsure else "") + (" deferred%d" % deferred if deferred else "") + (" z%d" % zooms)
                else:
                    key = "no track near"
                states[key] += 1
                rows.append((wd["t"], round(m[6], 2), m[1], m[2], round(wd["hag"], 0), key))
            reads = [(x["t"], round(x.get("p", 0), 2), int(bool(x.get("inside"))), x.get("why"), x.get("who") if isinstance(x.get("who"), int) else "", "U" if x.get("unsure") else "", "D" if x.get("deferred") else "", "P" if x.get("partial") else "", round(x.get("dog", 0), 2)) for x in r["reads"] if x.get("true") == k]
            tl = [(row[0], row[2 + k]) for row in r["timeline"] if len(row) > 2 + k and row[2 + k] is not None and row[2 + k][3] == 1]
            first = max(states, key=states.get)
            tot["main state: " + first.split(" z")[0].split(" unsure")[0].split(" deferred")[0].split(" as")[0]] += 1
            print(f"{str(r['seed'])[:8]} man {k} crew {r['threats']} got {sorted(got)} inside {tl[0][0]:.0f}-{tl[-1][0]:.0f} plain frames {len(plain)}  states {dict(states)}")
            print("      frames:", rows[:10])
            print("      reads:", reads[:8])
            print("      reports:", [(q["t"], q["verdict"], (q.get("who") or {}).get("thief")) for q in reps], "treps", len(r.get("treps") or []))
print(dict(tot))
