"""First-order offline replay of two override rules on v100's same-man decisions, using the thermal look of the agent's
own tracks (passive logs of collect_thlook.py):
  H  a HOLD as man k is overturned (the track is reported as a new man) when its thermal look is far from k's:
       d_th(track, k) > T_hi, looks on both sides (query >= NQ within W s after the decision, man >= NM);
  R  a REPORT is turned into a hold when a ledger man looks the same in thermal at the decision: min_k d_th < T_lo.
Outcome by the truth, counted pessimistically:
  H on a right hold, or on a man already reported      -> +1 false alarm (repeat)
  H on a box that is not a thief                         -> +1 false alarm
  H on a wrong hold of a man v100 never got              -> -1 missed man (once per man)
  H on a wrong hold of a man v100 got later anyway       -> 0
  R on a repeat or a non-thief report                    -> -1 false alarm
  R on a new man's (valid) report                        -> +1 missed man
Thresholds are picked on one half of the seeds and scored on the other (both ways).
  python thl_replay.py [DIR] [TAG]      TAG = embedding tag (default: models/thid_a via thl_lib cache)"""
import sys, collections, zlib, json
sys.path.insert(0, "/root/swarm_dev/dbg/an1204")
import numpy as np
import thl_lib as T

D = sys.argv[1] if len(sys.argv) > 1 else "c40/thl_v100"
TAG = sys.argv[2] if len(sys.argv) > 2 else None
MIN_PX = 26
S = T.load_all(D)
if TAG:
    import os
    keep = []
    for s in S:
        f = f"/root/swarm_dev/{D}/{s.seed}.{TAG}.npy"
        if os.path.exists(f):
            E = np.load(f)
            if len(E) == len(s.E):
                s.E = E; keep.append(s)
    S = keep
W2000 = 400.0 / max(1, len(S))
print(f"{len(S)} seeds; x{W2000:.3f} = per 2000 seeds; embedding {TAG or 'thid_a'}")

HOLDS, REPS = [], []
for s in S:
    r = s.r
    half = zlib.crc32(s.seed.encode()) % 2
    valid = {(rep.get("who") or {}).get("thief") for rep in s.reports if rep["verdict"] == "valid"}
    valid.discard(None)
    missed = set(range(int(r["threats"]))) - valid
    for x in s.dec:
        n_d, q, Tq, who = x["n"], x["track"], x["true"], x.get("who")
        men = {k: m for k, m in s.men.items() if m["n"] < n_d}
        tm = collections.defaultdict(list)
        for i, m, rep in (x.get("tmap") or []):
            tm[m].append(i)
        thief = isinstance(Tq, int)
        reported_before = thief and any(m["true"] == Tq for m in men.values())
        if isinstance(who, int) and who in men:
            row = dict(seed=s.seed, half=half, n=n_d, k=who, why=x.get("why"), p=x.get("p_same"), Tq=Tq if thief else -1)
            if not thief:
                row["out"] = "fa"
            elif men[who]["true"] == Tq or reported_before:
                row["out"] = "fa"
            elif Tq in missed:
                row["out"] = "save"
            else:
                row["out"] = "zero"
            row["right"] = int(thief and men[who]["true"] == Tq)
            for W in (0, 5, 10, 20):
                iq = T.looks(s, [q], -1, n_d + W * 10, MIN_PX)
                im = T.looks(s, tm.get(who, []), -1, n_d + W * 10, MIN_PX)
                row[f"nq{W}"], row[f"nm{W}"] = len(iq), len(im)
                row[f"d{W}"] = T.dist(T.proto(s, iq[-8:]), T.proto(s, im[-12:]))
                # the nearest-looking OTHER man (a wrong hold of a reported man could be re-held instead of reported)
                oth = [T.dist(T.proto(s, iq[-8:]), T.proto(s, T.looks(s, tm.get(k2, []), -1, n_d + W * 10, MIN_PX)[-12:])) for k2 in men if k2 != who]
                oth = [v for v in oth if v is not None]
                row[f"o{W}"] = min(oth) if oth else None
            HOLDS.append(row)
        elif x.get("report"):
            row = dict(seed=s.seed, half=half, n=n_d, why=x.get("why"), Tq=Tq if thief else -1)
            row["out"] = "save_fa" if (not thief or reported_before) else "lose"
            iq = T.looks(s, [q], -1, n_d, MIN_PX)
            ds = []
            for k, m in men.items():
                im = T.looks(s, tm.get(k, []), -1, n_d, MIN_PX)
                d = T.dist(T.proto(s, iq[-8:]), T.proto(s, im[-12:]))
                if d is not None:
                    c = next((c for c in (x.get("cands") or []) if c[0] == k), None)
                    ds.append((d, k, len(im), None if c is None else c[2], None if c is None else c[3], None if c is None else c[9],
                               int(thief and m["true"] == Tq)))
            row["nq"] = len(iq)
            row["ds"] = ds
            REPS.append(row)

