"""Where an agent's compute goes, per validator window (5 decisions share 0.5 s of reference compute).

usage: SWARM_ROOT=/root/swarm61 python prof61.py AGENT SEED [SEED ...]
Prints, per seed, the window-sum distribution and the slowest windows broken into parts
(wide detector, zoom net, _look, _zoom_back, _fly, _second_route, rest).
"""
import json
import sys
import time

import numpy as np

import harness

WINDOW = 5
CUR = {}


class Timed:
    def __init__(self, net, name):
        self.net, self.name = net, name

    def __call__(self, image):
        t = time.perf_counter()
        try:
            return self.net(image)
        finally:
            CUR[self.name] = CUR.get(self.name, 0.0) + time.perf_counter() - t


def timed_method(obj, attr, name):
    f = getattr(obj, attr)

    def g(*a, **k):
        t = time.perf_counter()
        try:
            return f(*a, **k)
        finally:
            CUR[name] = CUR.get(name, 0.0) + time.perf_counter() - t
    setattr(obj, attr, g)


def main(agent_path, seeds):
    for seed in seeds:
        agent = harness.load_agent(agent_path)
        agent.detectors = (Timed(agent.detectors[0], "det_night"), Timed(agent.detectors[1], "det_day"))
        agent.zoom_net = Timed(agent.zoom_net, "zoom_net")
        for attr in ("_look", "_zoom_back", "_fly", "_second_route", "_buttons", "_read_route"):
            if hasattr(agent, attr):
                timed_method(agent, attr, attr)
        rows = []
        base = agent.act

        def act(obs):
            CUR.clear()
            t = time.perf_counter()
            a = base(obs)
            CUR["total"] = time.perf_counter() - t
            rows.append(dict(CUR))
            return a
        agent.act = act
        res = harness.run(agent_path, seed, agent=agent)
        acts = rows[1:]                                   # the first decision has its own 2 s budget
        wins = {}
        for k, r in enumerate(acts, start=1):            # validator steps 2.. ; window of step s is (s-1)//5
            w = k // WINDOW
            d = wins.setdefault(w, {})
            for key, v in r.items():
                d[key] = d.get(key, 0.0) + v
            d["max_act"] = max(d.get("max_act", 0.0), r["total"])
        tot = np.array([d["total"] for d in wins.values()]) * 1000
        per = np.array([r["total"] for r in acts]) * 1000
        print(f"seed {seed} night={res.get('night')} valid {res.get('valid')}/{res.get('threats')} FA {res.get('false_alarms')} "
              f"landed {res.get('landed')} skipped_frames {getattr(agent, 'skipped', '-')} | decisions {len(rows)} first {rows[0]['total']*1000:.0f} ms | "
              f"act p50 {np.percentile(per,50):.1f} p99 {np.percentile(per,99):.1f} max {per.max():.0f} | "
              f"window p50 {np.percentile(tot,50):.0f} p99 {np.percentile(tot,99):.0f} max {tot.max():.0f} "
              f">300 {int((tot>300).sum())} >400 {int((tot>400).sum())} >500 {int((tot>500).sum())}", flush=True)
        # typical cost of each part when it runs
        parts = {}
        for r in acts:
            for key, v in r.items():
                parts.setdefault(key, []).append(v * 1000)
        print("   per-call ms (n, p50, p99, max):", {k: (len(v), round(float(np.percentile(v, 50)), 1),
              round(float(np.percentile(v, 99)), 1), round(max(v), 1)) for k, v in sorted(parts.items())})
        for w, d in sorted(wins.items(), key=lambda x: -x[1]["total"])[:8]:
            print(f"   window {w} t={w*0.5:.1f}s", {k: round(v * 1000, 1) for k, v in d.items()})
        # how often the detector and the zoom net share a window
        both = sum(1 for d in wins.values() if "zoom_net" in d and ("det_day" in d or "det_night" in d))
        zw = sum(1 for d in wins.values() if "zoom_net" in d)
        print(f"   windows with zoom net {zw}, of them also wide detector {both}", flush=True)


if __name__ == "__main__":
    main(sys.argv[1], [int(s) for s in sys.argv[2:]])
