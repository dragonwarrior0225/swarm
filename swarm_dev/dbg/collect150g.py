"""Gate flight (dev only): fly an agent only until it has judged the night dark or not (v150+: 6 colour frames at patrol
height), then stop.  Writes {seed, night, dark, dark_stats, t}.  Same command line as the collectors:
  python dbg/collect150g.py AGENT_PY SEED OUT_JSON"""
import json, sys
sys.path.insert(0, "/root/swarm_dev"); sys.path.insert(0, "/root/swarm_dev/dbg")
import harness
import collect123 as C


class Stop(Exception):
    pass


def main(agent_path, seed, out_path):
    agent = harness.load_agent(agent_path)
    need = type(agent).act.__globals__.get("DARK_FRAMES", 6)
    base = agent.act
    st = {"t": None}

    def act(observation):
        action = base(observation)
        env = C.G.get("env")
        if env is not None:
            st["t"] = float(env._solar.time_s)
            if agent.day is True or len(getattr(agent, "dark_stats", [])) >= need or st["t"] > 60.0:
                raise Stop()
        return action

    agent.act = act
    try:
        harness.run(agent_path, seed, agent=agent)
    except Stop:
        pass
    out = dict(seed=int(seed), night=agent.day is False, dark=bool(getattr(agent, "dark", False)),
               dark_stats=[round(float(v), 4) for v in getattr(agent, "dark_stats", [])], t=st["t"])
    with open(out_path, "w") as fh:
        json.dump(out, fh, default=str)
    print(json.dumps(out, default=str))


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), sys.argv[3])