print(f"\nholds {len(HOLDS)}: right {sum(h['right'] for h in HOLDS)}, would-save {sum(h['out'] == 'save' for h in HOLDS)} decisions "
      f"({len({(h['seed'], h['Tq']) for h in HOLDS if h['out'] == 'save'})} men = {len({(h['seed'], h['Tq']) for h in HOLDS if h['out'] == 'save'}) * W2000:.1f} per 2000), "
      f"zero {sum(h['out'] == 'zero' for h in HOLDS)}, other fa-risk {sum(h['out'] == 'fa' and not h['right'] for h in HOLDS)}")
print(f"reports {len(REPS)}: repeats/non-thief (FA) {sum(r_['out'] == 'save_fa' for r_ in REPS)} = {sum(r_['out'] == 'save_fa' for r_ in REPS) * W2000:.1f} per 2000; valid new {sum(r_['out'] == 'lose' for r_ in REPS)}")


def rule_h(rows, W, T_hi, nq, nm):
    saved, fa = set(), 0
    for h in rows:
        d = h[f"d{W}"]
        if d is None or h[f"nq{W}"] < nq or h[f"nm{W}"] < nm or d <= T_hi:
            continue
        if h["out"] == "save":
            saved.add((h["seed"], h["Tq"]))
        elif h["out"] == "fa":
            fa += 1
    return len(saved), fa


def rule_r(rows, T_lo, nq, nm):
    save, lose = 0, 0
    for r_ in rows:
        if r_["nq"] < nq:
            continue
        ok = [d for d in r_["ds"] if d[2] >= nm]
        if not ok or min(ok)[0] >= T_lo:
            continue
        if r_["out"] == "save_fa":
            save += 1
        else:
            lose += 1
    return save, lose


print("\nRule H (overturn a hold), all seeds: threshold -> men saved / new false alarms (raw) and net per 2000")
for W in (0, 5, 10, 20):
    for nq, nm in ((1, 1), (2, 2), (3, 3)):
        line = f"   looks to +{W:2d} s, query>={nq} man>={nm}:"
        for T_hi in (1.2, 1.4, 1.6, 1.8, 2.0, 2.2):
            sv, fa = rule_h(HOLDS, W, T_hi, nq, nm)
            line += f"  >{T_hi}: {sv}/{fa} ({(fa - sv) * W2000:+.1f})"
        print(line)
print("\nRule R (turn a report into a hold), all seeds: threshold -> false alarms saved / new men lost (raw), net per 2000")
for nq, nm in ((1, 1), (1, 3), (2, 3)):
    line = f"   query>={nq} man>={nm}:"
    for T_lo in (0.2, 0.3, 0.4, 0.5, 0.6, 0.8):
        sv, ls = rule_r(REPS, T_lo, nq, nm)
        line += f"  <{T_lo}: {sv}/{ls} ({(ls - sv) * W2000:+.1f})"
    print(line)

# cross-validated choice
def best_h(rows):
    best = (0.0, None)
    for W in (0, 5, 10, 20):
        for nq, nm in ((1, 1), (2, 2), (3, 3)):
            for T_hi in np.arange(1.0, 2.4, 0.1):
                sv, fa = rule_h(rows, W, T_hi, nq, nm)
                if fa - sv < best[0]:
                    best = (fa - sv, (W, float(T_hi), nq, nm))
    return best
def best_r(rows):
    best = (0.0, None)
    for nq, nm in ((1, 1), (1, 3), (2, 3)):
        for T_lo in np.arange(0.1, 1.0, 0.05):
            sv, ls = rule_r(rows, T_lo, nq, nm)
            if ls - sv < best[0]:
                best = (ls - sv, (float(T_lo), nq, nm))
    return best
tot = 0.0
for h in (0, 1):
    trn = [x for x in HOLDS if x["half"] == h]; tst = [x for x in HOLDS if x["half"] != h]
    b = best_h(trn)
    if b[1] is not None:
        W, T_hi, nq, nm = b[1]
        sv, fa = rule_h(tst, W, T_hi, nq, nm)
        print(f"\nH picked on half {h}: {b[1]} (train net {b[0]}) -> other half: saved {sv}, false alarms {fa}, net {fa - sv}")
        tot += fa - sv
    trn = [x for x in REPS if x["half"] == h]; tst = [x for x in REPS if x["half"] != h]
    b = best_r(trn)
    if b[1] is not None:
        T_lo, nq, nm = b[1]
        sv, ls = rule_r(tst, T_lo, nq, nm)
        print(f"R picked on half {h}: {b[1]} (train net {b[0]}) -> other half: FA saved {sv}, men lost {ls}, net {ls - sv}")
        tot += ls - sv
print(f"\ncross-validated net change: {tot:+.0f} mistakes on {len(S)} seeds = {tot * W2000:+.1f} per 2000 seeds")
json.dump(dict(holds=HOLDS, reps=REPS), open("/root/swarm_dev/dbg/an1204/thl_replay_rows.json", "w"), default=float)
