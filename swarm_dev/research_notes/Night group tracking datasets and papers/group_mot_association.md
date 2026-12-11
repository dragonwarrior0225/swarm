# Multi-object tracking of small groups of people (close together, crossing, occluding, briefly leaving view) from drone thermal / low-light video: association methods, occlusion and re-entry handling, aerial and thermal MOT, ground-plane tracking, group-aware tracking (catalogue of 77 papers, 2015-2026, state as of 2026-12-07)

Scope note. Every item below is new relative to `/root/swarm_dev/research_notes/Drone patrol datasets and papers/tracking_and_counting.md` and the consolidated report `/root/swarm_dev/reports/Drone patrol datasets and papers.md`. I checked each one by arXiv id, DOI and title. These are already covered there and are only mentioned in passing, never as catalogue entries: ByteTrack, OC-SORT, BoT-SORT, StrongSORT, Deep OC-SORT, Hybrid-SORT, SparseTrack, C-BIoU, ConfTrack, ImprAsso, CMTrack, MotionTrack, UCMCTrack, DiffMOT, SFSORT, SFTrack, GHOST, GTA, MOTIP, MPNTrack, LifT, IMM-JHSE, UAVMOT, SCEA, RMN, GMTracker, Group Guided Data Association, "Two is a crowd", VT-MOT, TMOT, SMOT4SB, PTB-TIR and the Stadler-Specker thermal baseline.

Entry format: **Title**, first author et al., year, venue, id, then Code (licence) · Idea · Result · CPU (my feasibility assessment for 2 cores, no GPU, ≤ 50 MB of models, about 100 ms per decision) · Apply (rating: High / Medium / Low). Licences come from each repository's LICENSE file, read on 2026-12-07. "No LICENSE file" means none was found at the repository root.

## 1. Which association methods reduce identity switches most in crowded, occluded and crossing scenes, and which of them run on a CPU?

### Takeaway
On DanceTrack, the closest public analogue, the cheapest identity gains come from three things:
- **Explicitly detecting ambiguous assignments** from the cost matrix itself and deferring or correcting them (MAATrack, ARC-SORT, FC-Track, SAC/SAMOT).
- **Occlusion-aware costs and updates computed from boxes alone** (OA-SORT, OccluTrack).
- **Tiny learned association models that use box coordinates only** (C-TWiX, TDLP-bbox).

All of these run on a CPU. Reported DanceTrack-test HOTA, on comparable public detections:

| Group | Methods | DanceTrack test HOTA |
|---|---|---|
| CPU heuristics | OC-SORT / C-BIoU / UCMCTrack | 54.6 / 60.6 / 63.4 |
| CPU heuristics | Hybrid-SORT → OA-SORT | 62.2 → 63.1 |
| CPU heuristics | ARC-SORT | 62.1 |
| Coordinates-only learned | C-TWiX / TDLP-bbox | 62.1 / 67.8 |
| GPU transformer trackers | MeMOTR / CO-MOT / SambaMOTR | 68.5 / 69.4 / 67.2 |
| GPU transformer trackers, with extra data | MATR / MOTRv2 | 71.3 / 73.4 |

The GPU-only transformer trackers sit about 5-10 HOTA higher but are far outside the 2-core / 50 MB budget.

