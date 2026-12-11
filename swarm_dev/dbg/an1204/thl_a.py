"""First tables from the passive thermal-look logs (c40/thl_v100):
  A. is the thermal look on the agent's OWN boxes as good as on judge boxes?  Track-to-track distances inside a seed,
     tracks >= GAP s apart: same true man vs another man, AUC by the number of looks.
  B. what the agent's same-man decisions look like: how many are wrong (wrong hold / repeat), how many of the missed men
     had a wrong hold, and how often a thermal look exists on both sides at the decision / W seconds later.
  python thl_a.py [DIR] [MIN_PX]"""
import sys, collections, math
sys.path.insert(0, "/root/swarm_dev/dbg/an1204")
import numpy as np
import thl_lib as T

D = sys.argv[1] if len(sys.argv) > 1 else "c40/thl_v100"
MIN_PX = float(sys.argv[2]) if len(sys.argv) > 2 else 26
S = T.load_all(D)
W2000 = 400.0 / max(1, len(S))                 # night theft seeds are 400 of 2000 seeds
print(f"{len(S)} seeds, {sum(len(s.E) for s in S)} thermal looks, {sum(len(s.dec) for s in S)} same-man decisions; x{W2000:.3f} = per 2000 seeds")

# ---------------------------------------------------------------- A
GAP = 200
same, other = collections.defaultdict(list), collections.defaultdict(list)
for s in S:
    tracks = []
    for t, ix in s.by_track.items():
        ix = [i for i in ix if s.size[i] >= MIN_PX and s.who[i] >= 0]
        if not ix:
            continue
        who = collections.Counter(s.who[ix]).most_common(1)[0][0]
        ix = [i for i in ix if s.who[i] == who]
        tracks.append((t, who, ix, s.n[ix].min(), s.n[ix].max()))
    for a in range(len(tracks)):
        for b in range(a + 1, len(tracks)):
            ta, tb = tracks[a], tracks[b]
            if not (ta[3] - tb[4] >= GAP or tb[3] - ta[4] >= GAP):
                continue
            for cap in (1, 3, 8):
                if cap > 1 and min(len(ta[2]), len(tb[2])) < 2:
                    continue
                d = T.dist(T.proto(s, ta[2][:cap]), T.proto(s, tb[2][:cap]))
                (same if ta[1] == tb[1] else other)[cap].append(d)
print("\nA. thermal look on the agent's own boxes, track vs track >= 20 s apart (model never saw these seeds)")
for cap in (1, 3, 8):
    a, b = np.array(same[cap]), np.array(other[cap])
    if len(a) > 5 and len(b) > 5:
        q90 = np.quantile(a, 0.9)
        print(f"   up to {cap} looks each: AUC {T.auc_of(a, b):.3f}  same {len(a)}  mates {len(b)}  mates below the same-man 90% level {np.mean(b < q90):.2f}"
              f"  same med {np.median(a):.3f}  mate med {np.median(b):.3f}")

# ---------------------------------------------------------------- B
cnt = collections.Counter()
ev = collections.defaultdict(list)             # evidence rows per decision class
missed_total, missed_held, valid_total, fa_total, repeats = 0, 0, 0, 0, 0
rows = []                                      # candidate pairs: (seed, class, same, p_agent, d_look, d_th variants ...)
for s in S:
    r = s.r
    valid = {m.get("judge") for m in s.men.values() if m.get("verdict") == "valid"}
    valid |= {(rep.get("who") or {}).get("thief") for rep in s.reports if rep["verdict"] == "valid"}
    valid.discard(None)
    thieves = set(range(int(r["threats"])))
    missed = thieves - valid
    missed_total += len(missed); valid_total += len(valid); fa_total += r["fa"]
    repeats += sum(v == "repeat" for v in r["verdicts"])
    held_wrong = set()
    for x in s.dec:
        n_d, q, Tq = x["n"], x["track"], x["true"]
        men = {k: m for k, m in s.men.items() if m["n"] < n_d}
        who = x.get("who")
        if not isinstance(Tq, int):
            cls = "not a thief box"
        elif isinstance(who, int):
            mt = men.get(who, {}).get("true")
            cls = "hold right" if mt == Tq else "hold WRONG" if mt is not None else "hold on a bad man"
            if cls == "hold WRONG":
                held_wrong.add(Tq)
        elif who == "unsure":
            cls = "unsure"
        elif x.get("report"):
            cls = "report REPEAT" if any(m["true"] == Tq for m in men.values()) else "report new"
        else:
            cls = "new, not reported (deferred/partial)"
        cnt[cls] += 1
        if not isinstance(Tq, int):
            continue
        tm = collections.defaultdict(list)
        for i, m, rep in (x.get("tmap") or []):
            tm[m].append(i)
        cand = {c[0]: c for c in (x.get("cands") or [])}
        for k, m in men.items():
            if m["true"] is None:
                continue
            row = dict(seed=s.seed, cls=cls, k=k, who=who, same=int(m["true"] == Tq), n=n_d, why=x.get("why"),
                       p=(cand[k][12] if k in cand and len(cand[k]) > 12 else None),
                       dlook=(cand[k][1] if k in cand else None), dist=(cand[k][2] if k in cand else None), dt=(cand[k][3] if k in cand else None))
            for W in (0, 5, 10, 20, 60):
                iq = T.looks(s, [q], -1, n_d + W * 10, MIN_PX)
                im = T.looks(s, tm.get(k, []), -1, n_d + W * 10, MIN_PX)
                row[f"nq{W}"], row[f"nm{W}"] = len(iq), len(im)
                row[f"d{W}"] = T.dist(T.proto(s, iq[-8:]), T.proto(s, im[-12:]))
            rows.append(row)
    missed_held += len(missed & held_wrong)
