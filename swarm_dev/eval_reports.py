"""Fly an agent on one seed and print its result with each report's features beside its verdict (development only)."""
import json, sys
import harness
agent_path, seed = sys.argv[1], int(sys.argv[2])
agent = harness.load_agent(agent_path)
track = {}
res = harness.run(agent_path, seed, agent=agent, track=track)
res["track"] = {str(k): v for k, v in track.items() if k != "reports"}
res["truth_reports"] = track.get("reports", [])
res["reports"] = [dict(info, verdict=v[3]) for info, v in zip(agent.report_info, res["verdicts"])]
res["n_info"] = len(agent.report_info)
res["zoom_log"] = getattr(agent, "zoom_log", [])
print(json.dumps(res, default=str), flush=True)