### Cited Findings
1. **Modelling Ambiguous Assignments for Multi-Person Tracking in Crowds (MAATrack)**, Stadler et al., 2022, WACV Workshops (HADCV), DOI 10.1109/WACVW54805.2022.00019.
   - Code: none found.
   - Idea: in the IoU distance matrix, track-detection pairs whose distances lie within a similarity threshold Δ of each other are marked ambiguous and taken out of the Hungarian step.
   - Ambiguous detections (fewer detections than tracks, typical when people bunch) are resolved in one of three ways: delete them and let the tracks go inactive, keep a 10-best multiple-hypothesis (MHT) set until clear matches resolve it, or let one detection update both competing tracks.
   - Ambiguous tracks (more detections than tracks) are resolved with tentative tracks that need n consecutive confirmations.
   - Also proposes interpolation that uses camera-motion compensation.
   - Result, IoU only with no appearance: MOT17 test MOTA 79.4 / IDF1 75.9 / HOTA 62.0 / 1,452 ID switches; MOT20 test 73.9 / 71.2 / 57.3 / 1,331.
   - CPU: yes. It is pure matrix logic plus at most 10 hypotheses on small sub-blocks.
   - Apply (High): when 3-5 people bunch, mark the sub-block of near-equal costs as ambiguous. Do not commit identities, and do not count unmatched detections in that block as new people. Let the block's tracks share detections until clear matches return. This is exactly the "hold back without losing anyone" behaviour needed.
   - [Source](https://openaccess.thecvf.com/content/WACV2022W/HADCV/papers/Stadler_Modelling_Ambiguous_Assignments_for_Multi-Person_Tracking_in_Crowds_WACVW_2022_paper.pdf)
2. **ARC-SORT: Adaptive, Robust, Compensated Multi-Object Tracking with Interacting Multiple Models**, Adari (single author), 2026, arXiv 2610.22306.
   - Code: "will be released", none yet.
   - Idea, part 1: an IMM Kalman filter's predictive covariance sets a per-track expansion-IoU search region. Using the same covariance as a hard Mahalanobis gate "hurts at every threshold".
   - Idea, part 2: for each pair of accepted matches it computes the permutation margin Δab = (s_ij + s_kl) − (s_il + s_kj). If Δab < τm = 0.2 the pair is "entangled". It snapshots both tracks' appearance prototypes before any post-crossing update, then accumulates a log-likelihood ratio of "swapped vs not swapped" over later frames.
   - The episode closes 30 frames after the last entanglement and allows at most one corrective identity swap. Offline re-identification links tracklets across multi-second exits by appearance only, with no motion gate.
   - Result: the deferred swap adds +1.0 HOTA on both SportsMOT and DanceTrack test at under 1 ms per frame. Overall SportsMOT test HOTA 81.82 with the fewest ID switches of 69 leaderboard entries; DanceTrack test HOTA 62.1.
   - CPU: yes for association; the paper's 50 FPS figure is on an RTX 3060 laptop including embeddings.
   - Apply (High): a direct recipe for crossings in a 3-5 person group. Use the cost-matrix margin as the ambiguity signal and keep two hypotheses. Settle them with whatever weak evidence exists in thermal: box height, aspect ratio, mean or peak temperature, heading, posture (crouched or standing). Delay the first report of the people involved until the episode closes.
   - [Source](https://arxiv.org/abs/2610.22306)
3. **FC-Track: Overlap-Aware Post-Association Correction for Online Multi-Object Tracking**, Ju et al., 2026, arXiv 2603.12758.
   - Code: none found.
   - Idea: compute intersection-over-area (IoA) between all tracklet pairs. Above τ_update, stop updating the appearance features of the overlapped tracklets. Above τ_overlap, form overlapped pairs and locally re-check detection-to-tracklet assignments by appearance similarity within the pair.
   - Result: MOT17 test HOTA 66.95 / IDF1 82.81 / 837 ID switches, against BoT-SORT 65.05 / 80.23 / 1,212. Share of long-term ID switches 29.55% against 38.69% for BoT-SORT. 5.7 FPS on MOT17 and 0.6 FPS on MOT20, appearance network included.
   - CPU: the IoA logic is trivial; the cost is in the re-ID network.
   - Apply (High): never update a track's thermal "signature" (size, temperature profile) while its box overlaps another by more than about 30-50% IoA. Re-check identities inside overlapped pairs once they separate.
   - [Source](https://arxiv.org/abs/2603.12758)
4. **Occlusion-Aware SORT: Observing Occlusion for Robust Multi-Object Tracking (OA-SORT)**, Li et al., 2026, CVPR 2026, arXiv 2603.06034.
   - Code: none found.
   - Idea, training-free and box-only: depth order comes from the bottom-edge y of each box (5 px jitter threshold). A Gaussian-weighted occlusion coefficient is the area hidden by boxes in front.
   - The spatial score becomes τ(1 − occlusion) + (1 − τ)·IoU, with τ = 0.15 on DanceTrack, and is applied only in the first association stage.
   - Low-score detections are blended with the Kalman prediction, weighted by IoU × (1 − occlusion), before the Kalman update.
   - Result: DanceTrack test HOTA 63.1 / IDF1 64.2 against Hybrid-SORT 62.2 / 63.0. As a plug-in it adds +2.08 HOTA and +3.05 IDF1 on average across ByteTrack 47.1→49.0, OC-SORT 54.6→56.5, SparseTrack 55.5→57.8 and PD-SORT 58.2→60.4.
   - Cost: 24.56 ms per frame without re-ID, against 9.57 ms for the baseline, on a Xeon 6130 plus V100.
   - CPU: yes. The occlusion map can be computed on boxes only.
   - Apply (High): at an oblique 18 m altitude the person lower in the image is nearer and occludes. Down-weight IoU evidence for the occluded person and soften Kalman updates from boxes that are partly hidden.
   - [Source](https://arxiv.org/abs/2603.06034)
5. **Multi-Object Tracking with Multiple Cues and Switcher-Aware Classification (SAC)**, Feng et al., 2019, arXiv 1901.06129.
   - Code: none found.
   - Idea: the classifier that decides a match also sees features of the "switcher", the most likely identity-switch causer near the target.
   - Result: MOT17 test (public detections) MOTA 52.7 / IDF1 57.9 / 2,167 ID switches; MOT16 with private detections, MOTA 69.6 / IDF1 68.6.
   - CPU: no (single-object-tracker and re-ID sub-networks).
   - Apply (Medium): the "switcher" concept is cheap. For each track, find the nearest neighbour and require that the match beats the neighbour's match by a margin. This is the same signal as ARC-SORT's margin.
   - [Source](https://arxiv.org/abs/1901.06129)
6. **SAMOT: Switcher-Aware Multi-Object Tracking and Still Another MOT Measure**, Feng et al., 2020, arXiv 2009.10338.
   - Code: none found.
   - Idea: a spatial conflict graph removes spatial switchers within a frame by solving for the optimal subgraph. Switcher-aware association uses potential temporal switchers. Also proposes the SAIDF identity measure.
   - Result: MOT17 test MOTA 55.0 / IDF1 57.2 / 2,126 ID switches (with FPN).
   - CPU: the graph step is cheap; the features are not.
   - Apply (Medium): build a conflict graph over the 3-5 group members and solve it jointly (≤ 120 permutations) rather than greedily.
   - [Source](https://arxiv.org/abs/2009.10338)
7. **The Detection and Rectification for Identity-Switch Based on Unfalsified Control**, Huang et al., 2023, arXiv 2307.14591.
   - Code: none found.
   - Idea: monitor appearance variation along each trajectory to detect that an identity switch has happened, then recover the affected objects from stored history. Also includes a strategy for ambiguous appearance matches.
   - Result: MOT17 test MOTA 79.8 / IDF1 77.9 / HOTA 63.5 / 1,662 ID switches at 8.3 FPS, against ByteTrack 80.3 / 77.3 / 63.1 / 2,196 in the same table.
   - CPU: the logic is cheap.
   - Apply (Medium): run a post-hoc "switch detector" on each track (sudden change in box height, temperature or posture after an overlap) and roll back to the pre-overlap hypothesis.
   - [Source](https://arxiv.org/abs/2307.14591)
8. **Learning Data Association for Multi-Object Tracking using Only Coordinates (TWiX / C-TWiX)**, Miah et al., Pattern Recognition 2024/25, DOI 10.1016/j.patcog.2024.111169, arXiv 2403.08018.
   - Code: "available upon publication", not found.
   - Idea: a contrastively trained Transformer (two encoders with dimension 32) scores pairs of tracklets from a past and a future window using only box coordinates, inside a cascade matching pipeline that starts from buffered IoU.
   - Result: DanceTrack test HOTA 62.1 / AssA 47.2 / IDF1 63.6, against C-BIoU 60.6 / 45.4 / 61.6, OC-SORT 54.6 / 40.2 / 54.6 and UCMCTrack 63.4 / 51.1 / 65.0. The authors note UCMCTrack needs per-sequence compensation parameters.
   - CPU: yes. A dim-32 Transformer on a handful of tracklets is well under 50 MB and a few ms.
   - Apply (Medium-High): train on simulator logs of group walks and crossings at 2 fps using only coordinates. This learns this scene's motion priors (gap → panel row → crouch) without appearance.
   - [Source](https://arxiv.org/abs/2403.08018)
9. **Learning Association via Track-Detection Matching for Multi-Object Tracking (TDLP)**, Adžemović (single author), 2025, arXiv 2512.22105.
   - Code: https://github.com/Robotmurlock/TDLP (MIT).
   - Idea: per-frame link prediction between each track and each detection, learned from data, mainly from box geometry; pose and appearance are optional.
   - Result: DanceTrack test, boxes only, HOTA 67.8 / AssA 56.1 / IDF1 72.7. With extra cues 70.1 / 59.6 / 75.8. In the same table OC-SORT scores 55.1 and MeMOTR 68.5.
   - CPU: likely yes for the bbox-only variant. Model size and CPU latency were not checked.
   - Apply (Medium-High): the strongest box-only result found. It is a candidate to replace hand-tuned gates if a small model can be trained on the simulator's tracks.
   - [Source](https://arxiv.org/abs/2512.22105)
10. **PlugTrack: Multi-Perceptive Motion Analysis for Adaptive Fusion in Multi-Object Tracking**, Kim et al., 2026, AAAI 2026, arXiv 2511.13105.
    - Code: https://github.com/VisualScienceLab-KHU/PlugTrack (no LICENSE file).
    - Idea: adaptively blends a Kalman filter with a learned motion predictor.
    - Finding: even on non-linear datasets, the Kalman filter beats learned predictors in up to 34% of cases.
    - Result: PlugTrack(DiffMOT) reaches DanceTrack test HOTA 63.3 / AssA 48.4, at 24.7-34.2 FPS on GPU.
    - CPU: the Kalman part is cheap; the learned predictors are not.
    - Apply (Low-Medium): evidence to keep the Kalman filter as default and switch to a non-linear model only when a person starts to run or turn sharply (reacting to the drone).
    - [Source](https://arxiv.org/abs/2511.13105)
11. **OccluTrack: Rethinking Awareness of Occlusion for Enhancing Multiple Pedestrian Tracking**, Gao et al., 2025, IEEE T-ITS, arXiv 2309.10360.
    - Code: none found.
    - Idea: a plug-in "abnormal motion suppression" in the Kalman filter detects and suppresses outlier motions caused by partial occlusion. Also uses occlusion-aware association.
    - Result: DanceTrack test HOTA 56.9 / IDF1 59.6, against OC-SORT 55.1 / 54.9. MOT17 test HOTA 65.7 / IDF1 81.5 / 1,368 ID switches. MOT20 (OccluTrack+) HOTA 66.7 / 429 ID switches.
    - CPU: yes for the Kalman part.
    - Apply (Medium): when a person's box shrinks or jumps because a neighbour covers part of it, do not let that pseudo-velocity enter the Kalman state. This is a common failure when people crouch beside each other at panel rows.
    - [Source](https://arxiv.org/abs/2309.10360)
12. **TOPIC: A Parallel Association Paradigm for Multi-Object Tracking under Complex Motions and Diverse Scenes (TOPICTrack)**, Cao et al., 2025, IEEE TIP, DOI 10.1109/TIP.2025.3526066, arXiv 2308.11157.
    - Code: https://github.com/holmescao/TOPICTrack (MIT).
    - Idea: two rounds of parallel matching on motion and on appearance. For each pair, the metric is chosen adaptively from the motion level. Introduces BEE24, a dataset of "similar-appearing small objects with complex motions".
    - Result: DanceTrack test HOTA 58.3 / IDF1 58.4. BEE24 HOTA 46.6 / IDF1 59.7 / 1,401 ID switches, against ByteTrack 43.2 / 56.8 / 1,303 and OC-SORT 42.7 / 55.3 / 1,435. False negatives are 6-81% lower than single-feature association.
    - CPU: the matching is cheap; the appearance reconstruction module is a network.
    - Apply (Medium): when a person moves fast, trust appearance-like cues (size, temperature); when slow, trust position.
    - [Source](https://arxiv.org/abs/2308.11157)
13. **ByteTrackV2: 2D and 3D Multi-Object Tracking by Associating Every Detection Box**, Zhang et al., 2023, arXiv 2303.15334.
    - Code: https://github.com/ifzhang/ByteTrack-V2 (MIT).
    - Idea: hierarchical association that also mines low-score boxes. A "complementary motion prediction" fuses detected velocities with the Kalman filter for abrupt motion and short disappearances. The authors note that "it is much easier for the tracker to predict object velocities in the world coordinate".
    - Result: first on the nuScenes 3D MOT leaderboard, camera 56.4% and LiDAR 70.1% AMOTA.
    - CPU: yes.
    - Apply (Medium): supports doing the velocity part of the state in ground coordinates (see Question 4).
    - [Source](https://arxiv.org/abs/2303.15334)
14. **LITE: A Paradigm Shift in Multi-Object Tracking with Efficient ReID Feature Integration**, Alikhanov et al., ICONIP 2024 (LNCS 2025), arXiv 2409.04187.
    - Code: https://github.com/Jumabek/LITE (MIT).
    - Idea: take appearance embeddings from the detector's own feature maps (YOLOv8) instead of a separate re-ID network.
    - Result: LITE:DeepSORT MOT17 HOTA 43.03 at 28.3 FPS, against DeepSORT 43.7 at 13.7 FPS. Twice as fast on MOT17, four times on MOT20.
    - CPU: yes. No extra model, which suits the 50 MB budget.
    - Apply (Medium): pool a short embedding from the existing thermal detector's neck for each box, as a weak tie-breaker in ambiguous blocks.
    - [Source](https://arxiv.org/abs/2409.04187)
15. **MambaMOT: State-Space Model as Motion Predictor for Multi-Object Tracking** (earlier title "Exploring Learning-based Motion Models in Multi-Object Tracking"), Huang et al., 2025, ICASSP 2025, arXiv 2403.10826.
    - Code: none found.
    - Idea: a Mamba state-space model replaces the Kalman filter as motion predictor.
    - Result: DanceTrack test HOTA 55.5 / AssA 38.3 / IDF1 53.9; MambaMOT+ 56.1.
    - CPU: possible but unmeasured.
    - Apply (Low): a gain of only about 1 HOTA over OC-SORT does not justify it.
    - [Source](https://arxiv.org/abs/2403.10826)
16. **TrackSSM: A General Motion Predictor by State-Space Model**, Hu et al., Science China Information Sciences 2026, arXiv 2409.00487.
    - Code: https://github.com/Xavier-Lin/TrackSSM (MIT).
    - Idea: an encoder-decoder state-space motion model (Flow-SSM) with step-by-step linear training.
    - Result, as the motion module inside ByteTrack: DanceTrack HOTA 53.8 against 47.1 for the Kalman filter and 53.7 for DiffMOT. MOT17 HOTA 74.9 against 75.0 for the Kalman filter. Motion model 5.1 M parameters.
    - CPU: the 5.1 M-parameter motion model fits in memory; CPU speed is unmeasured.
    - Apply (Low): gains appear only on erratic motion.
    - [Source](https://arxiv.org/abs/2409.00487)
17. **ETTrack: Enhanced Temporal Motion Predictor for Multi-Object Tracking**, Han et al., 2024, Applied Intelligence, arXiv 2405.15755.
    - Code: none found.
    - Idea: a temporal motion predictor trained with a momentum-correction loss on motion direction.
    - Result: DanceTrack HOTA 56.4, SportsMOT HOTA 74.4.
    - CPU: unclear.
    - Apply (Low).
    - [Source](https://arxiv.org/abs/2405.15755)
18. **DiffusionTrack: Diffusion Model For Multi-Object Tracking**, Luo et al., 2024, AAAI 2024, arXiv 2308.09905.
    - Code: https://github.com/RainBowLuoCS/DiffusionTrack (CC BY-NC 4.0, non-commercial).
    - Idea: detection and association as denoising diffusion from paired noise boxes.
    - Result: DanceTrack HOTA 52.4 / AssA 33.5 / IDF1 47.5.
    - CPU: no.
    - Apply (Low).
    - [Source](https://arxiv.org/abs/2308.09905)
19. **Towards Generalizable Multi-Object Tracking (GeneralTrack)**, Qin et al., 2024, CVPR 2024, arXiv 2406.00429.
    - Code: https://github.com/qinzheng2000/GeneralTrack (no LICENSE file).
    - Idea: point-wise to instance-wise relation framework, avoiding a manual balance between motion and appearance.
    - Result: DanceTrack test HOTA 59.2 / IDF1 59.7 / AssA 42.8.
    - CPU: no.
    - Apply (Low).
    - [Source](https://arxiv.org/abs/2406.00429)
20. **SportsMOT: A Large Multi-Object Tracking Dataset in Multiple Sports Scenes (MixSort)**, Cui et al., 2023, ICCV 2023, arXiv 2304.05170.
    - Code: https://github.com/MCG-NJU/MixSort (MIT).
    - Idea: a dataset with "similar yet distinguishable appearance" (240 videos, 150K frames). MixSort adds a MixFormer-like appearance association to motion-based trackers.
    - Result: SportsMOT test HOTA 74.1 / IDF1 74.4 (MixSort-OC).
    - CPU: no (MixFormer).
    - Apply (Low): useful only as a benchmark of uniform-team crossings.
    - [Source](https://arxiv.org/abs/2304.05170)
21. **SAMOFT: Robust Multi-Object Tracking via Region and Flow**, Wang et al., 2026, arXiv 2605.09417.
    - Code: none found.
    - Idea: SAM masks plus dense optical flow refine the Kalman prediction, and mask-centroid matching handles partly occluded or low-score detections. A training-free correction uses historical flow statistics.
    - Result: DanceTrack test HOTA 68.2 / IDF1 71.5 / AssA 57.1 when added to Hybrid-SORT (62.2), and 63.8 when added to OC-SORT (54.6).
    - Speed falls from 28.6 to 14.1 FPS on GPU when SAM and flow are added.
    - CPU: no.
    - Apply (Low-Medium): the "centroid of the warm pixel blob" idea is cheap in thermal (threshold the box), even though SAM is not.
    - [Source](https://arxiv.org/abs/2605.09417)
22. **No Train Yet Gain: Towards Generic Multi-Object Tracking in Sports and Beyond (McByte)**, Stańczyk et al., 2025, arXiv 2506.01373.
    - Code: https://github.com/tstanczyk95/McByte (MIT).
    - Idea: a temporally propagated segmentation mask is an extra association cue; training-free.
    - Result: DanceTrack val HOTA 62.3; SportsMOT test HOTA 76.9 / IDF1 77.5. Runs at 3-5 FPS.
    - CPU: no.
    - Apply (Low).
    - [Source](https://arxiv.org/abs/2506.01373)
23. **MOTRv2: Bootstrapping End-to-End Multi-Object Tracking by Pretrained Object Detectors**, Zhang et al., 2023, CVPR 2023, arXiv 2211.09791.
    - Code: https://github.com/megvii-research/MOTRv2 (MIT file; GitHub reports NOASSERTION).
    - Idea: YOLOX proposals feed MOTR's track queries.
    - Result: DanceTrack HOTA 73.4, first in the group-dance challenge.
    - CPU: no.
    - Apply (Low): the upper bound for appearance-uniform crossing, on GPU.
    - [Source](https://arxiv.org/abs/2211.09791)
24. **Bridging the Gap Between End-to-end and Non-End-to-end Multi-Object Tracking (CO-MOT)**, Yan et al., ICLR 2025, arXiv 2305.12724.
    - Code: https://github.com/BingfengYan/CO-MOT (MIT).
    - Idea: "coopetition" label assignment with shadow queries.
    - Result: DanceTrack test HOTA 69.4 / AssA 58.9 / IDF1 71.9 with 38% of MOTRv2's FLOPs.
    - CPU: no.
    - Apply (Low).
    - [Source](https://arxiv.org/abs/2305.12724)
25. **MOTRv3: Release-Fetch Supervision for End-to-End Multi-Object Tracking**, Yu et al., 2023, arXiv 2305.14298.
    - Code: none found.
    - Idea: balances label assignment between detection and track queries without an extra detector.
    - Result: abstract-level only.
    - CPU: no.
    - Apply (Low).
    - [Source](https://arxiv.org/abs/2305.14298)
26. **Motion-Aware Transformer for Multi-Object Tracking (MATR)**, Yang et al., 2025, arXiv 2509.21715.
    - Code: none found.
    - Idea: predicts object motion to update track queries before decoding.
    - Result: DanceTrack HOTA 71.3 with extra data (+9 over MOTR without), SportsMOT 72.2.
    - CPU: no.
    - Apply (Low).
    - [Source](https://arxiv.org/abs/2509.21715)
27. **Gated Temporal Fusion Transformers for Robust Multi-Object Tracking**, Kim et al., 2026, WACV 2026, DOI 10.1109/WACV61042.2026.00440.
    - Code: none found.
    - Idea: encoder-level tracklet memory plus cosine-gated multi-frame fusion; plugs into TransTrack, MeMOTR and MOTIP.
    - Result: SportsMOT HOTA 76.4.
    - CPU: no.
    - Apply (Low).
    - [Source](https://doi.org/10.1109/wacv61042.2026.00440)
28. **TGFormer: Transformer with Track Query Group for Multi-Object Tracking**, Zeng et al., 2025, AAAI 2025, DOI 10.1609/aaai.v39i9.33065.
    - Code: none found.
    - Idea: each target keeps a group of track queries for different occlusion levels, updated by an occlusion-aware memory updater.
    - Result: "competitive" on MOTChallenge and DanceTrack; numbers not extracted.
    - CPU: no.
    - Apply (Low-Medium): the idea of one track keeping several appearance states (visible, partly hidden, crouched) maps to keeping multiple thermal templates per person.
    - [Source](https://doi.org/10.1609/aaai.v39i9.33065)
29. **Quasi-Dense Similarity Learning for Multiple Object Tracking (QDTrack)**, Pang et al., 2021, CVPR 2021, arXiv 2006.06664.
    - Code: SysCV/qdtrack (Apache-2.0).
    - Idea: contrastive learning over hundreds of region proposals per image pair.
    - Result: MOT17 MOTA 68.7 at 20.3 FPS (GPU); large drop in ID switches on BDD100K and Waymo.
    - CPU: no.
    - Apply (Low).
    - [Source](https://arxiv.org/abs/2006.06664)
30. **Global Tracking Transformers (GTR)**, Zhou et al., 2022, CVPR 2022, arXiv 2203.13250.
    - Code: https://github.com/xingyizhou/GTR (Apache-2.0).
    - Idea: trajectory queries group detections from a short window into tracks globally rather than pairwise.
    - Result: MOT17 MOTA 75.3 / HOTA 59.1; TAO +7.7 track mAP.
    - CPU: no.
    - Apply (Low): supports the "decide over a window, not per frame" principle.
    - [Source](https://arxiv.org/abs/2203.13250)
31. **Deep Affinity Network for Multiple Object Tracking (DAN)**, Sun et al., IEEE TPAMI (online 2019), arXiv 1810.11780.
    - Code: https://github.com/shijieS/SST (no LICENSE file).
    - Idea: learns affinities over all detection pairs between two frames, with explicit "enter or leave" handling.
    - Result: evaluated on MOT15, MOT17 and UA-DETRAC; numbers not extracted.
    - CPU: no.
    - Apply (Low).
    - [Source](https://arxiv.org/abs/1810.11780)
32. **Multi-object Tracking with Neural Gating Using Bilinear LSTM (MHT-bLSTM)**, Kim et al., 2018, ECCV 2018, DOI 10.1007/978-3-030-01237-3_13.
    - Code: none found.
    - Idea: multiple-hypothesis tracking whose track-scoring model is a bilinear LSTM over long appearance and motion history.
    - Result: MOT17 MOTA 47.5 / IDF1 51.9 / 2,069 ID switches (as tabulated in the SAC paper).
    - CPU: the MHT itself is feasible for 5 targets; the LSTM scorer is small.
    - Apply (Medium): an MHT restricted to group members is tractable at n ≤ 5.
    - [Source](https://openaccess.thecvf.com/content_ECCV_2018/papers/Chanho_Kim_Multi-object_Tracking_with_ECCV_2018_paper.pdf); [numbers](https://arxiv.org/abs/1901.06129)
33. **Towards Real-Time Multi-Object Tracking (JDE)**, Wang et al., 2020, ECCV 2020, arXiv 1909.12605.
    - Code: https://github.com/Zhongdao/Towards-Realtime-MOT (MIT).
    - Idea: a joint detector and embedding head in one network.
    - Result: MOT16 MOTA 64.4 at 22-40 FPS (GPU).
    - CPU: a detector-embedded head adds little cost.
    - Apply (Medium): same use as LITE, via a jointly trained embedding head on the thermal detector.
    - [Source](https://arxiv.org/abs/1909.12605)
34. **Tracking Pedestrian Heads in Dense Crowd (CroHD, HeadHunter)**, Sundararaman et al., 2021, CVPR 2021, arXiv 2103.13516.
    - Code: none verified.
    - Idea: track heads instead of bodies when crowd density hides bodies. 9 sequences, 11,463 frames, 2.28 M heads, 5,230 tracks. Proposes the IDEucl metric (identity preserved over the longest distance).
    - CPU: detector-dependent.
    - Apply (Low-Medium): in thermal the head is the warmest compact blob. A head-point track is less affected by overlapping bodies when people stand close.
    - [Source](https://arxiv.org/abs/2103.13516)
- Context numbers for prior-catalogue trackers, from new papers' tables (not new items):
  - DanceTrack test HOTA: SparseTrack 55.5, UCMCTrack 63.4, OC-SORT 54.6, ByteTrack 51.9, C-BIoU 60.6 — [C-TWiX](https://arxiv.org/abs/2403.08018); Hybrid-SORT 62.2 — [OA-SORT](https://arxiv.org/abs/2603.06034).

### Inferences
- The failure described (group bunches or crosses, the tracker loses who is who, reports are held back, people are missed) needs more than better matching. It needs a tracker that knows when it is unsure. MAATrack (ambiguity by similar distances) and ARC-SORT (permutation margin τm = 0.2) give two cheap, published ways to detect that from the cost matrix alone.
- They also give two ways to resolve it: a 10-best MHT on the ambiguous sub-block, or two hypotheses with at most one corrective swap. Both are microseconds at n ≤ 5, well inside 100 ms on 2 cores.
- For the "report each person exactly once" rule, the count and the identities can be decoupled. An ambiguous block of k tracks still has k people, so its members can be reported as soon as each has enough clean frames. Only the label-to-history mapping stays open, and the ARC-SORT corrective swap can fix that later without a second report. This is my inference; no paper evaluates a "report once" objective.
- Three cheap guards against identity contamination stack well:
  - no signature update under overlap (FC-Track IoA);
  - occlusion-weighted cost and update from bottom-edge depth order (OA-SORT, +2 HOTA as a plug-in on four trackers);
  - no velocity update from partly occluded boxes (OccluTrack).
- Learned association is now feasible on CPU if it uses coordinates only: C-TWiX (dimension-32 Transformer) and TDLP-bbox (DanceTrack 67.8 HOTA). Since a simulator exists, such a model could be trained on simulated group walks at the real frame rate. The heavy end-to-end trackers (MOTRv2/v3, CO-MOT, MeMOTR, SambaMOTR, MATR, GTF, TGFormer, SAMOFT, McByte) are out of budget.

### Gaps
- No paper reports CPU-only (2-core) timings for TDLP or C-TWiX; model sizes and CPU latency were not verified.
- ARC-SORT and FC-Track are 2026 preprints without released code. The ARC-SORT +1.0 HOTA is on sports and dance data with RGB appearance, so the gain with weak thermal cues is unknown.
- OA-SORT's headline test numbers may include re-ID features from Hybrid-SORT. The paper's ablation has rows with and without re-ID, but which setting the test-set table used was not stated in the part read.
- No association method was found evaluated specifically on groups of 3-5 people (all benchmarks mix group sizes), or at 15-40 px thermal scale.

## 2. What works for tracking through full occlusion and re-entry (track re-activation, long-term memory, occlusion reasoning, track-level re-ID)?

### Takeaway
The strongest CPU-friendly evidence is for logic-based occlusion handling:
- remember which track hid which, and re-activate the hidden one inside a gate that grows with its speed × time hidden (TMOH);
- lower the expected detection probability of tracks that are probably occluded or far away, so they survive missed detections instead of being replaced by new IDs (LRFS fuzzy detection model, expected-probability-of-detection model).

Learned memory (MeMOT, MeMOTR) and learned occlusion reasoning (PermaTrack, ArTIST) help too, but need GPUs. Re-ID after re-entry saturates at around 50 frames of memory in the LRFS ablation.

### Cited Findings
35. **Improving Multiple Pedestrian Tracking by Track Management and Occlusion Handling (TMOH)**, Stadler et al., 2021, CVPR 2021, DOI 10.1109/CVPR46437.2021.01081.
    - Code: none found.
    - Idea: when two people cross and one box disappears, the surviving track is marked "occluding" and the lost one "occluded by" it. A new detection re-activates the occluded track if ‖p_D − p_T‖ ≤ ‖v_T‖ · t_inactive · α, using the occluded track's motion model plus camera-motion compensation.
    - It replaces a re-ID network and beats it on IDF1 across "inactive patience" 10-100 frames. Tracking is also run in both time directions and tracklets are merged.
    - Result (public detections, online): MOT16 test MOTA 63.2 / IDF1 63.5 / 635 ID switches; MOT17 62.1 / 62.8 / 1,897; MOT20 60.1 / 61.2 / 2,342. Offline bidirectional on MOT17: 65.1 / 65.8.
    - CPU: yes (pure logic).
    - Apply (High): when a person vanishes behind or next to a groupmate, or lies flat behind a panel row, keep an "occluded-by" link. Re-activate within a growing radius instead of opening a new identity, which would become a duplicate report.
    - [Source](https://openaccess.thecvf.com/content/CVPR2021/papers/Stadler_Improving_Multiple_Pedestrian_Tracking_by_Track_Management_and_Occlusion_Handling_CVPR_2021_paper.pdf)
36. **Visual Multi-Object Tracking with Re-Identification and Occlusion Handling using Labeled Random Finite Sets**, Van Ma et al., 2024, Pattern Recognition 156:110785, arXiv 2407.08872.
    - Code: https://github.com/linh-gist/VisualRFS (MIT). The arXiv page also links linh-gist/mv-glmb-ab (MIT).
    - Idea: GLMB and LMB filters with a fuzzy detection model. Detection probability is lowered from the overlap ratio with other tracks and the box size, so occluded or far tracks keep existence probability. Tracks that leave keep their appearance in a "recall" store; a reappearing detection is matched to it before a birth.
    - Result: MOT16 test GLMB MOTA 75.0 / IDF1 72.4 / HOTA 59.4 / 1,042 ID switches; MOT17 GLMB 73.9 / 71.5 / 3,255 and LMB 71.3 / 70.6 / HOTA 58.3 / 2,151.
    - Removing appearance and recall "significantly" degrades HOTA, ID switches and IDF1 ("objects are assigned to new IDs after occlusion").
    - The recall window saturates at about 50 frames for GLMB; LMB drops beyond 200.
    - Runs at 54-108 FPS for the filter on a Threadripper 2950X CPU, with no GPU for the filters.
    - CPU: yes (measured on CPU).
    - Apply (High): (a) make the detection probability depend on overlap with groupmates and on range; (b) keep departed tracks recallable for a bounded time, with the window set from the patrol's revisit time rather than frames; (c) consult the recall store before every "new person".
    - [Source](https://arxiv.org/abs/2407.08872)
37. **Online Multi-Object Tracking with δ-GLMB Filter based on Occlusion and Identity Switch Handling (MOMOT)**, Abbaspour et al., 2020, arXiv 2011.10111.
    - Code: none found.
    - Idea: associates measurements to "disappeared" tracks with a one-step δ-GLMB update, before births are considered. Includes an identity-switch recovery step and a birth model that removes clutter.
    - Result: MOT15 test MOTA 40.0 / 307 ID switches; MOT17 MOTA 55.5 / IDF1 63.4 / 1,333 ID switches.
    - CPU: yes.
    - Apply (Medium): the same "unassigned detections are first candidates for reappearance, then for birth" order.
    - [Source](https://arxiv.org/abs/2011.10111)
38. **Occlusion-Aware Multi-Object Tracking via Expected Probability of Detection**, Krejčí et al., 2026, IEEE Transactions on Aerospace and Electronic Systems, arXiv 2511.20239.
    - Code: none found.
    - Idea: the probability of detection of each object depends on all other objects, through a reduced Palm density. It is applied in a multi-Bernoulli mixture filter, with a pedestrian model referenced to the ground plane.
    - Result: on MOT17-02, -04 and -09, the proposed filter tracks a larger share of occluded pedestrians among its true positives than the baseline: 0.274 vs 0.235, 0.154 vs 0.139 and 0.206 vs 0.195. It also has fewer missed pedestrians.
    - CPU: yes (filtering).
    - Apply (Medium-High): the principled version of "a person directly behind a groupmate along the line of sight is expected to be missed, so do not delete or duplicate them".
    - [Source](https://arxiv.org/abs/2511.20239)
39. **Learning to Track with Object Permanence (PermaTrack)**, Tokmakov et al., 2021, ICCV 2021, arXiv 2103.14258.
    - Code: https://github.com/TRI-ML/permatrack (MIT).
    - Idea: an end-to-end detector-tracker trained on synthetic video with ground truth for invisible objects, so it learns to keep localising people during full occlusion.
    - Result: state of the art at publication on KITTI and MOT17 thanks to "robustness to occlusions"; numbers not extracted.
    - CPU: no.
    - Apply (Low-Medium): the training idea (a synthetic simulator with labels for hidden people) is available here even if the network is not.
    - [Source](https://arxiv.org/abs/2103.14258)
40. **Probabilistic Tracklet Scoring and Inpainting for Multiple Object Tracking (ArTIST)**, Saleh et al., 2021, CVPR 2021, arXiv 2012.02337.
    - Code: none found.
    - Idea: an autoregressive motion model scores tracklet proposals by likelihood and inpaints the missing part of a trajectory during long occlusions.
    - Result: MOT17 test MOTA 62.3 / IDF1 59.7 / 2,062 ID switches (ArTIST-C), against CenterTrack 61.5 / 59.6 / 2,583.
    - CPU: the motion model is small; CPU timing unmeasured.
    - Apply (Medium): score "is this reappearing person the same one who vanished?" by the likelihood of the in-filled path under a learned walking or crouching prior.
    - [Source](https://arxiv.org/abs/2012.02337)
41. **MeMOT: Multi-Object Tracking with Memory**, Cai et al., 2022, CVPR 2022 (oral), arXiv 2203.16761.
    - Code: none found.
    - Idea: a large spatio-temporal memory of identity embeddings with transformer encoding and decoding, which links objects "after a long time span".
    - Result: numbers not extracted.
    - CPU: no.
    - Apply (Low).
    - [Source](https://arxiv.org/abs/2203.16761)
42. **MeMOTR: Long-Term Memory-Augmented Transformer for Multi-Object Tracking**, Gao et al., 2023, ICCV 2023, arXiv 2307.15700.
    - Code: https://github.com/MCG-NJU/MeMOTR (MIT).
    - Idea: long-term memory injected into track embeddings through memory attention.
    - Result: DanceTrack test HOTA 68.5 / AssA 58.4 / IDF1 71.2 (DAB-Deformable-DETR); 63.4 with standard Deformable DETR.
    - CPU: no.
    - Apply (Low).
    - [Source](https://arxiv.org/abs/2307.15700)
43. **MAT: Motion-Aware Multi-Object Tracking**, Han et al., 2022, Neurocomputing, arXiv 2009.04794.
    - Code: none found.
    - Idea: a "dynamic reconnection context" module for long-range motion-based reconnection. Cyclic pseudo-observation updates fill gaps caused by occlusion or blur; a 3D integral image prunes impossible track-detection links.
    - Result: claimed superior performance on MOT16 and MOT17 "with high efficiency"; numbers not extracted.
    - CPU: yes.
    - Apply (Medium): feed pseudo-observations during short hides so the Kalman state does not drift. Prune re-link candidates by space-time feasibility, using walking speed and walls or fences.
    - [Source](https://arxiv.org/abs/2009.04794)
44. **Learning to Track: Online Multi-Object Tracking by Decision Making (MDP)**, Xiang et al., 2015, ICCV 2015, DOI 10.1109/ICCV.2015.534.
    - Code: none verified.
    - Idea: each target is a Markov decision process with Active, Tracked, Lost and Inactive states. A learned policy decides when a lost target is re-associated or terminated.
    - Result: MOT15 test MOTA 30.3 / 680 ID switches.
    - CPU: yes.
    - Apply (Medium): an explicit Lost state with its own re-association policy, separate from Tracked, is the right place for "out of view" and "hidden" people.
    - [Source](https://openaccess.thecvf.com/content_iccv_2015/papers/Xiang_Learning_to_Track_ICCV_2015_paper.pdf)
45. **Confidence-Based Data Association and Discriminative Deep Appearance Learning for Robust Online Multi-Object Tracking**, Bae et al., 2018, IEEE TPAMI 40(3), DOI 10.1109/TPAMI.2017.2691769.
    - Code: none found.
    - Idea: tracklet confidence comes from detectability and continuity. High-confidence tracklets grow locally with detections; fragmented low-confidence ones are linked globally to others.
    - Result: numbers not extracted.
    - CPU: the association part yes.
    - Apply (Medium): tie report eligibility to a tracklet-confidence score, so fragments that may belong to an already-reported person are linked before any report.
    - [Source](https://doi.org/10.1109/tpami.2017.2691769)
46. **Real-time Multiple People Tracking with Deeply Learned Candidate Selection and Person Re-Identification (MOTDT)**, Chen et al., 2018, ICME 2018, arXiv 1809.04427.
    - Code: none found.
    - Idea: candidates come from both detector outputs and track predictions, so missed or occluded people are still proposed. They are scored by a shared fully convolutional network, then matched with re-ID.
    - Result: MOT16 test MOTA 47.6 / IDF1 50.9 / 792 ID switches at 20.6 FPS.
    - CPU: partly.
    - Apply (Medium): treat the Kalman-predicted box of a lost group member as a candidate detection, scored by the thermal detector's response at that location.
    - [Source](https://arxiv.org/abs/1809.04427)
47. **Multiple Object Tracking based on Occlusion-Aware Embedding Consistency Learning**, Hu et al., 2024, ICASSP 2024, arXiv 2311.02572.
    - Code: none found.
    - Idea: an occlusion prediction module plus occlusion-aware association, so embeddings from occluded frames do not break re-association.
    - Result: numbers not extracted.
    - CPU: no (JDE-style network).
    - Apply (Low-Medium): the same principle as FC-Track.
    - [Source](https://arxiv.org/abs/2311.02572)
48. **Occlusion-Aware Detection and Re-ID Calibrated Network for Multi-Object Tracking (ORCTrack)**, Su et al., 2023, arXiv 2308.15795.
    - Code: none found.
    - Idea: occlusion-aware attention in the detector and a re-ID calibration, evaluated on drone data (VisDrone2021-MOT) and KITTI.
    - Result: numbers not extracted.
    - CPU: no.
    - Apply (Low).
    - [Source](https://arxiv.org/abs/2308.15795)
49. **FastTracker: Real-Time and Accurate Visual Tracking**, Hashempoor et al., 2025, arXiv 2508.14370.
    - Code: https://github.com/Hamidreza-Hashempoor/FastTracker (MIT).
    - Idea: occlusion-aware re-identification for heavily occluded objects, plus tracklet refinement from scene structure (lane directions, crosswalks, road boundaries).
    - Result: MOT17 test HOTA 66.4 / IDF1 82.0 / 885 ID switches; MOT20 65.7 / 81.0 / 684.
    - CPU: likely, for the association part.
    - Apply (Medium): the scene-prior idea maps directly to the fence gap and panel-row aisles. People can only enter through the gap and move along aisles, which constrains re-links and refines tracklets.
    - [Source](https://arxiv.org/abs/2508.14370)

### Inferences
- The two CPU-feasible papers with the clearest evidence point to the same design. A missed person next to a groupmate should remain an existing person, not a new one:
  - TMOH: occluding/occluded links, with re-activation radius proportional to speed × time hidden;
  - LRFS: overlap- and size-dependent detection probability, plus a recall store.
- Most duplicate reports probably come from violating this, but that is an inference from the problem description, not measured here.
- A short memory is enough for identity, but the re-entry window should be set in time, not frames. LRFS saturates at about 50 frames (MOT16 at 30 fps, about 1.7 s). With a patrol drone the relevant gap is the time until the camera returns, so a recall store keyed by ground position and time (Question 4) is likely needed.
- MDP's Lost state and MOTDT's predicted-box candidates suggest scoring the detector's own response at the predicted position of a hidden person. A crouched or lying person may still give a sub-threshold detection there.

### Gaps
- No paper evaluates re-entry after the camera itself has looked away (patrol re-visit) rather than after occlusion within a static view.
- PermaTrack, MeMOT, MAT and Bae & Yoon headline numbers were not extracted.
- There is no thermal or low-light evaluation of TMOH- or LRFS-style occlusion handling.

## 3. What has been shown for UAV / aerial MOT and for thermal-infrared or low-light MOT (low texture, small targets, camera motion)?

### Takeaway
New UAV evidence (DynUAV, 2026) shows that motion-only trackers degrade most under drone ego-motion:

| Tracker on DynUAV | HOTA | ID switches |
|---|---|---|
| ByteTrack | 53.6 | 3,136 |
| OC-SORT | 51.7 | 1,660 |
| BoT-SORT | 59.9 | 1,274 |
| Deep OC-SORT | 61.1 | 567 |

The appearance-using trackers (BoT-SORT, Deep OC-SORT) degrade least. Detector-integrated lightweight embeddings (YOLOv8n neck heads) cut ID switches by 58.7% against DeepSORT at 2.6× the speed on UAV vehicles.

Thermal multi-person tracking is still mostly covered by benchmarks already in the prior catalogue. The new items here are low-light RGB (LMOT, CRTrack), aerial pedestrians at 2 fps (AerialMPTNet), onboard UAV tracking on embedded hardware (WildLive), and group-living animals from the air.

### Cited Findings
50. **Breaking Smooth-Motion Assumptions: A UAV Benchmark for Multi-Object Tracking in Complex and Adverse Conditions (DynUAV)**, Ye et al., 2026, arXiv 2603.05970.
    - OpenAlex lists it under CVPR 2026; not verified.
    - Code: none found.
    - Idea: a benchmark of 42 sequences and 1.7 M boxes (vehicles, pedestrians, construction machines) with intense ego-motion, scale and viewpoint change and blur.
    - Result, HOTA / IDF1 / ID switches:

      | Tracker | HOTA | IDF1 | ID switches |
      |---|---|---|---|
      | Deep OC-SORT | 61.09 | 72.25 | 567 |
      | StrongSORT | 60.87 | 71.21 | 1,394 |
      | BoT-SORT | 59.86 | 68.81 | 1,274 |
      | BoostTrack | 53.71 | 63.77 | 609 |
      | ByteTrack | 53.59 | 60.78 | 3,136 |
      | OC-SORT | 51.73 | 58.12 | 1,660 |

    - The largest drops relative to MOT17 are for motion-only trackers.
    - CPU: not applicable (benchmark).
    - Apply (Medium): evidence that a hovering or patrolling drone should compensate ego-motion from telemetry (ground-plane state, Question 4) or add some identity cue. Pure image-space IoU or Kalman tracking is the weakest option.
    - [Source](https://arxiv.org/abs/2603.05970)
51. **Detector-Integrated Multi-Cue Association for Occlusion-Aware UAV Multi-Object Tracking**, Chou et al., 2026, arXiv 2611.00105.
    - Code: none found.
    - Idea: light projection heads on the YOLOv8n neck extract embeddings by ROIAlign in the detector's single forward pass. The cost combines motion, IoU and appearance with ablated weights, plus low-score rescue and "appearance-memory protection".
    - Result: UAVDT (vehicles) MOTA 21.56 / HOTA 31.00 / IDF1 37.87 at 78.11 FPS. ID switches are 58.7% lower than DeepSORT at 2.6× the speed, but ByteTrack and OC-SORT still have fewer ID switches.
    - Single cues: IoU alone gives the best MOTA, HOTA and IDF1, while appearance alone produces the most ID switches for small targets.
    - CPU: YOLOv8n-class.
    - Apply (Medium-High): the cheapest way to get an identity cue on the existing thermal detector. Expect it to help only as a tie-breaker; for small targets, IoU or motion should stay primary.
    - [Source](https://arxiv.org/abs/2611.00105)
52. **AerialMPTNet: Multi-Pedestrian Tracking in Aerial Imagery Using Temporal and Graphical Features**, Kraus et al., 2020, ICPR 2020, arXiv 2006.15457.
    - Code: none found.
    - Idea: Siamese appearance + LSTM motion + a GraphCNN over neighbouring pedestrians, for geo-referenced aerial imagery at about 2 fps with pedestrians as small as 4 × 4 px. Introduces the AerialMPT dataset (307 frames, 44,740 pedestrians).
    - Result: MOTA −16.2 (KIT AIS) and −23.4 (AerialMPT), the best of those compared. Adding LSTM and GCNN to the appearance-only baseline gains +18.8 and +13.8 MOTA.
    - CPU: small networks, but unmeasured.
    - Apply (Medium): an independent result that, at about 2 fps and tiny size, neighbour-graph (group) and motion cues add more than appearance.
    - [Source](https://arxiv.org/abs/2006.15457)
53. **Global-Local and Occlusion Awareness Network for Object Tracking in UAVs (GLOA)**, Shi et al., 2023, IEEE JSTARS 16:8834-8844, DOI 10.1109/JSTARS.2023.3308042 (open access).
    - Code: none found.
    - Idea: a detector with global-local blocks and identity branches, plus occlusion-aware data association with different metrics for high- and low-score detections.
    - Result: "two public datasets"; numbers not extracted.
    - CPU: no.
    - Apply (Low).
    - [Source](https://doi.org/10.1109/jstars.2023.3308042)
54. **WildLive: Near Real-time Visual Wildlife Tracking onboard UAVs**, Dat et al., 2025, arXiv 2504.10165.
    - Code: none verified.
    - Idea: onboard multi-animal detection and tracking that combines sparse optical flow tracking with mission-specific detection on high-resolution video.
    - Result: 17.81 FPS for HD and 7.53 FPS for 4K on a Jetson Orin AGX.
    - CPU: optical-flow tracking is CPU-friendly.
    - Apply (Medium): sparse optical flow (Lucas-Kanade on a few hot-spot features per person) between detector frames is a cheap way to carry identities through 1-2 frame detector dropouts.
    - [Source](https://arxiv.org/abs/2504.10165)
55. **Multi-Object Tracking in the Dark (LMOT / LTrack)**, Wang et al., 2024, CVPR 2024, arXiv 2405.06600.
    - Code: https://github.com/ying-fu/LMOT (no LICENSE file).
    - Idea: a dual-camera dataset of aligned low-light and well-lit RAW video (32 sequences, 35K frames, 815K boxes). LTrack learns from low-light images directly, with an adaptive low-pass downsampling module.
    - Result: HOTA 29.4 with ByteTrack association against 28.0 for the low-light-trained baseline; 29.8 against 28.8 with OC-SORT.
    - CPU: no (about 100 M parameters).
    - Apply (Low): a visible-light low-light result. The small HOTA gain shows that image enhancement contributes little next to association.
    - [Source](https://arxiv.org/abs/2405.06600)
56. **CRTrack: Low-Light Semi-Supervised Multi-object Tracking Based on Consistency Regularization**, Zhao et al., arXiv 2502.16809.
    - Venue: OpenAlex lists Journal of Imaging 12(9):440, 2026 (DOI 10.3390/jimaging12090440); a search summary said Neurocomputing 2025. The two disagree.
    - Code: https://github.com/ZJZhao123/CRTrack (no LICENSE file).
    - Idea: the LLMOT dataset (11,580 images, of which 5,316 are night-darkened MOT17 frames) and a teacher-student semi-supervised tracker.
    - Result: LLMOT HOTA 62.472 / MOTA 71.544 / IDF1 75.864.
    - CPU: no.
    - Apply (Low): the semi-supervised idea (pseudo-labels on unlabelled night video) could transfer to unlabelled thermal flight logs.
    - [Source](https://arxiv.org/abs/2502.16809)
57. **Tracking Feral Horses in Aerial Video Using Oriented Bounding Boxes**, Takizawa et al., 2026, AROB-ISBC 2026, arXiv 2603.03604.
    - Code: none found.
    - Idea: oriented boxes for top-view tracking of whole groups of group-living animals with high density and varied orientation, where axis-aligned boxes degrade.
    - Result: numbers not extracted.
    - CPU: detector-dependent.
    - Apply (Low): relevant only for people lying flat (non-upright boxes).
    - [Source](https://arxiv.org/abs/2603.03604)
- Further UAV entries listed under other questions:
  - SocialTrack (UAVDT; Question 5);
  - ORCTrack (VisDrone2021-MOT; Question 2);
  - "Stay Local or Go Global" (thermal drone wildlife; Question 4);
  - Eye in the Sky and Memory Maps (Question 4).

### Inferences
- Across DynUAV, the UAV multi-cue paper and AerialMPTNet:
  - at small sizes and with drone motion, motion-only image-space association is the weakest choice;
  - appearance alone is also unreliable for small targets;
  - the winning combination is motion (preferably ego-motion compensated), plus a weak learned cue from the detector itself, plus neighbour or group context.
- No new thermal multi-person drone tracker was found beyond the prior catalogue. The thermal-specific evidence here is indirect: the "Stay Local" thermal wildlife paper (Question 4), and low-light RGB trackers whose gains come mainly from the detector.

### Gaps
- No drone-borne thermal benchmark with person identities at 15-40 px and groups of 3-5 was found in 2025-2026 beyond those already catalogued.
- GLOA, ORCTrack and WildLive numbers for people specifically were not extracted.
- The UAV multi-cue result is on vehicles, not people.

## 4. Ground-plane / homography tracking from a moving aerial camera: does tracking in world coordinates instead of image coordinates reduce identity switches?

### Takeaway
Yes, for identity switches and fragmentation, but with caveats. In the ISPRS 2022 paper, mapping detections to an estimated ground plane and using an ellipse IoU in metric space cut MOT17 ID switches to 933, against 1,647-2,065 for comparable trackers. IDF1 was lower in the same table.

A 2026 thermal-drone wildlife study tracks geo-referenced boxes using drone position, camera pose and an elevation model; its numeric results were not retrievable. Several other works (memory maps from UAV metadata, drone 3D localisation, ByteTrackV2's world-frame velocities, expected-Pd models referenced to the ground plane) support world-frame state. However, none of them measures at an 18 m altitude and 45-75 m range.

### Cited Findings
58. **Multiple Object Tracking Using a Transform Space**, Li et al., 2022, ISPRS Annals V-4-2022:137-144, DOI 10.5194/isprs-annals-V-4-2022-137-2022 (CC BY 4.0).
    - Code: none found.
    - Idea: detections are transformed from image space to an estimated ground plane, where pedestrian trajectories are predicted. Association uses a "physical ellipse IoU" in ground space instead of pixel IoU, plus learned appearance. "Occluded pedestrians in image space can be well separated in a rectified ground plane".
    - Result: MOT17 test ID switches 933, against SORT 4,852, mfi_tst 2,065 and SLA_Track 1,647; fragments 3,198. MOT16 ID switches 321 against 616-643; MOT15 244 against 558-1,290.
    - However, IDF1 is lower (MOT17 42.7 against 58.8 and 63.4 for those trackers) at similar MOTA.
    - CPU: yes.
    - Apply (Medium-High): direct evidence for a metric-space gate and overlap (ellipse IoU on the ground) to keep neighbours apart. The IDF1 drop warns that ground-space gating alone does not hold long identities.
    - [Source](https://isprs-annals.copernicus.org/articles/V-4-2022/137/2022/isprs-annals-V-4-2022-137-2022.pdf)
59. **Stay Local or Go Global: Geo-Referenced Bounding Boxes for Tracking Wildlife in Thermal Drone Videos**, Praschl et al., 2026, IET Computer Vision 20(1):e70077, DOI 10.1049/cvi2.70077.
    - Code: not verified.
    - Idea: thermal drone video in forests (low texture, occlusion, changing viewpoints). Detections are projected into world coordinates using drone localisation, camera pose and elevation models, and tracking runs in metric space; the title compares this with image-space ("local") tracking.
    - Result: a search summary says metric-space tracking "improves identity preservation"; the paper's numbers could not be retrieved (publisher and repository blocked automated access).
    - CPU: yes (projection).
    - Apply (High; numbers to be checked): the closest published setting to this problem — thermal, drone, individuals, occlusion, world-frame tracking.
    - [Source](https://documentserver.uhasselt.be/handle/1942/49837); [DOI](https://doi.org/10.1049/cvi2.70077)
60. **Eye in the Sky: Drone-Based Object Tracking and 3D Localization**, Zhang et al., 2019, ACM Multimedia 2019, arXiv 1910.08259.
    - Code: none found.
    - Idea: the TrackletNet Tracker on a drone, plus ground-plane estimation and back-projection of tracked ground objects to metric 3D positions. Uses camera calibration, height and pose from visual odometry.
    - Result: localisation and tracking on VisDrone2018; numbers not extracted.
    - CPU: the localisation part yes.
    - Apply (Medium): a recipe for "track in the image, store and compare in metres".
    - [Source](https://arxiv.org/abs/1910.08259)
61. **Memory Maps for Video Object Detection and Tracking on UAVs**, Kiefer et al., 2023, arXiv 2303.03508.
    - Code: none found.
    - Idea: a "memory map" of object positions in world coordinates built from UAV metadata. It boosts detection and tracking confidences for short- and long-term single- and multi-object tracking.
    - Result: abstract-level ("improved performance").
    - CPU: yes.
    - Apply (Medium-High): a world-coordinate map of where people were last seen, with time, is the natural re-entry memory for a patrol that looks away and back (links Question 2).
    - [Source](https://arxiv.org/abs/2303.03508)
62. **Tracking People by Predicting 3D Appearance, Location & Pose (PHALP)**, Rajasegaran et al., 2022, CVPR 2022, arXiv 2112.04477.
    - Code: brjathu/PHALP (MIT; the SMPL body model has its own licence).
    - Idea: lift each person to 3D (pose, location, appearance) and predict future 3D states for association.
    - Result: PoseTrack 541 ID switches / IDF1 76.4 / HOTA 52.9.
    - CPU: no.
    - Apply (Low): only the principle (associate in 3D, where neighbours separate) transfers.
    - [Source](https://arxiv.org/abs/2112.04477)
63. **Humans in 4D: Reconstructing and Tracking Humans with Transformers (4DHumans)**, Goel et al., 2023, ICCV 2023, arXiv 2305.20091.
    - Code: shubham-goel/4D-Humans (MIT).
    - Idea: HMR 2.0 meshes feed a 3D tracker.
    - Result: state of the art for monocular people tracking; numbers not extracted.
    - CPU: no.
    - Apply (Low).
    - [Source](https://arxiv.org/abs/2305.20091)
64. **CoMotion: Concurrent Multi-person 3D Motion**, Newell et al., 2025, ICLR 2025, arXiv 2504.12186.
    - Code: apple/ml-comotion (Apple custom licence, "All Rights Reserved" wording).
    - Idea: detects and tracks 3D poses of many people from one camera stream, coherent through crowding and occlusion.
    - Result: "faster and more accurate" tracking than prior 3D systems; numbers not extracted.
    - CPU: no.
    - Apply (Low).
    - [Source](https://arxiv.org/abs/2504.12186)
65. **Beyond Pixels: Leveraging Geometry and Shape Cues for Online Multi-Object Tracking**, Sharma et al., 2018, ICRA 2018, arXiv 1802.09298.
    - Code: JunaidCS032/MOTBeyondPixels (GPL-3.0).
    - Idea: pairwise costs from monocular 3D pose, shape and motion; association-agnostic.
    - Result: KITTI vehicles; numbers not extracted.
    - CPU: partly.
    - Apply (Low): GPL code.
    - [Source](https://arxiv.org/abs/1802.09298)
66. **WildLIFT: Lifting monocular drone video to 3D for species-agnostic wildlife monitoring**, Shukla et al., 2026, arXiv 2604.24718.
    - Code: none found.
    - Idea: 3D scene geometry from monocular drone video plus open-vocabulary segmentation gives oriented 3D boxes; inter-animal occlusion is quantified.
    - Result: 2,581 frames and over 6,700 3D detections; "high identity consistency"; numbers not extracted.
    - CPU: no.
    - Apply (Low).
    - [Source](https://arxiv.org/abs/2604.24718)
- Cross-references within this catalogue:
  - ByteTrackV2: velocities are "much easier" to predict in world coordinates (entry 13).
  - Expected-Pd filter: pedestrian model referenced to the ground plane (entry 38).
  - DynUAV: motion-only image-space trackers degrade most under ego-motion (entry 50).

### Inferences
- From a drone at about 18 m looking 45-75 m out, image-space overlap of people standing one behind another along the line of sight is common, while their ground positions differ by metres. The ISPRS result (ID switches halved or better) and the DynUAV ego-motion result both support a ground-plane state with metric gates. Telemetry gives the camera pose, so no image-based compensation is needed.
- The ISPRS IDF1 drop and the known range error of monocular back-projection from bottom edges (in the prior catalogue) argue for a hybrid:
  - **Ground plane:** gating, velocity and the re-entry memory;
  - **Image space:** ordering, occlusion and overlap reasoning (OA-SORT depth order, FC-Track IoA);
  - **Group level:** a shared group offset to absorb the common pose error (Question 5).
- This combination is an inference; no paper evaluates it.

### Gaps
- The "Stay Local or Go Global" numbers could not be read; this is the most relevant open item.
- No paper measured ground-plane against image-plane association specifically for oblique views at 45-75 m with 15-40 px people.
- Eye in the Sky, Memory Maps and PHALP identity numbers were not extracted.

## 5. Group-aware tracking: methods that model people walking together (group motion, social constraints) to keep identities apart

### Takeaway
Group-aware trackers fall into three families:
- joint individual-group state estimation that models splits and merges (Bazzani 2015, Graphical Social Topology 2017);
- grouping as a high-order association cue, solved with K-means plus Hungarian (Qin & Shelton 2016), or groups as the atomic tracked entities (Solera 2017);
- group-wise association under low frame-to-frame continuity using non-rigid within-group transforms (Yu et al. 2016).

The newest UAV example, SocialTrack (2025), uses a group motion compensation strategy: an unmatched member's position is predicted from matched neighbours with similar velocity. It reduces ID switches on UAVDT and on MOT17 val. All of these are cheap enough for a CPU at n ≤ 5, though few report modern benchmark numbers.

### Cited Findings
67. **SocialTrack: Multi-Object Tracking in Complex Urban Traffic Scenes Inspired by Social Behavior**, Tao et al., 2025, arXiv 2508.12777.
    - Code: none found.
    - Idea, Group Motion Compensation Strategy (GMCS): for each unmatched, low-quality track, matched neighbours are scored by S = 1 / (D_sim · V_sim), where D_sim is distance in object widths and V_sim = 2 − cos(velocity angle). Neighbours above a threshold each predict the lost track's position assuming the group's relative velocity is kept. The similarity-weighted mean updates the track.
    - Other parts: a velocity-adaptive cubature Kalman filter with decaying acceleration, and an 8-frame LSTM fallback when no neighbours exist.
    - Result: UAVDT MOTA 64.6 / IDF1 76.1 / 276 ID switches, against SFTrack 55.3 / 71.3 and ByteTrack 53 MOTA with 215 ID switches.
    - GMCS ablation: UAVDT IDF1 74.7→75.4 and ID switches 304→286. MOT17 val with BoT-SORT: IDF1 81.4→81.7 and ID switches 140→123; with ByteTrack: 79.7→80.2 and 160→156.
    - CPU: yes for GMCS (n ≤ 5 neighbours); the LSTM is optional.
    - Apply (High): when one member of a walking group is missed or hidden, move their predicted box with the group's common velocity rather than their own stale velocity. This keeps them near where they reappear and prevents a duplicate identity.
    - [Source](https://arxiv.org/abs/2508.12777)
68. **Joint Individual-Group Modeling for Tracking**, Bazzani et al., 2015, IEEE TPAMI 37(4):746-759, DOI 10.1109/TPAMI.2014.2353641.
    - Code: none found.
    - Idea: a decentralised particle filter over a joint individual-group state space. Group membership, initialisation, split and merge come either from classifiers trained on group-configuration statistics or from an online Dirichlet-process mixture.
    - Result: "convincing results on two recent challenging tracking benchmarks", with detections simulated from ground truth; numbers not extracted.
    - CPU: yes at n ≤ 5.
    - Apply (Medium): treat a bunch as a group entity with a member count. Let group split and merge events open and close identity-ambiguity episodes (Question 1).
    - [Source](https://doi.org/10.1109/tpami.2014.2353641)
69. **Social Grouping for Multi-Target Tracking and Head Pose Estimation in Video**, Qin et al., 2016, IEEE TPAMI 38(10):2082-2095, DOI 10.1109/TPAMI.2015.2505292.
    - Code: none found.
    - Idea: grouping is a latent variable solved jointly with tracking by alternating Hungarian association and K-means grouping. "In single-camera multi-target tracking, social grouping provides a natural high-order association cue".
    - Result: CAVIAR, 75 ground-truth tracks: recall 90.1% / precision 95.1% / 5 fragments / 6 ID switches, against a basic affinity model at 81.1% / 82.7% / 9 / 12 and MCMC at 84.5% / 90.7% / 6 / 8.
    - CPU: yes (Hungarian + K-means).
    - Apply (Medium-High): add a group-consistency term to the cost, so assignments that keep each person with their group are preferred. This is a small, well-tested addition.
    - [Source](https://rlair.cs.ucr.edu/papers/docs/socgroup.pdf)
70. **Groupwise Tracking of Crowded Similar-Appearance Targets from Low-Continuity Image Sequences**, Yu et al., 2016, CVPR 2016, DOI 10.1109/CVPR.2016.109.
    - Code: none found.
    - Idea: when targets look alike and frame-to-frame continuity is low (sparse sampling, camera motion, occlusion), associate group by group. Within-group association is a non-rigid 2D thin-plate transform, refined by group shrinking, growing and merging operations.
    - Result: evaluated on microscopy fibres and on two crowded-people videos with poor continuity; MOTA curves only, numbers not extracted.
    - CPU: yes.
    - Apply (Medium-High): matches the "similar thermal blobs, low frame rate, drone motion" regime. Fitting one smooth transform to the whole group, then matching members under it, is the non-rigid generalisation of the common-offset permutation search proposed in the prior catalogue.
    - [Source](https://openaccess.thecvf.com/content_cvpr_2016/papers/Yu_Groupwise_Tracking_of_CVPR_2016_paper.pdf)
71. **Tracking Social Groups Within and Across Cameras**, Solera et al., 2017, IEEE TCSVT 27(3):441-453, DOI 10.1109/TCSVT.2016.2607378.
    - Code: none found.
    - Idea: groups are the atomic entities in tracking-by-detection, linked by a structural-SVM similarity learned for groups. Introduces the DukeMTMC-Groups data and a group evaluation measure. A split creates a new group identity, and a re-merge restores it.
    - Result: +15% F1 over a non-learned clustering baseline.
    - CPU: yes.
    - Apply (Medium): for reporting, a "group of k" entity can be reported once with k boxes even when member identities inside it are unresolved.
    - [Source](https://users.cs.duke.edu/~tomasi/papers/ristani/ristaniTCAS16.pdf)
72. **A Graphical Social Topology Model for Multi-Object Tracking (GST)**, Gao et al., 2017, arXiv 1702.04040.
    - Code: none found.
    - Idea: a topology over objects and groups models group birth, death, merge and split. An occluded object is handled "as a whole" with its in-group members, using the group's state transition.
    - Result: the arXiv record carries the authors' note that "there is an input error in experiments, so we should change the results in all results tables". The numbers should not be used.
    - CPU: yes.
    - Apply (Medium): conceptually the same as GMCS for occluded members.
    - [Source](https://arxiv.org/abs/1702.04040)
73. **Tracking the Untrackable: Learning to Track Multiple Cues with Long-Term Dependencies**, Sadeghian et al., 2017, ICCV 2017, arXiv 1701.01909.
    - Code: none found.
    - Idea: an RNN structure reasons jointly over multiple cues over a temporal window to score associations. Which cues are used could not be verified from the extracted text.
    - Result: "outperforms previous works" on MOT; numbers not extracted.
    - CPU: small RNNs.
    - Apply (Low-Medium).
    - [Source](https://arxiv.org/abs/1701.01909)
74. **Tracking by Prediction: A Deep Generative Model for Multi-Person Localisation and Tracking**, Fernando et al., 2018, WACV 2018, arXiv 1803.03347.
    - Code: none found.
    - Idea: association is based on predicted trajectories from a pedestrian trajectory-prediction model that captures neighbourhood (social) context, plus a light sequential GAN for localisation under occlusion.
    - Result: "outstanding" on static- and moving-camera benchmarks; numbers not extracted.
    - CPU: unclear.
    - Apply (Low-Medium).
    - [Source](https://arxiv.org/abs/1803.03347)
75. **TransMOT: Spatial-Temporal Graph Transformer for Multiple Object Tracking**, Chu et al., 2023, WACV 2023, arXiv 2104.00194.
    - Code: none found.
    - Idea: tracked objects form sparse weighted spatial graphs; spatial and temporal graph transformers model interactions. A cascade handles low-score detections and long occlusions.
    - Result: MOT17 IDF1 75.1 / MOTA 76.7 / 2,346 ID switches.
    - CPU: no.
    - Apply (Low).
    - [Source](https://arxiv.org/abs/2104.00194)
76. **Samba: Synchronized Set-of-Sequences Modeling for Multiple Object Tracking (SambaMOTR)**, Segu et al., ICLR 2025, arXiv 2410.01806.
    - Code: https://github.com/mattiasegu/sambamotr (MIT).
    - Idea: linear-time state-space models for all tracklets, synchronised so that each tracklet's state is conditioned on the others. Aimed at "coordinated dance performances, team sports, or dynamic animal groups" with long occlusions. MaskObs handles uncertain observations.
    - Result: DanceTrack test HOTA 67.2 / AssA 57.5 / IDF1 70.5 without extra data, against MeMOTR 63.4 under the same detector setting. 16 FPS on an RTX 4090.
    - CPU: no.
    - Apply (Low): GPU-only, but confirms that conditioning each member's motion on the group's helps identity.
    - [Source](https://arxiv.org/abs/2410.01806)
77. **Learning Pedestrian Group Representations for Multi-modal Trajectory Prediction (GP-Graph)**, Bae et al., 2022, ECCV 2022, arXiv 2207.09953.
    - Code: https://github.com/inhwanbae/GPGraph (MIT).
    - Idea: group pooling and unpooling represent a group as one graph node, with group-level latent sampling for collective futures. This is a trajectory-prediction model, not a tracker.
    - Result: numbers not extracted.
    - CPU: small model.
    - Apply (Low-Medium): a group-level motion prior for predicting where a hidden member will reappear.
    - [Source](https://arxiv.org/abs/2207.09953)

### Inferences
- For 1-5 intruders who arrive together and then work at panel rows, the published group mechanisms fit into three cheap steps:
  1. **Detect group membership** online from distance and velocity similarity (the SocialTrack S score), or with K-means plus Hungarian (Qin & Shelton).
  2. **Carry missed or hidden members with the group's velocity** (GMCS, GST), and add a group-consistency term to the assignment cost.
  3. **Associate whole groups first.** Fit one common or smooth transform per group (Yu et al.'s thin-plate idea; the common-offset permutation search in the prior catalogue), then assign members within it.
- When members bunch so that within-group permutations are near-ties, carry the group as an entity with a count (Bazzani, Solera). Open an ARC-SORT-style deferred episode for the labels, and report people by count with boxes rather than holding everyone back.
- Social and group cues change when intruders stop walking and start working, standing apart as a lookout or crouching. The group term should then fade toward a static-position prior. No paper models this "work-phase" behaviour; this is an inference.

### Gaps
- No group-aware tracker was found evaluated on thermal or drone footage of people (SocialTrack is on UAVDT vehicles).
- Numbers for Bazzani, Yu et al., Tracking the Untrackable and Tracking by Prediction were not extracted.
- GST results are flagged as erroneous by its own authors.
- No paper evaluates group-aware tracking with a "count each person once" or "report once" objective.
