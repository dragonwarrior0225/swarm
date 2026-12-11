"""For each report: agent ground placement vs true thief positions (development only)."""
import json, sys
import numpy as np
import harness
from swarm.constants import SIM_DT
G = {}
_orig = harness.make_env_with_initial_obs
def grab(task):
    env, obs = _orig(task); G["env"] = env; return env, obs
harness.make_env_with_initial_obs = grab
agent_path, seed = sys.argv[1], int(sys.argv[2])
agent = harness.load_agent(agent_path)
orig_look = agent._look
out = []
def look(obs, state, phase):
    n = len(agent.report_info)
    orig_look(obs, state, phase)
    if len(agent.report_info) > n:
        ep = G["env"]._solar
        dock = np.asarray(ep.dock_position[:2], float)
        men = []
        if ep.theft is not None:
            for m in ep.theft.men:
                f = m.actor.at(ep.step * SIM_DT)
                men.append([round(float(f.x - dock[0]), 1), round(float(f.y - dock[1]), 1)])
        for k in range(n, len(agent.report_info)):
            out.append(dict(agent.report_info[k], men=men))
agent._look = look
res = harness.run(agent_path, seed, agent=agent)
for o, info, v in zip(out, agent.report_info, res["verdicts"]):
    o.update(verdict=v[3], score=info["score"])
print(json.dumps(dict(seed=seed, night=res["night"], reports=out)), flush=True)
