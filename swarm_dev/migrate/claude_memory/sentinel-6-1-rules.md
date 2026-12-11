---
name: sentinel-6-1-rules
description: "Scoring and theft rules of Swarm Sentinel 6.1 that drive agent design (crews, repeats, body-only boxes)"
metadata:
  node_type: memory
  type: project
  originSessionId: 60a8e3a6-d0fc-4865-8887-5a99469d1852
  modified: 2026-11-23T19:07:29.612Z
---

Swarm 6.1.0 (released 2026-11-23) Sentinel rules that matter:
- **The validator score is NOT the plain mean.** Cross-seed x5 rule (docs/families/solar_patrol.md, reporting.py _cross_seed_penalty, in the repo since 2026-10-12): every missed man and every false alarm zeroes 5 of the model's BEST seeds, then mean over all 2000. So the objective is total mistakes (misses + FAs, equal cost) per seed: ~0.074 mistakes/seed -> ~0.58; v20Z at 0.162/seed (39 miss + 16 FA on ev340) -> ~0.14 though its plain mean is 0.949. Champion 2026-11-24: 0.5608, score to beat 0.5757.
- seed = 0.70 detection + 0.20 coverage + 0.10 flight; detection = valid / (threats + false alarms); every man of a crew is one threat; a repeat report of the same man is a false alarm; closer than 5 m to a thief => seed scores 0.
- 40% of seeds have a theft; crew sizes 1:45% 2:35% 3:13% 4:5% 5:2%; styles tight 40% (work within ~2 rows of the first man) / loose 40% / split 20% (second group 30-120 s later); arrivals any time in the first 200 s.
- Reports judged on body-only boxes (theft.person_bodies, specks <10% excluded), IoU >= 0.5, frame <= 24 m above ground.
- Thief outfits are random per man, but a cheap colour descriptor separates crew mates poorly (AUC ~0.62 day) — re-id by colour not worth it without a learned embedding.

Related: [[sentinel-dev-pipeline]]

**Validator timing (docs/families/solar_patrol.md "Runtime limits", rpc.py, calibration/judge.py):** there IS a per-frame compute budget: 500 ms baseline-equivalent per camera frame shared by its 5 decisions (window = (step-1)//5), first act 2.0 s; a decision over its window's remainder is a strike (one retry, then hover); 15 strikes or 3 hard caps (2.0 s ref) fail the seed = score 0 and ALL its intruders missed. Container 2 CPUs / 6 GB. Measured 2026-12-02 on idle pinned cores (dbg/time_baseline.py, dbg/time_agent.py): this box's speed factor 0.50 (baseline p90 130 ms vs owner 260.8) -> floor 1.0; v100 act p50 0.9 ms, p99 22 ms, max 136 ms, worst window 104 ms (~210 ms reference) -> 0 strikes on 3 patrols (night crews incl.). Safe margin ~2.4x; re-check with dbg/time_agent.py whenever nets are added (pause sims first: load inflates act times 10-40x).
- 2026-12-02 TIMING TRAP: ncol_w25 int8 (dynamic-quant ConvInteger) costs ~8x ncol_h per night colour frame (bench under load: 831 vs 102 ms; attr_g int8 179 ms vs reid fp32 22 ms). v104-v111 (all carry ncol_w25 int8 as model_night_colour) would likely blow the 500 ms per-frame window at night -> strikes -> failed seeds. NEVER ship an int8 full-frame detector; benchmark every new net (scratchpad bench_nets.py pattern: onnxruntime 2 threads, real input size) and run dbg/time_agent.py on idle pinned cores before packaging.

- **2026-12-07 re-measure (current machine, idle pinned cores, dbg/time_baseline.py with the repo's baseline_model.zip unpacked
  in /root/swarm_dev/calib/baseline): speed factor 0.874 / 0.882** (local p90 228-230 ms vs owner 260.8). The 0.50 above was
  another machine. So owner-equivalent time = this machine's in-process time x ~1.14 (+ observation transfer, unknown, use
  +10 ms per decision as margin). Judge saved ms lists offline with that scale (pattern in c40/time223b). v223 night patrol:
  thermal net ~130 ms per frame here (p50; host-noise bursts up to ~320 ms), logic < 1 ms; worst window 379-391 ms x1.14,
  448 ms with the margin -> 0 strikes. The validator's act time includes observation transfer (ping-only overhead subtracted).
