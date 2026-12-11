---
name: sentinel-night-research2-1207
description: "Second literature round 2026-12-07 evening (376 new papers/datasets, report) + replay diagnosis of the 880 fresh v223 flights: identity decision is the only big lever, every replay-only fix tested failed; v228 shipped locally"
metadata:
  type: project
---

User 2026-12-07 ~18:20 UTC: night mistakes must go below 20 (per 2000 seeds); collect ~200 more datasets/papers, analyse,
update the submission. Done: 6 researchers -> 376 new items (G association 77, R cardinality/identity mgmt 78, M motion/group
cues 47, V active viewpoint 56, P crowded small-person detection 71, D datasets 47; ~360 distinct). Notes
/root/swarm_dev/research_notes/Night group tracking datasets and papers/ (incl. my flight_log_findings.md), report
/root/swarm_dev/reports/Night group tracking datasets and papers.md. See [[sentinel-external-data-1207]] for round 1.

**Measured on the fresh v223 flights (replay dbg/an1207/replay_id.py ... k223 = 880 flights, reproduces 873):** 62 replay
mistakes on 700 theft nights (~33-35 per 2000; target < 20 means <= ~35 here). Missed by blocker: score 17, track
hijacked by a reported man 10, held 8, small 5, fence 3, again 2; FA: 12 repeats, 4 no_object (right man, bad box: then
that man is never reported = 2 mistakes), 1 wrong class. 42 of 45 missed men had a frame stopped ONLY by the identity
decision. Perfect frame-to-frame tracking (RP_ORACLE=1 with SP_N_TRK=0): fresh 62 -> 51, dev 80 -> 71 (max ~20 of 142).
Tools: dbg/an1207/miss_k223.py, swap_k223.py, newman_feat.py (RP_FEAT=1 dump / RP_MODEL=pickle in loop), newman_fit.py
(sklearn in /venv/main). v229 = src22 (n200/mk22.py, SP_N_JOINB flags, off by default) = v223 otherwise.

**FAILED in replay (do not retry without new information):** birth-vs-continuation joining SP_N_JOINB 3/5/8/12 ->
142 -> 137..147 (noise); stricter joining for reported tracks (JOINB_REP 4) -> 172; SP_N_REP_LO 0.78/0.80 and
REP_LO_HITS 6 -> noise; learned P(new) (GBM, 34 features, AUC 0.90, but 0.71 on held, confident picks 32-48 % new) used
to unlock mixed/crowded candidates -> 62 -> 78 and 80 -> 104 (repeats 12 -> 20). Height: crew members differ 0.13 m
median vs 0.16 m per-frame IQR: weak tie-breaker only.

**What is left (report's ranking):** only ideas that ADD evidence can help: verification glance at a reported man's
last spot (held cases only: <= 8 of 45 misses, ~5 per 2000), crew-hold flight behaviour, detector count head / crowd
training (needs flights). Each <= ~6 per 2000; < 20 needs several to stack. No public thermal oblique drone identity
dataset exists; the simulator logs are the identity data.