print(f"\nB. v100 on these seeds, per 2000 seeds: missed {missed_total * W2000:.1f}  FA {fa_total * W2000:.1f} (repeats {repeats * W2000:.1f})"
      f"  | missed men who had a confirmed close-up held as another man: {missed_held * W2000:.1f} (raw {missed_held} of {missed_total})")
print("   decisions by class (raw, per 2000):")
for k, v in cnt.most_common():
    print(f"      {v:6d}  {v * W2000:7.1f}   {k}")

import json
json.dump(rows, open("/root/swarm_dev/dbg/an1204/thl_rows.json", "w"))
R = rows
def cover(cls_list, same, W):
    sel = [x for x in R if x["cls"] in cls_list and x["same"] == same and (x["who"] == x["k"] if "hold" in cls_list[0] else True)]
    return sel
print("\n   thermal evidence on both sides (query track and the ledger man), share of candidate pairs:")
for name, f in (("right holds (pair = the man held)", lambda x: x["cls"] == "hold right" and x["who"] == x["k"]),
                ("WRONG holds (pair = the man held)", lambda x: x["cls"] == "hold WRONG" and x["who"] == x["k"]),
                ("REPEAT reports (pair = his own earlier entry)", lambda x: x["cls"] == "report REPEAT" and x["same"] == 1),
                ("new-man reports (pairs = every other man)", lambda x: x["cls"] == "report new" and x["same"] == 0)):
    sel = [x for x in R if f(x)]
    if not sel:
        continue
    line = f"      {name:48s} n {len(sel):5d} |"
    for W in (0, 5, 10, 20, 60):
        line += f" +{W}s: {np.mean([x[f'd{W}'] is not None for x in sel]):.2f}"
    print(line)
print("\n   thermal distance, same man vs another man, over all candidate pairs with evidence:")
for W in (0, 5, 10, 20, 60):
    a = [x[f"d{W}"] for x in R if x["same"] == 1 and x[f"d{W}"] is not None]
    b = [x[f"d{W}"] for x in R if x["same"] == 0 and x[f"d{W}"] is not None]
    if len(a) > 5 and len(b) > 5:
        print(f"      looks up to +{W:2d} s: AUC {T.auc_of(a, b):.3f}  same {len(a)}  other {len(b)}  other below same-90% {np.mean(np.array(b) < np.quantile(a, 0.9)):.2f}")
    for lo, hi in ((1, 1), (2, 3), (4, 99)):
        a = [x[f"d{W}"] for x in R if x["same"] == 1 and x[f"d{W}"] is not None and lo <= x[f"nq{W}"] <= hi]
        b = [x[f"d{W}"] for x in R if x["same"] == 0 and x[f"d{W}"] is not None and lo <= x[f"nq{W}"] <= hi]
        if len(a) > 5 and len(b) > 5:
            print(f"           query looks {lo}-{hi}: AUC {T.auc_of(a, b):.3f}  same {len(a)}  other {len(b)}")
print("\n   the mistakes themselves (pairs with evidence): thermal distance quantiles 10/50/90 %")
for W in (0, 10, 60):
    for name, f in (("right holds", lambda x: x["cls"] == "hold right" and x["who"] == x["k"]),
                    ("WRONG holds", lambda x: x["cls"] == "hold WRONG" and x["who"] == x["k"]),
                    ("REPEAT vs own entry", lambda x: x["cls"] == "report REPEAT" and x["same"] == 1),
                    ("new report vs nearest-looking other man", None)):
        if f is None:
            best = {}
            for x in R:
                if x["cls"] == "report new" and x["same"] == 0 and x[f"d{W}"] is not None:
                    key = (x["seed"], x["n"])
                    best[key] = min(best.get(key, 9.0), x[f"d{W}"])
            v = list(best.values())
        else:
            v = [x[f"d{W}"] for x in R if f(x) and x[f"d{W}"] is not None]
        if len(v) >= 3:
            print(f"      +{W:2d} s  {name:42s} n {len(v):5d}  {np.quantile(v, 0.1):.3f} / {np.median(v):.3f} / {np.quantile(v, 0.9):.3f}")
