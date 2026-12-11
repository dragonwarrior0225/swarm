"""DEV ONLY oracle harness (never part of a submission): dbg/collect202.py with
  (a) thieves that cannot hear the drone when AGENT_DIR/DEAF exists (their hearing reach is set below zero), and
  (b) a truth hook for the day controller's who-is-who decisions when the agent has one (v260o: `_or`).
The output JSON gains `oracle` = {deaf, id, calls, overrides, unlabels}.
  python orc/dbg/collect202.py AGENT_PY SEED OUT_JSON"""
import importlib.util, json, os, sys
sys.path.insert(0, "/root/swarm_dev"); sys.path.insert(0, "/root/swarm_dev/dbg")
spec = importlib.util.spec_from_file_location("collect202_base", "/root/swarm_dev/dbg/collect202.py")
base = importlib.util.module_from_spec(spec); spec.loader.exec_module(base)
import harness
import collect123 as C
from swarm.challenge_families.solar_patrol import theft as T, sensor_noise


def _iou(a, b):
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0])); h = max(0.0, min(a[3], b[3]) - max(a[1], b[1])); sh = w * h
    u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - sh
    return sh / u if u > 0 else 0.0


def main(agent_path, seed, out_path):
    agent_dir = os.path.dirname(os.path.abspath(agent_path))
    deaf = os.path.exists(os.path.join(agent_dir, "DEAF"))
    if deaf:
        inner = T._notice

        def notice(man, theft, t, distance, reach, airborne, seen):
            inner(man, theft, t, distance, -1.0e9, airborne, seen)
        T._notice = notice
    cache, held = {}, {}

    def oracle(box):
        env = C.G.get("env")
        if env is None:
            return None
        ep = env._solar
        view = sensor_noise.shown_view(ep, "zoom")
        if view is None:
            return None
        if cache.get("step") != view.step:
            cache["step"] = view.step
            cache["labs"] = harness._labels(env, ep, view, harness._owners(ep))
        m = max(((_iou(box, l[2:6]), l) for l in cache["labs"]), default=(0.0, None), key=lambda z: z[0])
        if m[1] is not None and m[0] >= 0.5 and m[1][0] == "thief":
            return int(m[1][1])
        return None
    load0 = harness.load_agent

    def load(path):
        agent = load0(path)
        leg = getattr(agent, "legacy", None)
        if leg is not None and hasattr(leg, "_or"):
            leg.oracle = oracle
            held["leg"] = leg
        return agent
    harness.load_agent = load
    base.main(agent_path, seed, out_path)
    leg = held.get("leg")
    try:
        out = json.load(open(out_path))
        out["oracle"] = dict(deaf=deaf, id=leg is not None, calls=int(getattr(leg, "or_calls", 0)) if leg is not None else 0,
                             overrides=int(getattr(leg, "or_n", 0)) if leg is not None else 0,
                             unlabels=int(getattr(leg, "or_unl", 0)) if leg is not None else 0)
        json.dump(out, open(out_path, "w"), default=str)
    except Exception as exc:  # noqa: BLE001
        print("oracle note failed", exc)


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), sys.argv[3])
