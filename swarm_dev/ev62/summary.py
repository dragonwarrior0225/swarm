"""Compare agent runs on the seed-checked eval set, over the seeds every named run has finished.

  python summary.py v19 v20 ...            (first run is the reference for the per-seed diff)
  SEEDS=file python summary.py ...         (only those seeds)

The plain mean over a natural draw of checked seeds is what a validator's average measures. Also shown: theft and
empty seeds apart, day and night apart, men found, and false alarms by verdict.
"""
import collections
import json
import os
import statistics as st
import sys

E = "/root/swarm_dev/ev62"
names = sys.argv[1:]
runs = {}
for n in names:
    rows = {}
    for line in open(f"{E}/{n}.jsonl"):
        if line.strip():
            r = json.loads(line)
            rows[r["seed"]] = r
    runs[n] = rows
common = set.intersection(*(set(v) for v in runs.values()))
if os.environ.get("SEEDS"):
    keep = {int(x) for x in open(os.environ["SEEDS"]).read().split()}
    common &= keep
common = sorted(common)
m = lambda xs: st.mean(xs) if xs else float("nan")
print(f"{len(common)} seeds in common")
print(f"{'':22}" + "".join(f"{n:>12}" for n in names))


def row(label, f):
    print(f"{label:22}" + "".join(f"{f(runs[n]):>12}" for n in names))


R0 = runs[names[0]]
theft = [s for s in common if R0[s]["threats"] > 0]
empty = [s for s in common if R0[s]["threats"] == 0]
day = [s for s in common if not R0[s]["night"]]
night = [s for s in common if R0[s]["night"]]
row("MEAN SCORE", lambda R: f"{m([R[s]['score'] for s in common]):.4f}")
row(f"theft seeds ({len(theft)})", lambda R: f"{m([R[s]['score'] for s in theft]):.4f}")
row(f"empty seeds ({len(empty)})", lambda R: f"{m([R[s]['score'] for s in empty]):.4f}")
row(f"day ({len(day)})", lambda R: f"{m([R[s]['score'] for s in day]):.4f}")
row(f"night ({len(night)})", lambda R: f"{m([R[s]['score'] for s in night]):.4f}")
row("theft day", lambda R: f"{m([R[s]['score'] for s in theft if not R[s]['night']]):.4f}")
row("theft night", lambda R: f"{m([R[s]['score'] for s in theft if R[s]['night']]):.4f}")
row("men found", lambda R: f"{sum(R[s]['valid'] for s in common)}/{sum(R[s]['threats'] for s in common)}")
row("false alarms", lambda R: f"{sum(R[s]['false_alarms'] for s in common)}")
row("FA on empty seeds", lambda R: f"{sum(R[s]['false_alarms'] for s in empty)}")
for v in ("repeat", "no_object", "not_threat", "wrong_class", "too_high", "no_frame"):
    row(f"  {v}", lambda R, v=v: f"{sum(1 for s in common for x in R[s]['verdicts'] if x[3] == v)}")
row("coverage", lambda R: f"{m([R[s]['coverage'] for s in common]):.4f}")
row("landed", lambda R: f"{sum(bool(R[s]['landed']) for s in common)}/{len(common)}")
row("too close (score 0)", lambda R: f"{sum(1 for s in common if R[s]['min_threat_m'] is not None and R[s]['min_threat_m'] < 5)}")
row("act p99 worst (ms)", lambda R: f"{max(R[s]['act_ms_p99'] for s in common):.0f}")
row("act max worst (ms)", lambda R: f"{max(R[s]['act_ms_max'] for s in common):.0f}")
if len(names) > 1:
    for n in names[1:]:
        R = runs[n]
        d = [R[s]["score"] - R0[s]["score"] for s in common]
        se = (st.pstdev(d) / len(d) ** 0.5) if len(d) > 1 else float("nan")
        better = sum(x > 1e-9 for x in d)
        worse = sum(x < -1e-9 for x in d)
        print(f"\n{n} - {names[0]}: {m(d):+.4f} (se {se:.4f}), {better} seeds better, {worse} worse")
        if os.environ.get("DIFF"):
            for s in common:
                if abs(R[s]["score"] - R0[s]["score"]) > 1e-9:
                    print(f"   {s}: {R0[s]['score']} -> {R[s]['score']}  found {R0[s]['valid']}->{R[s]['valid']}/{R[s]['threats']}"
                          f"  FA {R0[s]['false_alarms']}->{R[s]['false_alarms']} {'night' if R[s]['night'] else 'day'}")
