"""Queue q3 (2026-12-09 evening) on the 865 day dev seeds of c40/dev_day1209.json (v250 flights in c40/dd1_v250):
   v256 (v255 + tilt -32 = the combined arm) on every seed                    -> c40/dd1_v256
   v255 (bystander rules + look back, tilt as v250) on 150 crew seeds         -> c40/dd1_v255
   v251 (box gate) on the seeds where its gate would fire in the v250 log     -> c40/qg_v251
One shuffled queue, so a read-out at a fixed count is an unbiased sample. Read v256 at n = 300 and n = 600."""
import json, random, subprocess
plan = json.load(open("c40/dev_day1209.json"))
crew = {s: plan["base"][s]["threats"] for s in plan["seeds"]}
rnd = random.Random(0xD3)
jobs = [f"v256 c40/dd1_v256 {s}" for s in sorted(crew)]
crews = sorted(s for s, c in crew.items() if c >= 2)
jobs += [f"v255 c40/dd1_v255 {s}" for s in rnd.sample(crews, 150)]
subprocess.run(["python3", "dbg/an1209d/delta_qgate.py", "c40/dd1_v250", "c40/jobs_qg_v251.txt", "v251", "c40/qg_v251"], check=False)
gate = [l.strip() for l in open("c40/jobs_qg_v251.txt") if l.strip()]
jobs += gate
rnd.shuffle(jobs)
open("c40/jobs_q3.txt", "w").write("\n".join(jobs) + "\n")
print("q3:", len(jobs), "| v256", len(crew), {c: sum(1 for v in crew.values() if v == c) for c in range(1, 6)}, "| v255 crew 150 | gate", len(gate))
