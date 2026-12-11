---
name: sentinel-external-data-1207
description: "External datasets and papers for the Sentinel project - what was downloaded or blocked, licences, and the final result of training the thermal detector with real data (ext_ft_hb best, small gain, untested in flights)"
metadata:
  node_type: memory
  type: project
  originSessionId: 4f0303d0-78c2-4634-b7c0-66288019697e
  modified: 2026-12-07T11:15:17.921Z
---

**User request 2026-12-07:** find datasets and papers for the project, collect them, train a model with them.

**Catalogue:** /workspace/swarm_dev/reports/Drone patrol datasets and papers.md (notes in
/workspace/swarm_dev/research_notes/Drone patrol datasets and papers/).

**Data under /workspace/ext_data (untrusted: read with `python -I`, scripts live elsewhere):**
- hit_uav (1.3 GB, downloaded), birdsai (7.7 GB, downloaded).
- WiSARD (40.5 GB) and RGBTDronePerson: Google Drive answered "quota exceeded" on 12-07. I did not fetch them piece by
  piece (that would get round the provider's limit); retry another day or the user downloads in a signed-in browser.
- MONET: links lead to a sign-in page. NII-CU MAPD: CC BY-NC-SA (non-commercial) - skipped, the user's decision.
- /workspace is NOT a volume: this data is lost on recycle/destroy.

**Training (GPU RTX 3060, /root/swarm_dev):** train_ext.py, ext/prep_hituav.py, ext/prep_birdsai.py, caches ext/cache/,
chains ext/run_chain1.sh and ext/run_chain2.sh, scores in ext/eval/{name}_gent2_300.txt (300 far-render seeds no run
trained on, 17,396 frames).
Share of men found at score >= 0.75 by box height (old net therm_w25 | same recipe from scratch, other seed | HIT-UAV
pre-training + simulator fine-tune): 6-10 px 15.8 | 18.6 | 26.8; 10-14 px 41.4 | 48.2 | 47.1; 14-20 px 76.4 | 78.9 | 79.1;
20-30 px 88.7 | 88.8 | 90.4; 30-50 px 94.6 | 94.7 | 95.5. At >= 0.5 the pre-trained net is +0.4..0.7 points over the
control in every size class with 10-15 % fewer false boxes.
Joint training with 15 % real crops (ext_joint15) is WORSE than the control at every size (>= 0.75: 10.5 | 34.0 | 70.1 | 88.3 |
94.7; more false boxes).
**Final run (12:41 UTC 12-07): ext_ft_hb = HIT-UAV + BIRDSAI pre-training, then the simulator fine-tune** (models/ext_ft_hb/last.pt,
last.onnx 8,674,627 bytes = drop-in for model_night200.onnx, same width 2.5). Share found at >= 0.75: 27.2 | 52.6 | 81.6 | 90.8 |
95.6 | 98.8 (6-10 ... >= 50 px); false person boxes per 100 frames at >= 0.75: 0.17 on dogs, 0.05 on nothing (control 0.14 / 0.02).
At the matched false-box rate (threshold 0.6: 0.87 vs control 0.89 per 100 frames) it finds 55.3 / 75.9 / 91.4 / 95.5 % against the
control's 49.3 / 70.8 / 90.0 / 94.5 % (6-10 / 10-14 / 14-20 / 20-30 px).
**Verdict:** pre-training on real thermal data helps a little and more with two sets than one: +1..2 points at the sizes the
patrol reports (>= 20 px), +5..9 points on tiny figures (6-14 px); mixing real crops into the simulator training hurts. One
run per variant (run-to-run spread about 1 point), and earlier detector gains never carried into patrol scores, so
ext_ft_hb is a candidate arm (v223 + this net), not a proven gain: it needs paired flights. Both sets allow commercial use
(HIT-UAV CC0 / CC BY 4.0, BIRDSAI CDLA-Permissive 1.0). Night misses are mostly an identity problem, not detection (see
[[sentinel-replay-identity-1207]]).
**Papers:** all 104 arXiv papers cited in the catalogue are in /workspace/ext_data/papers (829 MB, INDEX.tsv; fetched by
ext/get_papers.py with `python3 -I`).
**How to apply:** a new thermal net is worth real flights only if it beats the from-scratch control clearly; use only
commercially usable data for anything that ships.
