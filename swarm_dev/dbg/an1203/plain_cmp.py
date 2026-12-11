"""Arm against arm on common night theft seeds: plain thermal frames (>= 0.85, IoU >= .5, inside) per man, in total and
before he first hears the drone; men got / missed by bin; thermal frames and close-ups used.
  python plain_cmp.py DIRS_A DIRS_B"""
import json, glob, os, sys, collections, statistics
os.chdir("/root/swarm_dev")
def load(dirs):
    out = {}
    for d in dirs.split(","):
        for f in glob.glob(f"c40/{d}/*.json"):
            try: r = json.load(open(f))
            except Exception: continue
            if r["night"] and r["threats"]: out[os.path.basename(f)[:-5]] = r
    return out
A, B = load(sys.argv[1]), load(sys.argv[2])
smoke = set(open("c40/smoke140.txt").read().split())
common = sorted(s for s in A if s in B and s not in smoke)
def men(r):
    got = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q.get("who")}
    rows = {}
    for k in range(r["threats"]):
        seq = [(row[0], row[2 + k]) for row in r["timeline"] if len(row) > 2 + k and row[2 + k] is not None]
        ins = [x for x in seq if x[1][3] == 1]
        if not ins: continue
        t_hear = next((t for t, m in ins if m[4] == 1), 1e9)
        fr = [(w["t"], m) for w in r["wide"] if w["net"] == "thermal" for m in w["men"] if m[0] == k and m[3] == 1]
        plain = [t for t, m in fr if len(m) > 7 and m[5] == 0 and m[6] >= 0.85 and m[7] >= 0.5]
        rows[k] = dict(got=k in got, frames=len(fr), plain=len(plain), plain_before=sum(t <= t_hear for t in plain),
                       seen_before=sum(t <= t_hear for t, m in fr), heard=t_hear < 1e8)
    return rows
def b(n): return "0" if n == 0 else "1" if n == 1 else "2-3" if n <= 3 else "4-7" if n <= 7 else "8+"
tot = {}
for name, R in (("A", A), ("B", B)):
    T = collections.Counter(); G = collections.Counter(); M = collections.Counter(); PB = collections.Counter()
    for s in common:
        for k, m in men(R[s]).items():
            T["men"] += 1; T["got"] += m["got"]; T["frames"] += m["frames"]; T["plain"] += m["plain"]; T["plain_before"] += m["plain_before"]
            T["seen_before"] += m["seen_before"] > 0; T["plainseen_before"] += m["plain_before"] > 0
            (G if m["got"] else M)[b(m["plain"])] += 1
            PB[(b(m["plain_before"]), m["got"])] += 1
        T["reads"] += len(R[s]["reads"]); T["reports"] += len(R[s]["truth_reports"]); T["thermal_rows"] += sum(1 for w in R[s]["wide"] if w["net"] == "thermal")
    tot[name] = T
    print(f"{name}: seeds {len(common)} men inside {T['men']} got {T['got']} | thermal frames showing a man {T['frames']} ({T['frames'] / max(1, T['men']):.1f}/man)"
          f" plain {T['plain']} ({T['plain'] / max(1, T['men']):.1f}/man) | before he heard: plain {T['plain_before']} ({T['plain_before'] / max(1, T['men']):.2f}/man),"
          f" men in a thermal frame {T['seen_before']}, plain {T['plainseen_before']} | close-ups {T['reads']} reports {T['reports']}")
    print("    by plain frames: missed", {k: M[k] for k in ("0", "1", "2-3", "4-7", "8+")}, " got", {k: G[k] for k in ("0", "1", "2-3", "4-7", "8+")})
    print("    by plain frames BEFORE hearing (missed/got):", {k: (PB[(k, False)], PB[(k, True)]) for k in ("0", "1", "2-3", "4-7", "8+")})
