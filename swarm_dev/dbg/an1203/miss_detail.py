"""Per missed man (night, never close-upped): his wide frames in short.  python3 miss_detail.py CLASSPREFIX [max] [DIR]"""
import json, sys, os, math, collections
os.chdir("/root/swarm_dev")
S = "/tmp/claude-0/-workspace/744727d2-6cd3-4ff2-b757-b358276d31e1/scratchpad"
pref = sys.argv[1]; MAXP = int(sys.argv[2]) if len(sys.argv) > 2 else 8
D = sys.argv[3] if len(sys.argv) > 3 else "fn_v100"
ex = json.load(open(f"{S}/funnel_ex.json"))
tot = collections.Counter()
for key, lst in ex.items():
    night, c = key.split("|")
    if night != "True" or not c.startswith(pref): continue
    for s, k in lst[:MAXP]:
        r = json.load(open(f"c40/{D}/{s}.json"))
        h = r["hear"].get(str(k), {}); fh = h.get("first_hear") or {}
        tl = [(row[0], row[2 + k], row[1]) for row in r["timeline"] if len(row) > 2 + k and row[2 + k] is not None]
        ins = [x for x in tl if x[1][3] == 1]
        print(f"--- seed {s[:8]} man {k} crew {r['threats']} verdicts {r['verdicts']} | inside {ins[0][0] if ins else None}-{ins[-1][0] if ins else None} s"
              f" | first heard {fh.get('t')} at {fh.get('dist')} m, reaction {fh.get('reaction')}, bolts {fh.get('bolts')}, seen_before {fh.get('seen_before')}")
        st = collections.Counter((x[1][5] or x[1][2]) for x in ins)
        print("    seconds inside by state:", dict(st.most_common(6)), "| min dist to drone while inside", min((x[1][6] for x in ins), default=None))
        fr = [(w, m) for w in r["wide"] for m in w["men"] if m[0] == k]
        line = []
        for w, m in fr:
            d3 = None
            near = min(tl, key=lambda x: abs(x[0] - w["t"])) if tl else None
            rng = round(math.hypot(near[1][0] - w["drone"][0], near[1][1] - w["drone"][1])) if near else None
            det = f"{'P' if m[5]==0 else 'D' if m[5]==1 else '-'}{m[6]:.2f}" if len(m) > 6 else "?"
            trk = f" T{m[8]}:man={m[10]},z={m[11]},dead={m[12]},uns={m[14]},def={m[15]}" if len(m) > 9 else ""
            line.append(f"{w['t']:.1f}{'T' if w['net']=='thermal' else 'c'} {m[1]:.0f}x{m[2]:.0f}{'i' if m[3] else 'o'} r{rng} h{w['hag']:.0f} {det}{trk}")
            tot[(w["net"], "in" if m[3] else "out")] += 1
        for i in range(0, min(len(line), 60), 3):
            print("     " + " | ".join(line[i:i + 3]))
        if len(line) > 60: print("     ...", len(line), "frames")
        reads = [x for x in r["reads"] if x.get("true") == k]
        if reads: print("    reads of him:", [(x["t"], x.get("p"), x.get("who"), x.get("why"), x.get("inside"), x.get("deferred"), x.get("partial"), x.get("unsure")) for x in reads][:8])
print(tot)
