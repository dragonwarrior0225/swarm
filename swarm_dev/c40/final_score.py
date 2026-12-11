"""Leaderboard-style Sentinel score from local runs, with the validator's cross-seed rule
(swarm/benchmark/engine_parts/reporting.py _cross_seed_penalty: every missed man and every false alarm zeroes the
5 best seeds of the epoch, then the mean is taken over all 2000 seeds).

  python c40/final_score.py NAME THEFT_DIR EMPTY_DIR [NAME THEFT_DIR EMPTY_DIR ...]

Expected score: natural mix (theft.THEFT_SHARE 0.4, crew sizes weighted by theft.CREW), clean seeds score 1.0, so
x5 = mean score - 5 x mistakes per seed (= c40/x5n.py). Epoch range: 4000 simulated 2000-seed epochs, each drawing
800 theft seeds (crew-weighted) and 1200 empty seeds from the runs with replacement and applying the exact rule.
Only seeds present in every listed run are used, so the agents are compared on the same seeds."""
import glob, json, os, sys
import numpy as np

CREW = {1: 0.45, 2: 0.35, 3: 0.13, 4: 0.05, 5: 0.02}
SHARE, N, PER = 0.4, 2000, 5

args = sys.argv[1:]
runs = [(args[i], args[i + 1], args[i + 2]) for i in range(0, len(args), 3)]

def load(d):
    return {os.path.basename(f)[:-5]: json.load(open(f)) for f in glob.glob(d + "/*.json")}

data = [(name, load(t), load(e)) for name, t, e in runs]
common_t = set.intersection(*(set(t) for _, t, _ in data))
common_e = set.intersection(*(set(e) for _, _, e in data))
print(f"seeds in every run: theft {len(common_t)}, empty {len(common_e)}")

rng = np.random.default_rng(7)
for name, T, E in data:
    th = [T[s] for s in sorted(common_t)]
    em = [E[s] for s in sorted(common_e)]
    crews = np.array([min(r["threats"], 5) for r in th])
    w = np.array([CREW[c] / np.mean(crews == c) for c in crews]); w /= w.sum()   # natural crew mix
    t_score = np.array([r["score"] for r in th]); t_mis = np.array([r["missed"] + r["fa"] for r in th])
    e_score = np.array([r["score"] for r in em]); e_mis = np.array([r["fa"] for r in em])
    mean = SHARE * (w @ t_score) + (1 - SHARE) * e_score.mean()
    per = SHARE * (w @ t_mis) + (1 - SHARE) * e_mis.mean()
    x5 = max(0.0, mean - PER * per)
    eps = []
    for _ in range(4000):
        i = rng.choice(len(th), int(N * SHARE), p=w); j = rng.integers(0, len(em), N - int(N * SHARE))
        sc = np.concatenate([t_score[i], e_score[j]]); m = int(t_mis[i].sum() + e_mis[j].sum())
        sc = np.sort(sc)[::-1]; sc[:min(N, m * PER)] = 0.0
        eps.append(sc.mean())
    eps = np.array(eps)
    missed = sum(r["missed"] for r in th); fa_t = sum(r["fa"] for r in th); fa_e = int(e_mis.sum())
    men = sum(r["threats"] for r in th)
    clean = np.mean([(r["missed"] + r["fa"]) == 0 for r in th])
    print(f"{name}: theft {len(th)} seeds, {men} men: missed {missed}, false alarms {fa_t} | empty {len(em)} seeds: "
          f"false alarms {fa_e} | clean theft seeds {clean:.1%} | landed {np.mean([r['landed'] for r in th + em]):.1%}")
    print(f"   mistakes per theft seed {w @ t_mis:.3f} (natural crew mix) | plain mean {mean:.4f} | "
          f"FINAL x5 {x5:.3f} | one 2000-seed epoch: median {np.median(eps):.3f}, 90% range {np.percentile(eps, 5):.3f}-{np.percentile(eps, 95):.3f}")
