---
name: sentinel-agent-findings
description: What was learned 2026-11-23 about where the v12-family Sentinel agent loses points on 6.1 and which fixes did / did not work
metadata:
  node_type: memory
  type: project
  originSessionId: 60a8e3a6-d0fc-4865-8887-5a99469d1852
  modified: 2026-11-23T21:48:24.969Z
---

Measured on the 84-seed eval set (val36+crew+new48) with diag_zoomgate.py / diag_reports.py in /root/swarm_dev:

- Night misses: the thermal frame covers a ~15 m band on 25 m lanes; most missed night thieves were seen only in the night-mode colour frames, which v12 never searches. Fix in progress: v17 runs a night-colour detector (model_night_colour.onnx) on colour frames at night; collector now keeps night colour frames (collect61.py NIGHT_ALT=1).
- Day misses: detections in the upper third of the colour frame are dropped (DAY_MIN_V 0.33), and the 35 m repeat gate hides teammates.
- Repeat gate: the 35 m gate is a better compromise than a walking-reach gate (1.8 m/s * dt + margin, uncapped): reach gate cut repeats 8 -> 2-4 but found 43/77 vs 54/77 thieves. Co-visibility tweaks (COVIS 3 m) changed nothing.
- New detectors (e models) are much better per frame, but agent-level gain was small (0.9106 -> 0.9124 natural mix): logic and the night colour blind spot dominate.
- Partial-body zoom boxes cause some no_object false alarms (IoU 0.27-0.48 with the real man).

Related: [[sentinel-dev-pipeline]], [[sentinel-6-1-rules]]
