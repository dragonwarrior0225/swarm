"""Offline estimate: thermal-frame reports gated by the PLACE rule (a reported man is only "possibly here" within
min(5 m + 1.2 m/s x dt, 35 m) of where he was last reported/seen) instead of the reach gate (2 m/s x dt + 10 m).
From logs with per-man wide rows: runs of >= 2 plain thermal frames (>= S, IoU >= .5, inside, within 3 s) on a track
holding no man, for
  GAIN: men never reported in the run, at frames where a reported man is within the reach gate (so today's rule blocks)
        but none within the place radius;
  RISK: men already validly reported (the run would be a repeat), same test against the ledger (their own entry included).
Places: the true place of each reported man at his report (the agent's ledger also moves with later sightings of his own
track, which this ignores).   python trep_place.py DIRS [S]"""
import json, glob, os, sys, math, collections
os.chdir("/root/swarm_dev")
S = float(sys.argv[2]) if len(sys.argv) > 2 else 0.85
gain, risk, seeds = [], [], 0
gain_any = 0
for D in sys.argv[1].split(","):
    for f in sorted(glob.glob(f"c40/{D}/*.json")):
        try: r = json.load(open(f))
        except Exception: continue
        if not r["night"] or not r["threats"] or "wide" not in r: continue
        seeds += 1
        reps = [(q["t"], q["who"]["thief"], q["who"]["xy"]) for q in r["truth_reports"] if q["verdict"] == "valid" and q.get("who")]
        t_rep = {k: t for t, k, xy in reps}
        tl = r["timeline"]
        def true_xy(k, t):
            row = min(tl, key=lambda z: abs(z[0] - t))
            return row[2 + k][:2] if len(row) > 2 + k and row[2 + k] is not None else None
        # last sure place of each reported man at time t: his true place at the last time his OWN track (man held) saw him
        seen = collections.defaultdict(list)          # thief -> [(t, xy)] sightings on a track holding a man
        for w in r["wide"]:
            for m in w["men"]:
                if len(m) > 10 and m[10] is not None and m[0] in t_rep and w["t"] >= t_rep[m[0]]:
                    xy = true_xy(m[0], w["t"])
                    if xy is not None: seen[m[0]].append((w["t"], xy))
        for k in range(r["threats"]):
            fr = [(w["t"], m, w["drone"]) for w in r["wide"] if w["net"] == "thermal" for m in w["men"]
                  if m[0] == k and m[3] == 1 and len(m) > 10 and m[5] == 0 and m[6] >= S and m[7] >= 0.5 and m[10] is None]
            runs = [(a, b) for a, b in zip(fr, fr[1:]) if b[0] - a[0] <= 3.0]
            done = False
            for a, b in runs:
                t = b[0]
                if k in t_rep and t >= t_rep[k]:
                    kind = "risk"
                elif k not in t_rep:
                    kind = "gain"
                else:
                    continue                          # before his own report: today's path got him anyway
                xy = true_xy(k, t)
                if xy is None: continue
                led = []
                for tr_, kk, rxy in reps:
                    if tr_ >= t: continue
                    last = [(ts, p) for ts, p in seen[kk] if ts < t]
                    lt, lxy = (last[-1] if last else (tr_, true_xy(kk, tr_) or rxy))
                    led.append((kk, math.hypot(xy[0] - lxy[0], xy[1] - lxy[1]), t - lt))
                if not led:
                    if kind == "gain": gain_any += 1
                    done = True; break                # nobody reported yet: not a gate matter
                gate = any(d <= 2.0 * dt + 10.0 for kk, d, dt in led)
                place = any(d <= min(5.0 + 1.2 * dt, 35.0) for kk, d, dt in led)
                if gate and not place:
                    (gain if kind == "gain" else risk).append((os.path.basename(f)[:8], k, round(t, 1), [(kk, round(d, 1), round(dt)) for kk, d, dt in led]))
                    done = True; break
            # one entry per man
print("night theft seeds", seeds, " plain score >=", S)
print("GAIN: never-reported men the place rule would let a thermal frame report (today blocked by the reach gate):", len(gain), " (plus", gain_any, "with nobody reported yet: other blockers)")
for g in gain[:12]: print("    ", g)
print("RISK: already-reported men, on a track holding no man, the place rule would report again:", len(risk))
for g in risk[:12]: print("    ", g)
