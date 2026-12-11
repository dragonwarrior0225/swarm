"""Night mistakes, v100 vs v223/v228, on the 700 fresh theft nights + 180 empty nights of c40/confirm223.json.
v100 on dim/moonlit nights = v215's flights (v215 runs v100's own code there, mode 'legacy'); on dark nights = c40/k100_t
(v100p flown on the 152 seeds where v215 chose its night patrol).   python3 dbg/an1207/cmp_v100_night.py"""
import json, os, collections
import numpy as np
os.chdir("/root/swarm_dev")
plan = json.load(open("c40/confirm223.json"))
theft = plan["stage1_theft"] + plan["stage2_theft"]


def load(f):
    try:
        r = json.load(open(f))
    except Exception:  # noqa: BLE001
        return None
    return r if "truth_reports" in r else None


def mist(r):
    valid = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q.get("who")}
    return int(r["threats"]) - len(valid), sum(1 for q in r["truth_reports"] if q["verdict"] != "valid")


rows, missing, notland = [], 0, 0
for s in theft:
    b215, c = load(f"c40/k215_t/{s}.json"), load(f"c40/k223_t/{s}.json")
    dark = b215.get("mode") == "night"
    b = load(f"c40/k100_t/{s}.json") if dark else b215
    if b is None:
        missing += 1
        continue
    if dark and (not b.get("landed") or b.get("end") != "landed"):
        notland += 1
    mb, fb = mist(b); mc, fc = mist(c)
    rows.append(dict(dark=dark, men=int(c["threats"]), mb=mb, fb=fb, mc=mc, fc=fc, b=mb + fb, c=mc + fc))
print(f"theft nights {len(rows)} of {len(theft)} (v100 dark flights missing {missing}, not landed {notland})")


def line(name, sel):
    if not sel:
        return
    d = np.array([r["c"] - r["b"] for r in sel], float)
    se = d.std(ddof=1) / np.sqrt(len(d))
    print(f"  {name:13s} nights {len(sel):3d} men {sum(r['men'] for r in sel):4d} | v100 missed {sum(r['mb'] for r in sel):3d} FA {sum(r['fb'] for r in sel):3d} = {sum(r['b'] for r in sel):3d}"
          f" | v223 missed {sum(r['mc'] for r in sel):3d} FA {sum(r['fc'] for r in sel):3d} = {sum(r['c'] for r in sel):3d} | diff {d.mean():+.4f} +- {se:.4f}/night, z {d.mean() / se:+.2f}")


line("ALL", rows)
line("dark", [r for r in rows if r["dark"]])
line("dim/moonlit", [r for r in rows if not r["dark"]])
for k in (1, 2, 3):
    line(f"crew of {k}{'+' if k == 3 else ''}", [r for r in rows if (r["men"] == k if k < 3 else r["men"] >= 3)])
B, C = sum(r["b"] for r in rows), sum(r["c"] for r in rows)
n = len(rows)
d = np.array([r["c"] - r["b"] for r in rows], float)
se = d.std(ddof=1) / np.sqrt(n)
print(f"per 2000 seeds (400 theft nights; empty nights: v100 0 FA on 319 logged, v223 0 on 180, v228 0 on 90):"
      f" v100 {B / n * 400:.1f} -> v223/v228 {C / n * 400:.1f} night mistakes ({d.mean() * 400:+.1f} +- {se * 400:.1f}),"
      f" score about {-0.0025 * d.mean() * 400:+.3f}")
