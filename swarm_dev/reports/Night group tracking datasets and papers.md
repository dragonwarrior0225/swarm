# Identity coin flips drive night patrol mistakes

The six topic notes catalogue 376 datasets and papers. None of them fixes the night patrol's main failure, because that failure is a decision made at coin-flip odds. The methods worth trying first are the ones that bring in new evidence or new constraints; re-scoring the evidence the agent already uses will not help. The project's replay of its own who-is-who rules on 880 fresh flights counts 62 mistakes on 700 theft nights. **Crews of 3-5 people are 13% of those nights but cause about two-thirds of the real-flight mistakes, and 42 of the 45 missed men had at least one fully clean frame and were stopped only by the identity decision.** Giving the tracker perfect frame-to-frame identities removes only 11 of the 62. Most of the rest is a long-gap question: is this figure, back in view after seconds or minutes, a man already reported? On those "held" candidates the best learned model is right only 32-48% of the time. The 376 entries cover about 360 distinct works. **No paper evaluates any of these methods on thermal drone video of small groups, and no public thermal, oblique, low-altitude drone dataset with person identities exists**, so the simulator's logs stay the identity training and test data. Three families fit 2 CPU cores, 50 MB and 100 ms and act on measured buckets:

- **A hijack guard for the frame-to-frame tracker:** deferred two-hypothesis episodes, occluded-by links and an overlap-dependent detection probability. Ceiling: 11 of 62.
- **Crew-level identity bookkeeping:** carries exclusion, negative evidence and merge/split head counts through gaps. Ceiling: about 22.
- **Flight behaviour:** keeps a crew in one view and spends a look on a reported man's predicted spot whenever a candidate is held. This is the only family that creates new evidence about which figure is which, and it can be tested only in flights.

Crowd-aware detection fixes, such as a per-peak person-count head, can reach at most about a dozen mistakes. Retuning thresholds and birth rules, and using height, gait or thermal brightness as identity cues, are already measured or argued to be dead ends.

## Crews cause two-thirds of mistakes, and identity stops 42 of 45 misses

Every catalogue item here is judged against the project's own measurements. These come from an offline replay of the agent's who-is-who rules on logged thermal detections of simulator flights (`flight_log_findings.md` in the notes folder).

**The fresh set.** It holds 880 flights of the v223 confirmation test: 700 nights with thieves, 180 empty nights and 1,058 men. The replay reproduces the real result in 873 of the 880 flights and counts **62 mistakes: 45 missed men and 17 false alarms**. That is about 33-35 mistakes per 2000 server seeds. The target of fewer than 20 per 2000 means no more than about 35 on this set, roughly 40% fewer.

**Where the mistakes fall.** They concentrate in exactly the situation the six topics address. **Crews of 3-5 people are 92 of 700 theft nights but make 38 of 58 real-flight mistakes.**

- **Missed men, by main blocker:** low detector score 17, track hijacked by an already-reported man 10, held back as "maybe an already reported man" 8, box too small 5, near the fence 3, re-linked to a reported man 2.
- **False alarms:** 12 repeats of a man already reported, 4 "no object" boxes (the right man in a badly fitted box, who is then never reported, so one bad box costs two mistakes) and 1 wrong class.

**Identity's real share.** The blocker labels understate it. **42 of the 45 missed men had at least one frame that passed every picture check** and were stopped only by the identity decision. The median is roughly 20-50 clean frames per missed man.

**How a hijack costs twice.**

1. A reported man's detection drops for one or two frames.
2. A new man stands beside him, and the reported man's track takes the new man's detection.
3. The new man is never reported, which is a miss.
4. The old man is found again on a fresh track and is often reported a second time, which is a repeat.

**Two replay bounds fix the most each family can be worth.**

- **Perfect frame-to-frame tracking:** feeding the tracker true identities lowers the fresh set from 62 to 51, and the older 882-flight development set from 80 to 71. **A perfect frame-to-frame tracker is therefore worth at most about 20 of 142 mistakes.** The rest is the long-gap question.
- **Perfect identity decision:** it would report almost every missed man, since only about 3 had no clean frame.

**The arithmetic.** Reaching about 35 on the fresh set needs roughly 27 fewer mistakes. Frame-to-frame tracking can supply at most 11. Detection fixes can supply at most about 12: the 4 badly fitted boxes (each also hides a man), the wrong-class report and the few men never seen cleanly. **Even with both bounded families at their ceilings, the total stops short of the target**, so part of the gain has to come from the long-gap decision. Each mistake on the fresh set is worth about 0.55 per 2000 seeds.

**The cheap ideas for the long-gap decision are already spent.**

| Idea tested on the logs | Result |
|---|---|
| Birth-versus-continuation joining, the standard MHT/PMBM logic (join a figure to a track only when bonus minus cost is positive) | 142 → 137 mistakes, within noise |
| Stricter joining for reported men's tracks | 142 → 172, because repeats grew |
| Stricter low-score report rule | −4 to +2, noise |
| Height as an identity cue | Crew members differ by a median 0.13 m, against a per-man spread (interquartile range of per-frame estimates) of 0.16 m: a weak tie-breaker |
| Gradient-boosted trees on 34 agent-state features, predicting "not yet reported" (trained on one set, tested on the other) | AUC 0.90 overall but **0.71 on held candidates, where confident picks are new men only 32-48% of the time**. That is a coin flip when a miss and a false alarm cost the same. On "mixed box" and "crowded" candidates it is 94-100% right above P = 0.5 |

**What the project's replay notes of 2026-12-07 add.**

- The v223 rules already solve each frame's assignment exactly, treat a figure seen beside a followed reported man as someone else, and hold back mixed boxes.
- A held figure really is a reported man in 96.6% of tracks (1,535 of 1,589).
- A rule that picked which figure of a group to report from head counts was right only half the time.

**Decision theory explains the plateau.**

- **The reporting rule.** When a missed target and a false target cost the same, the Bayes rule is to report a candidate if and only if its probability of being real and not yet reported is at least 0.5. The rule applies to each candidate on its own ([García-Fernández et al.](https://ar5iv.labs.arxiv.org/html/2110.11788)).
- **What a decision is worth.** The expected cost difference between reporting and not reporting is |2p − 1|. At p = 0.45 or 0.55 that is only 0.1 errors.
- **Waiting.** When waiting is possible but the chance to report may vanish, the Bayes-optimal threshold starts high and falls toward 0.5 as the deadline nears ([Frazier & Yu](https://proceedings.neurips.cc/paper/2007/hash/9c82c7143c102b71c593d98d96093fde-Abstract.html)).

**No threshold, calibration or deadline rule turns a 50:50 candidate into a gain; only evidence that moves p toward 0 or 1 can.** Each family below is judged by whether it supplies such evidence for a measured bucket. Table 0 maps the buckets to the families.

Table 0. Where the 62 fresh-set mistakes are, and which catalogue families can reach them.

| Bucket | Mistakes | Families that act on it | Ceiling from the replay |
|---|---|---|---|
| Missed: track hijacked by a reported man | 10, plus follow-on repeats | Frame-to-frame association (Table 1), merged-measurement models (Table 2) | Perfect frame-to-frame tracking: 62 → 51 |
| Missed: held back as "maybe reported" | 8 | Identity bookkeeping (Table 2), behaviour priors (Table 3), verification looks (Table 4) | Part of the long-gap remainder |
| Missed: re-linked to a reported man | 2 | As for held candidates | Part of the long-gap remainder |
| False alarm: repeat of a reported man | 12 | Hijack guard, identity bookkeeping, crew-hold views | Split between both bounds |
| Missed: low score 17, small box 5, fence 3 (main blocker) | 25 | Detection (Table 5), but these men also had clean frames | Only about 3 men lacked any clean frame |
| False alarm: badly fitted box | 4, each also a miss | Count head, crowd-aware assignment (Table 5) | About 8 |
| False alarm: wrong class | 1 | Dog class, late fusion (Table 5) | 1 (a false report can also hold back a crew) |

## Frame-to-frame association can win back at most 11 of 62

The hijack is a textbook ambiguous-assignment failure. The strongest CPU-feasible papers attack it by refusing to commit early rather than by matching harder.

- **MAATrack** marks track-detection pairs whose costs lie within a threshold of each other as ambiguous and keeps them out of the Hungarian step. It resolves them later with a 10-best hypothesis set, or by letting one detection update both tracks. With box overlap alone it reached MOT17 IDF1 75.9 ([Stadler et al.](https://openaccess.thecvf.com/content/WACV2022W/HADCV/papers/Stadler_Modelling_Ambiguous_Assignments_for_Multi-Person_Tracking_in_Crowds_WACVW_2022_paper.pdf)).
- **ARC-SORT** flags two accepted matches as "entangled" when swapping them would cost less than a 0.2 margin. It snapshots both tracks before the crossing, accumulates a likelihood ratio of "swapped" against "not swapped" for 30 frames, and allows at most one corrective swap. This adds **+1.0 HOTA on SportsMOT and DanceTrack at under 1 ms per frame** ([ARC-SORT](https://arxiv.org/abs/2610.22306)).
- **FC-Track** stops updating a track's identity cues while its box overlaps another track's box, and re-checks the pair once they separate. Against BoT-SORT it cut MOT17 identity switches from 1,212 to 837, and the share of long-term switches from 38.69% to 29.55% ([FC-Track](https://arxiv.org/abs/2603.12758)).
- **OA-SORT** orders boxes by their bottom edge, because in an oblique view the lower person is nearer and hides the other. It down-weights the evidence for the hidden person. As a box-only plug-in it adds **+2.08 HOTA and +3.05 IDF1 on average across four trackers** ([OA-SORT](https://arxiv.org/abs/2603.06034)).
- **TMOH** covers the moment a reported man's detection drops out. It keeps an "occluded-by" link and re-activates the hidden track only inside a radius that grows with speed × time hidden. This beat a re-identification network on IDF1 ([TMOH](https://openaccess.thecvf.com/content/CVPR2021/papers/Stadler_Improving_Multiple_Pedestrian_Tracking_by_Track_Management_and_Occlusion_Handling_CVPR_2021_paper.pdf)).
- **The labelled random-finite-set (RFS) tracker of Van Ma et al.** lowers each track's detection probability according to its overlap with other tracks. A hidden man then keeps his existence probability instead of handing his track to a neighbour. The filter runs at 54-108 frames per second on a CPU ([labelled-RFS tracker](https://arxiv.org/abs/2407.08872)).

These methods differ in one important way from the stricter joining that already failed on the logs (142 → 172). They never refuse a detection to a reported man's track. Either they keep both readings alive until evidence separates them, or they expect the reported man to be missed while a neighbour overlaps him. The v223 tracker already solves each frame's assignment exactly, so better optimisation is not what is missing. Three additions are:

- a two-hypothesis episode around every crossing;
- a detection probability that falls as boxes overlap;
- a ban on updating a reported man's velocity and size from a box that overlaps a crew mate, which is OccluTrack's abnormal-motion suppression ([OccluTrack](https://arxiv.org/abs/2309.10360)).

Group motion is a cheap second line of defence:

- SocialTrack moves a missed member with the velocity of matched neighbours. In ablation this cut UAVDT identity switches from 304 to 286 ([SocialTrack](https://arxiv.org/abs/2508.12777)).
- A group-consistency term halved CAVIAR identity switches, from 12 to 6 ([Qin & Shelton](https://rlair.cs.ucr.edu/papers/docs/socgroup.pdf)).
- At about 2 fps with tiny pedestrians, a neighbour graph plus motion added 13.8-18.8 MOTA over appearance alone ([AerialMPTNet](https://arxiv.org/abs/2006.15457)).

If the hand-written rules stall, learned association that uses only box coordinates is the CPU-feasible next step.

- **Coordinates-only learning.** TDLP reaches DanceTrack HOTA 67.8 from boxes alone, against 55.1 for OC-SORT in the same table ([TDLP](https://arxiv.org/abs/2512.22105)). C-TWiX scores pairs of tracklets with a transformer of dimension 32 ([C-TWiX](https://arxiv.org/abs/2403.08018)). Both could be trained on the simulator's true identities.
- **Ground-plane association.** It separates people who overlap along the line of sight. It halved MOT17 identity switches (933, against 1,647-2,065) but lowered IDF1 (42.7, against 58.8-63.4) ([Li et al.](https://isprs-annals.copernicus.org/articles/V-4-2022/137/2022/isprs-annals-V-4-2022-137-2022.pdf)).
- **Drone ego-motion.** On the DynUAV benchmark, motion-only trackers degrade most when the camera itself moves ([DynUAV](https://arxiv.org/abs/2603.05970)).
- **GPU trackers.** Transformer trackers sit 5-10 HOTA higher on DanceTrack (MOTRv2 73.4) but need a GPU ([MOTRv2](https://arxiv.org/abs/2211.09791)).

**Verdict: worth trying first because it is cheap and can be tested in replay, but capped at 11 of 62 on the fresh set and 9 of 80 on the development set.** Every number above comes from RGB pedestrian, dance or sports video; none was measured on thermal drone footage of small groups. Of the eight association papers rated High, only the labelled-RFS tracker is known to have released code (MIT). The thermal-drone wildlife study's code was not verified. The remaining six are logic-level methods that would have to be re-implemented, at microseconds per frame for five people.

### How to read Tables 1-6

The six tables list all 376 entries of the six topic notes in the notes' own order. Table 2 keeps the notes' numbers C1-C78 as R1-R78. Table 5 keeps C1-C72 as P1-P72; P59 is unused because the notes dropped that candidate.

**The "Licence; commercial" column.**

- **For a paper:** the licence of its released code, as read on 2026-12-07. MIT, Apache-2.0 and BSD allow commercial use. GPL and AGPL are copyleft. CC BY-NC forbids commercial use. "No licence file" leaves default copyright.
- **For a dataset:** its data licence.
- **"Paper only":** no code was found. The published method can be re-implemented; only one patent was spotted (Javed et al., M22).
- **"Not checked":** the notes did not verify a licence.

**Ratings** are the notes' judgement of fit for this patrol: High, Medium or Low, with intermediate grades kept. Entries that appear in more than one file are marked "also". The 16 such overlaps leave about 360 distinct works.

Table 1. Group association, occlusion, re-entry, aerial/thermal and ground-plane tracking (77 entries).

| # | Item | Licence; commercial | Rating | What it offers here |
|---|---|---|---|---|
| G1 | [MAATrack, ambiguous assignments (WACVW 2022)](https://openaccess.thecvf.com/content/WACV2022W/HADCV/papers/Stadler_Modelling_Ambiguous_Assignments_for_Multi-Person_Tracking_in_Crowds_WACVW_2022_paper.pdf) | Paper only | High | Mark near-tied cost blocks; defer identities |
| G2 | [ARC-SORT (2026)](https://arxiv.org/abs/2610.22306) | Code promised, not released | High | Entangled pairs, one deferred corrective swap |
| G3 | [FC-Track (2026)](https://arxiv.org/abs/2603.12758) | Paper only | High | Freeze identity cues while boxes overlap |
| G4 | [OA-SORT (CVPR 2026)](https://arxiv.org/abs/2603.06034) | Paper only | High | Box-only occlusion weighting, +2.08 HOTA |
| G5 | [SAC, switcher-aware classification (2019)](https://arxiv.org/abs/1901.06129) | Paper only | Medium | Nearest "switcher" must lose by a margin |
| G6 | [SAMOT (2020)](https://arxiv.org/abs/2009.10338) | Paper only | Medium | Joint conflict graph over group members |
| G7 | [ID-switch detection by unfalsified control (2023)](https://arxiv.org/abs/2307.14591) | Paper only | Medium | Detect a switch after overlap; roll back |
| G8 | [C-TWiX, coordinates-only association (2024)](https://arxiv.org/abs/2403.08018) | Code not found | Medium-High | Dim-32 transformer trainable on logs |
| G9 | [TDLP (2025)](https://arxiv.org/abs/2512.22105) | MIT; yes | Medium-High | Box-only link prediction, DanceTrack 67.8 |
| G10 | [PlugTrack (AAAI 2026)](https://arxiv.org/abs/2511.13105) | No licence file; unclear | Low-Medium | Kalman beats learned predictors often |
| G11 | [OccluTrack (T-ITS 2025)](https://arxiv.org/abs/2309.10360) | Paper only | Medium | No velocity update from part-hidden boxes |
| G12 | [TOPICTrack (TIP 2025)](https://arxiv.org/abs/2308.11157) | MIT; yes | Medium | Choose motion or appearance by speed |
| G13 | [ByteTrackV2 (2023)](https://arxiv.org/abs/2303.15334) | MIT; yes | Medium | Velocities easier in world coordinates |
| G14 | [LITE (ICONIP 2024)](https://arxiv.org/abs/2409.04187) | MIT; yes | Medium | Embeddings from detector features, no extra net |
| G15 | [MambaMOT (ICASSP 2025)](https://arxiv.org/abs/2403.10826) | Paper only | Low | About 1 HOTA over OC-SORT |
| G16 | [TrackSSM (2026)](https://arxiv.org/abs/2409.00487) | MIT; yes | Low | Gains only on erratic motion |
| G17 | [ETTrack (2024)](https://arxiv.org/abs/2405.15755) | Paper only | Low | Learned motion predictor |
| G18 | [DiffusionTrack (AAAI 2024)](https://arxiv.org/abs/2308.09905) | CC BY-NC 4.0; no | Low | GPU diffusion tracker |
| G19 | [GeneralTrack (CVPR 2024)](https://arxiv.org/abs/2406.00429) | No licence file; unclear | Low | GPU |
| G20 | [SportsMOT / MixSort (ICCV 2023)](https://arxiv.org/abs/2304.05170) | MIT; yes (data in D22) | Low | Look-alike crossing benchmark |
| G21 | [SAMOFT (2026)](https://arxiv.org/abs/2605.09417) | Paper only | Low-Medium | Warm-blob centroid idea; SAM too heavy |
| G22 | [McByte (2025)](https://arxiv.org/abs/2506.01373) | MIT; yes | Low | Mask cue at 3-5 FPS |
| G23 | [MOTRv2 (CVPR 2023)](https://arxiv.org/abs/2211.09791) | MIT (GitHub: NOASSERTION) | Low | GPU upper bound, DanceTrack 73.4 |
| G24 | [CO-MOT (ICLR 2025)](https://arxiv.org/abs/2305.12724) | MIT; yes | Low | GPU |
| G25 | [MOTRv3 (2023)](https://arxiv.org/abs/2305.14298) | Paper only | Low | GPU |
| G26 | [MATR (2025)](https://arxiv.org/abs/2509.21715) | Paper only | Low | GPU, DanceTrack 71.3 |
| G27 | [Gated temporal fusion transformers (WACV 2026)](https://doi.org/10.1109/wacv61042.2026.00440) | Paper only | Low | GPU |
| G28 | [TGFormer (AAAI 2025)](https://doi.org/10.1609/aaai.v39i9.33065) | Paper only | Low-Medium | Several templates per person (standing, crouched) |
| G29 | [QDTrack (CVPR 2021)](https://arxiv.org/abs/2006.06664) | Apache-2.0; yes | Low | GPU |
| G30 | [GTR (CVPR 2022)](https://arxiv.org/abs/2203.13250) | Apache-2.0; yes | Low | Decide over a window, not per frame |
| G31 | [DAN (TPAMI 2019)](https://arxiv.org/abs/1810.11780) | No licence file; unclear | Low | Explicit enter/leave handling |
| G32 | [MHT with bilinear LSTM (ECCV 2018)](https://openaccess.thecvf.com/content_ECCV_2018/papers/Chanho_Kim_Multi-object_Tracking_with_ECCV_2018_paper.pdf) | Paper only | Medium | MHT over a group is tractable at 5 |
| G33 | [JDE (ECCV 2020)](https://arxiv.org/abs/1909.12605) | MIT; yes | Medium | Embedding head on the detector |
| G34 | [CroHD / HeadHunter (CVPR 2021)](https://arxiv.org/abs/2103.13516) | HeadHunter code MIT (P31) | Low-Medium | Track warm head points (also P31, D14) |
| G35 | [TMOH (CVPR 2021)](https://openaccess.thecvf.com/content/CVPR2021/papers/Stadler_Improving_Multiple_Pedestrian_Tracking_by_Track_Management_and_Occlusion_Handling_CVPR_2021_paper.pdf) | Paper only | High | Occluded-by links, speed × time radius |
| G36 | [Labelled-RFS MOT with re-ID and occlusion (PR 2024)](https://arxiv.org/abs/2407.08872) | MIT; yes | High | Overlap-dependent detection probability, recall store (also R56) |
| G37 | [MOMOT, δ-GLMB occlusion handling (2020)](https://arxiv.org/abs/2011.10111) | Paper only | Medium | Try reappearance before birth |
| G38 | [Expected probability of detection (TAES 2026)](https://arxiv.org/abs/2511.20239) | Paper only | Medium-High | Man behind a crew mate expected missed |
| G39 | [PermaTrack (ICCV 2021)](https://arxiv.org/abs/2103.14258) | MIT; yes | Low-Medium | Train with labels for hidden people |
| G40 | [ArTIST (CVPR 2021)](https://arxiv.org/abs/2012.02337) | Code not found | Medium | Score a gap by its in-filled path (also M13) |
| G41 | [MeMOT (CVPR 2022)](https://arxiv.org/abs/2203.16761) | Paper only | Low | GPU memory |
| G42 | [MeMOTR (ICCV 2023)](https://arxiv.org/abs/2307.15700) | MIT; yes | Low | GPU |
| G43 | [MAT, motion-aware tracking (2022)](https://arxiv.org/abs/2009.04794) | Paper only | Medium | Pseudo-observations in short hides |
| G44 | [MDP tracker (ICCV 2015)](https://openaccess.thecvf.com/content_iccv_2015/papers/Xiang_Learning_to_Track_ICCV_2015_paper.pdf) | Not verified | Medium | Explicit Lost state with its own policy |
| G45 | [Confidence-based association (TPAMI 2018)](https://doi.org/10.1109/tpami.2017.2691769) | Paper only | Medium | Tracklet confidence gates report eligibility |
| G46 | [MOTDT (ICME 2018)](https://arxiv.org/abs/1809.04427) | Paper only | Medium | Predicted box as candidate detection |
| G47 | [Occlusion-aware embedding consistency (ICASSP 2024)](https://arxiv.org/abs/2311.02572) | Paper only | Low-Medium | Same principle as FC-Track |
| G48 | [ORCTrack (2023)](https://arxiv.org/abs/2308.15795) | Paper only | Low | GPU, VisDrone |
| G49 | [FastTracker (2025)](https://arxiv.org/abs/2508.14370) | MIT; yes | Medium | Scene priors constrain re-links |
| G50 | [DynUAV benchmark (2026)](https://arxiv.org/abs/2603.05970) | Not released | Medium | Motion-only trackers worst under ego-motion (also D20) |
| G51 | [Detector-integrated multi-cue UAV MOT (2026)](https://arxiv.org/abs/2611.00105) | Paper only | Medium-High | Detector-neck embeddings, −58.7% ID switches vs DeepSORT |
| G52 | [AerialMPTNet (ICPR 2020)](https://arxiv.org/abs/2006.15457) | Paper only | Medium | At 2 fps, neighbours + motion beat appearance (also D19) |
| G53 | [GLOA (JSTARS 2023)](https://doi.org/10.1109/jstars.2023.3308042) | Paper only | Low | GPU |
| G54 | [WildLive (2025)](https://arxiv.org/abs/2504.10165) | Not verified | Medium | Sparse optical flow bridges dropouts |
| G55 | [LMOT / LTrack (CVPR 2024)](https://arxiv.org/abs/2405.06600) | No licence file (code); data CC BY-NC | Low | Image enhancement adds little (also D12) |
| G56 | [CRTrack (2025)](https://arxiv.org/abs/2502.16809) | No licence file; unclear | Low | Pseudo-labels on unlabelled night video (also D13) |
| G57 | [Feral horses with oriented boxes (2026)](https://arxiv.org/abs/2603.03604) | Paper only | Low | Oriented boxes for lying people |
| G58 | [Tracking in a transform space (ISPRS 2022)](https://isprs-annals.copernicus.org/articles/V-4-2022/137/2022/isprs-annals-V-4-2022-137-2022.pdf) | Paper CC BY 4.0; no code | Medium-High | Ground ellipse IoU, ID switches 933 vs 1,647+ |
| G59 | [Stay Local or Go Global, thermal drone wildlife (IET CV 2026)](https://doi.org/10.1049/cvi2.70077) | Not verified | High | Closest setting; numbers unread |
| G60 | [Eye in the Sky (MM 2019)](https://arxiv.org/abs/1910.08259) | Paper only | Medium | Track in image, store in metres |
| G61 | [Memory Maps (2023)](https://arxiv.org/abs/2303.03508) | Paper only | Medium-High | World map of last-seen positions |
| G62 | [PHALP (CVPR 2022)](https://arxiv.org/abs/2112.04477) | MIT (SMPL separate); yes | Low | GPU 3D tracking |
| G63 | [4DHumans (ICCV 2023)](https://arxiv.org/abs/2305.20091) | MIT; yes | Low | GPU |
| G64 | [CoMotion (ICLR 2025)](https://arxiv.org/abs/2504.12186) | Apple custom licence; restrictive | Low | GPU |
| G65 | [Beyond Pixels (ICRA 2018)](https://arxiv.org/abs/1802.09298) | GPL-3.0; copyleft | Low | Vehicle 3D cues |
| G66 | [WildLIFT (2026)](https://arxiv.org/abs/2604.24718) | Paper only | Low | GPU 3D lifting |
| G67 | [SocialTrack (2025)](https://arxiv.org/abs/2508.12777) | Paper only | High | Hidden member moves with group velocity (also M10) |
| G68 | [Joint individual-group modelling (TPAMI 2015)](https://doi.org/10.1109/tpami.2014.2353641) | Paper only | Medium | Group entity with split and merge |
| G69 | [Social grouping for tracking (TPAMI 2016)](https://rlair.cs.ucr.edu/papers/docs/socgroup.pdf) | Paper only | Medium-High | Group term, CAVIAR switches 12 → 6 (also M2) |
| G70 | [Groupwise tracking at low continuity (CVPR 2016)](https://openaccess.thecvf.com/content_cvpr_2016/papers/Yu_Groupwise_Tracking_of_CVPR_2016_paper.pdf) | Paper only | Medium-High | One smooth transform per group |
| G71 | [Tracking social groups (TCSVT 2017)](https://users.cs.duke.edu/~tomasi/papers/ristani/ristaniTCAS16.pdf) | Paper only | Medium | Report "group of k" if unresolved (also M9) |
| G72 | [Graphical social topology (2017)](https://arxiv.org/abs/1702.04040) | Paper only; authors flag results as wrong | Medium | Occluded member moves with group |
| G73 | [Tracking the Untrackable (ICCV 2017)](https://arxiv.org/abs/1701.01909) | Paper only | Low-Medium | RNN multi-cue scoring |
| G74 | [Tracking by Prediction (WACV 2018)](https://arxiv.org/abs/1803.03347) | Paper only | Low-Medium | Social trajectory prediction |
| G75 | [TransMOT (WACV 2023)](https://arxiv.org/abs/2104.00194) | Paper only | Low | GPU graph transformer |
| G76 | [SambaMOTR (ICLR 2025)](https://arxiv.org/abs/2410.01806) | MIT; yes | Low | GPU; group-conditioned motion helps |
| G77 | [GP-Graph (ECCV 2022)](https://arxiv.org/abs/2207.09953) | MIT; yes | Low-Medium | Group prior for a hidden member |

## Coin-flip candidates need new constraints, not better thresholds

The set-based tracking literature supplies the right probability. PMBM (Poisson multi-Bernoulli mixture) filters give each new detection a probability of being a person never seen before, worked out by Bayes' rule as r(z) = e(z) / (e(z) + c(z)) ([PMBM](https://ar5iv.labs.arxiv.org/html/1703.04264)). The logs say this probability is not the bottleneck: the birth-versus-continuation test that already failed uses exactly this logic, and it moved the count only within noise.

What this literature adds, and the logs have not tested, is how trackers behave around people who are close together or merged into one blob.

- **Two people who start close.** In a study of 1,000 runs where two targets begin close together and then separate, filters of the JPDA type (joint probabilistic data association) "initially produce only one track". MHT and belief propagation start both ([Kropfreiter et al.](https://arxiv.org/html/2308.06326v2)).
- **Several people born in one place.** "Adaptive birth" in labelled random-finite-set filters under-counts when several objects appear in the same area, as a crew does at one fence gap ([García-Fernández et al.](https://arxiv.org/abs/2207.06156)).
- **Merged blobs.** Trackers that assume one measurement per person suffer "premature track termination when merging occurs" ([Beard et al.](https://espace.curtin.edu.au/handle/20.500.11937/28547)). The fix is a merged-measurement hypothesis whose probability grows as two predicted people approach ([Koch & van Keuk](https://scilit.com/publications/151340ef3f47899afea622e3f2c8cd32); [Svensson et al.](https://research.chalmers.se/en/publication/165768)). That failure is the hijack-then-repeat sequence seen in the logs, so a merged hypothesis belongs in the hijack guard of Table 1.

Two prototyping tools help:

- **Belief propagation** gives soft association probabilities for a group of five; the notes estimate it at microseconds per update ([Williams & Lau](https://arxiv.org/abs/1209.6299)).
- **Stone Soup** (MIT licence) has belief-propagation, MHT, JPDA and GM-PHD components for trying these ideas against the logs ([Stone Soup](https://github.com/dstl/Stone-Soup)).

Identity management is the part of this literature aimed squarely at the long gap:

- **Shin, Guibas and Zhao** keep a doubly stochastic matrix of tracks against identities. It is mixed when tracks come close and re-sharpened by any identity evidence ([Shin et al.](https://geometry.stanford.edu/lgl_2024/papers/sgz-ipsn-03/sgz-ipsn-03.pdf)).
- **Hwang et al.** combine JPDA tracking with such a belief matrix. This is the closest end-to-end recipe ([MTIM](https://www.mit.edu/~hamsa/pubs/HwangBalakrishnanRoyTomlinJGCD2007.pdf)).
- **Huang et al.** show the belief splits into independent blocks for groups that actually interacted. Each block stays at most 5 × 5, so an exact belief over all 120 assignments is affordable ([Huang et al.](https://geometry.stanford.edu/lgl_2024/papers/hgjg-epip-09/hgjg-epip-09.pdf)).

The notes adapt this by adding "unreported" columns to the matrix. The probability that a track is a man not yet reported is then the mass in those columns. Four update rules apply:

1. Mix the rows of two tracks when they merge or cross.
2. Forbid two tracks seen at the same time from sharing an identity.
3. Move mass away from a reported man whose predicted spot was in view and empty.
4. Re-sharpen the rows on any cue that tells people apart.

Head-count conservation supplies hard bounds:

- **Conservation through merges and splits.** Tracking blobs through merges and splits keeps a merged blob's head count equal to the sum of its parts ([Ryan et al.](https://dblp.uni-trier.de/rec/conf/avss/RyanDFS10.html); [Bose et al.](https://mlanthology.org/cvpr/2007/bose2007cvpr-multi)).
- **The bound it gives.** If a bunch holds n people and k reported men went into it, at most n − k unreported men can come out.
- **Carrying identities through.** Bayesian-network inference can carry identities through such a graph of merges and splits ([Nillius et al.](https://mlanthology.org/cvpr/2006/nillius2006cvpr-multi)).
- **The same check from fruit counting.** Each counted object is placed on the ground using the camera pose and reprojected into every new frame. A new track on a counted object's spot is then a re-observation, not a new object ([Liu et al.](https://www.arxiv.org/abs/1811.01417)).

**No identity-management paper has an "unreported" column or a report-once cost, and none was evaluated on thermal or drone video**; the adaptation is the notes' own inference. Two limits apply:

- **Exclusion is partly in place.** The v223 rules already use simultaneous sightings beside followed reported men. The untested additions are exclusion carried through gaps and the "seen and empty" evidence.
- **Head counts help only when they are decisive.** A constraint saying "one of these two figures is new" leaves the question of which one at 50:50. Reporting either figure then costs the same expected error as reporting neither. This matches the head-count rule that picked the right figure only half the time.

Motion and behaviour cues are the other way to move p, and the catalogue is candid that they are weak at this scale.

- **Body height:** it identified one person among 45 only 49% of the time, even at higher resolution (21% from stride alone) ([BenAbdelkader et al.](https://www.microsoft.com/en-us/research/?p=812581)). This fits the logs' 0.13 m spread between crew members against 0.16 m of per-man noise.
- **Gait:** accuracy falls to 34.3-36.7% when the viewing angle moves from low to high ([CVVNet](https://arxiv.org/abs/2505.01837)).
- **Thermal brightness:** no paper measures how well it separates members of a group.
- **Group and social terms:** they cut identity switches by 25-70% in older trackers at low frame rates. On Town Centre at 2.5 fps, switches fell from 114 to 86 ([Leal-Taixé et al.](https://virtualhumans.mpi-inf.mpg.de/papers/lealPonsmollDagstuhl2011/lealPonsmollDagstuhl2011.pdf)), and from 60 to 39 with social grouping ([Qin & Shelton](https://rlair.cs.ucr.edu/papers/docs/grouptracking.pdf)). But those gaps last seconds.
- **Learned motion predictors:** a plain constant-velocity model beats learned social predictors (ADE 0.39 m against 0.44-0.54 m), and neighbours' histories do not help ([Schöller et al.](https://arxiv.org/abs/1903.07933)).

**No paper reports linking accuracy for gaps of 5-60 s.** One ablation points the right way for long gaps. Raising the lost-track limit from 30 to 120 frames helped motion-based re-finding (+0.7 IDF1) and hurt appearance-based re-finding (−6.8) ([MotionTrack](https://arxiv.org/pdf/2303.10404)).

The untested candidates are behavioural states that the 34-feature model does not hold explicitly:

- **Stop-or-work mode:** a mode with sojourn times taken from the logs ([Schneider & Gavrila](https://pure.uva.nl/ws/files/29423833/157078_gcpr13.pdf); [Kooij et al.](https://jkooij.github.io/publications/2014_pathprediction); [Madrigal & Hayet](https://unpaywall.org/10.1007%2Fs00138-017-0832-8)).
- **Place-dependent rates:** how often people vanish and re-appear at each place ([Luber et al.](https://unpaywall.org/10.1007%2F978-3-642-19457-3_33)).
- **Re-entry density:** a learned density of where and when someone who left the view comes back. This method is patented ([Javed et al.](https://patents.google.com/patent/US7450735)).
- **The site's recurring paths** ([Maksai et al.](https://arxiv.org/abs/1612.00604)).

All four derive from the same trajectories whose distances and times the model already uses, so a large gain is unlikely. Each is still one more feature to test in replay within minutes.

Table 2. Set-based filters, track confirmation, merged measurements, counting and identity management (78 entries; the notes' C1-C78).

| # | Item | Licence; commercial | Rating | What it offers here |
|---|---|---|---|---|
| R1 | [PHD filter (Mahler 2003)](https://ar5iv.labs.arxiv.org/html/1703.04264) | Paper only (GM-PHD in Stone Soup) | Low (Medium as head-count map) | Worst when people bunch: OSPA 7.05 vs PMBM 2.23 |
| R2 | [GM-PHD filter (Vo & Ma 2006)](https://ar5iv.labs.arxiv.org/html/1703.04264) | Stone Soup MIT; yes | Low | No identities, noisy head count |
| R3 | [CPHD filter (Mahler 2007)](https://ar5iv.labs.arxiv.org/html/1703.04264) | Paper only | Medium | Explicit P(N = n) on site |
| R4 | [Mahler's books (2007, 2014)](https://ar5iv.labs.arxiv.org/html/1703.04264) | Books | Low | Theory reference |
| R5 | [Labelled random finite sets (Vo & Vo 2013)](https://ar5iv.labs.arxiv.org/html/1703.04264) | Paper only | Medium | Label and existence per track |
| R6 | [δ-GLMB filter (2014)](https://arxiv.org/pdf/1312.2372) | Paper only | Medium | Labelled tracker with a hypothesis cap |
| R7 | [LMB filter (Reuter et al. 2014)](https://espace.curtin.edu.au/handle/20.500.11937/4136) | Paper only | Medium | Existence per track; collapses ambiguity |
| R8 | [Efficient GLMB by Gibbs sampling (2017)](https://arxiv.org/pdf/1606.08350) | Paper only (code in R57) | Medium | Linear in measurements |
| R9 | [PMBM filter (2018)](https://ar5iv.labs.arxiv.org/html/1703.04264) | MATLAB reference, licence not checked | High | r(z): Bayes "never seen" probability |
| R10 | [PMBM initiation vs adaptive birth (FUSION 2022)](https://arxiv.org/abs/2207.06156) | Paper only | High | Adaptive birth under-counts close births |
| R11 | [Adaptive birth for PHD/CPHD (2012)](https://espace.curtin.edu.au/handle/20.500.11937/2650) | Paper only | Medium | Persistent vs newborn split |
| R12 | [Marginal multi-Bernoulli filters (Williams 2015)](https://arxiv.org/html/2308.06326v2) | Paper only | Medium | MHT, JIPDA, PMBM as one family |
| R13 | [Sets of trajectories; trajectory PMB (2020)](https://arxiv.org/pdf/2003.12767) | Paper only | Medium-High | Fewest switches near close passes |
| R14 | [FISST and MHT (Brekke & Chitre 2018)](https://ntnuopen.ntnu.no/ntnu-xmlui/handle/11250/2592957) | Paper only | Low-Medium | MHT weights are calibrated |
| R15 | [Reid's MHT (1979)](https://arxiv.org/html/2308.06326v2) | Paper only | High | P(new) = sum over hypotheses |
| R16 | [Blackman MHT tutorial (2004)](https://www.bohrium.com/paper-details/multiple-hypothesis-tracking-for-multiple-target-tracking/812365867395317762-4442) | Paper only | High | Track scores, N-scan pruning |
| R17 | [Forty years of MHT (2018/2019)](https://isif.org/media/109) | Review | Medium | Map of MHT options |
| R18 | [MHT with undetected births (2014)](https://researchr.org/publication/CoraluppiC14) | Paper only | High | Men who entered unseen |
| R19 | [Tracking without a priori identification (1986)](https://scilit.com/publications/e2e02485eb80e15196e2b6f5085d0465) | Paper only | Medium | Correct new-target likelihood |
| R20 | [Track repulsion; MHT track management (2009, 2018)](https://arxiv.org/html/2308.06326v2) | Paper only | Low-Medium | Hard MHT pushes close tracks apart |
| R21 | [JPDA (1983)](https://arxiv.org/html/2308.06326v2) | Paper only | Low | Coalesces close tracks |
| R22 | [IPDA (1994)](https://scilit.com/publications/d0e866a12762ebaba8e6d1aa690ad1b2) | Paper only | High | Probability that a track exists |
| R23 | [JIPDA (2004); JIPDA* (2015)](https://arxiv.org/html/2308.06326v2) | Paper only | Medium-High | Multi-target existence without coalescence |
| R24 | [JPDA*, Fitzgerald bias, Set JPDA](https://arxiv.org/html/2308.06326v2) | Paper only | Medium | Coalescence fixes |
| R25 | [Coalescence and repulsion: MHT, JPDA, BP (2024)](https://arxiv.org/html/2308.06326v2) | Paper only | High | JPDA starts one track for two close entrants |
| R26 | [Belief propagation for association (2014)](https://arxiv.org/abs/1209.6299) | Paper only | High | Soft marginals for a group of five |
| R27 | [Message passing for scalable tracking (2018)](https://arxiv.org/html/2308.06326v2) | Paper only | High | BP tracker with existence variables |
| R28 | [MathWorks "Introduction to track logic"](https://www.mathworks.com/help/fusion/ug/introduction-to-track-logic.html) | Vendor documentation | Medium | M-of-N vs score logic baseline |
| R29 | [Sequential track extraction (van Keuk 1998)](https://manuscript.isc.ac/Inventory/49/1437491.htm) | Paper only | Medium-High | SPRT for "new person" evidence |
| R30 | [Tracking and data fusion handbook (2011)](https://arxiv.org/html/2308.06326v2) | Book | Low | Reference |
| R31 | [Unresolved measurements in MHT (1997)](https://scilit.com/publications/151340ef3f47899afea622e3f2c8cd32) | Paper only | High | "Merged" hypothesis by separation |
| R32 | [Sensor resolution model with JPDA (2012)](https://research.chalmers.se/en/publication/165768) | Paper only | High | k people in one blob |
| R33 | [Merged measurements in GLMB (2015)](https://espace.curtin.edu.au/handle/20.500.11937/28547) | Paper only | High | Names premature termination on merging |
| R34 | [MCMC tracking with merged and split measurements (2006)](https://dellaert.github.io/files/Khan06pami.pdf) | Paper only | Medium-High | Merged video blobs, real time in 2006 |
| R35 | [GOSPA vs OSPA sensor management (2021)](https://ar5iv.labs.arxiv.org/html/2110.11788) | Paper only | High | Equal costs: report iff r ≥ 0.5 |
| R36 | [Spooky effect and GOSPA (2019)](https://livrepository.liverpool.ac.uk/3045514/1/Spooky_effect_OSPA_final.pdf) | Paper only | Medium | Proof source for the 0.5 rule |
| R37 | [GOSPA metric (2017)](https://arxiv.org/html/2308.06326v2) | Paper only | Medium | Offline metric shaped like the score |
| R38 | [Minimum-MOSPA track displays (2011)](https://arxiv.org/html/2308.06326v2) | Paper only | Low-Medium | Alternative report criterion |
| R39 | [Optimality of the SPRT (1948)](https://www.projecteuclid.org/euclid.aoms/1177730197) | Paper only | Medium-High | Two-threshold likelihood test |
| R40 | [Sequential testing under stochastic deadlines (2007)](https://proceedings.neurips.cc/paper/2007/hash/9c82c7143c102b71c593d98d96093fde-Abstract.html) | Paper only | High | Threshold falls toward 0.5 near the deadline |
| R41 | [Sequential identification under a deadline (2013)](https://core.ac.uk/download/52923777.pdf) | Paper only | Medium | Multi-hypothesis version |
| R42 | [Random-matrix group tracking (Koch 2008)](https://search.isc.ac/inventory/49/3559019.htm) | Paper only | Medium-High | Group extent as head-count evidence |
| R43 | [Random-matrix performance and advances (Feldmann & Fränken)](https://dblp.uni-trier.de/rec/conf/fusion/FeldmannF09.html) | Paper only | Medium | Better spread model |
| R44 | [Poisson models for group tracking (2005)](https://typeset.io/papers/poisson-models-for-extended-target-and-group-tracking-464nu9wdkn) | Paper only | Medium | Detection rate proportional to members |
| R45 | [Extended object tracking overview (2017)](https://arxiv.org/abs/1604.00970v2) | Review | Medium | Choosing an extended-object model |
| R46 | [PMBM for extended targets (2016)](https://arxiv.org/pdf/1605.06311) | Paper only | Medium | Bunches as extended objects |
| R47 | [Detection and tracking of coordinated groups (2011)](https://search.isc.ac/inventory/49/1440646.htm) | Paper only | Medium | Repulsion keeps unresolved members apart |
| R48 | [Tracking with fragmentation and grouping (CVPR 2007)](https://mlanthology.org/cvpr/2007/bose2007cvpr-multi) | Paper only | High | Merge/split inference graph |
| R49 | [Counting without people models (CVPR 2008)](https://mlanthology.org/cvpr/2008/chan2008cvpr-privacy) | Paper only | Medium | Head count per blob from features |
| R50 | [Crowd counting with group tracking (AVSS 2010)](https://dblp.uni-trier.de/rec/conf/avss/RyanDFS10.html) | Paper only | High (rule) | Head-count conservation through merge/split |
| R51 | [Stereo thermal pedestrian counting (2016)](https://pmc.ncbi.nlm.nih.gov/articles/PMC4732095) | Open-access paper; no code | Medium-High | Thermal cluster head count from 30-40 frames |
| R52 | [Linking identities by Bayesian networks (CVPR 2006)](https://mlanthology.org/cvpr/2006/nillius2006cvpr-multi) | Paper only | High | Identities through merges and splits |
| R53 | [Stone Soup](https://github.com/dstl/Stone-Soup) | MIT; yes | High | Python BP, MHT, JPDA, GM-PHD |
| R54 | [pyMHT](https://www.github.com/erikliland/pyMHT) | BSD-3 per metadata, not checked | Medium | Track-oriented MHT with M-of-N |
| R55 | [pytcl MHT; fastmurty](https://pytcl.readthedocs.io/en/latest/_modules/pytcl/trackers/mht.html) | Not checked | Medium | Murty k-best solver |
| R56 | [visualrfs](https://github.com/linh-gist/visualrfs) | MIT; yes | Medium | Labelled-RFS video code (also G36) |
| R57 | [labeledRFS](https://github.com/linh-gist/labeledRFS) | Not checked | Medium | Gibbs GLMB and LMB |
| R58 | [Adaptive-GLMB](https://github.com/TranThienDat-Nguyen/Adaptive-GLMB) | Not checked | Low-Medium | Adaptive GLMB code |
| R59 | [PMBM code: MTT (MATLAB) and Python ports](https://www.github.com/Agarciafernandez/MTT) | Not checked | High (MTT), Medium (ports) | Reference to port |
| R60 | [GM-PHD with occlusion group management (2019)](https://arxiv.org/pdf/1907.13347) | Not checked | Medium | CPU tracker managing occlusion groups |
| R61 | [GM-PHD with CNN re-ID (2019)](https://arxiv.org/pdf/1912.05949) | Not checked | Low | Relies on appearance |
| R62 | [GPU-GLMB (2025)](https://arxiv.org/pdf/2512.06230) | Not checked | Low | Shows GLMB vectorises |
| R63 | [Labelling uncertainty (TAES 2016)](https://research.chalmers.se/en/publication/240818) | Paper only | High | Separate "where" from "who" |
| R64 | [Identity-mass flow (IPSN 2003)](https://geometry.stanford.edu/lgl_2024/papers/sgz-ipsn-03/sgz-ipsn-03.pdf) | Paper only | High | Doubly stochastic identity matrix |
| R65 | [Lazy inference on object identities (2005)](https://geometry.stanford.edu/lgl_2024/papers/sltg-lioiwsn-05/sltg-lioiwsn-05.pdf) | Paper only | Medium | Optimal identity inference |
| R66 | [Information-form data association filter (NIPS 2005)](https://papers.neurips.cc/paper_files/paper/2005/file/98d8a23fd60826a2a474c5b4f5811707-Paper.pdf) | Paper only | Medium-High | Additive log-odds identity evidence |
| R67 | [Identity management Kalman filter (RSS 2006)](https://roboticsproceedings.org/rss02/p29.html) | Paper only | Medium | Kalman plus identity matrix |
| R68 | [Multiple-target tracking and identity management (2004/2007)](https://www.mit.edu/~hamsa/pubs/HwangBalakrishnanRoyTomlinJGCD2007.pdf) | Paper only | High | JPDA plus identity belief matrix |
| R69 | [Tracking with symmetric-group representations (2007)](https://proceedings.mlr.press/v2/kondor07a.html) | Paper only | Low-Medium | Fourier storage of permutations |
| R70 | [Fourier inference over permutations (JMLR 2009)](https://jmlr.org/papers/v10/huang09a.html) | Paper only | Medium | "These two are together" marginals |
| R71 | [Probabilistic independence for permutations (2009)](https://geometry.stanford.edu/lgl_2024/papers/hgjg-epip-09/hgjg-epip-09.pdf) | Paper only | High | Belief splits by interacting group |
| R72 | [Fourier-information duality (2011)](https://link.springer.com/chapter/10.1007/978-3-642-23783-6_7) | Paper only | Medium | Mixing form vs evidence form |
| R73 | [Identity management survey (2008)](https://geometry.stanford.edu/lgl_2024/papers/g-impss-08/g-impss-08.pdf) | Survey | Medium | Entry point |
| R74 | [GM-PHD search and tracking, limited view (2022)](https://arxiv.org/pdf/1812.09636) | Paper only | Medium-High | Mass of people not in view (also V23) |
| R75 | [PHD localisation with mobile sensors (2015, 2017)](https://arxiv.org/pdf/1302.3857) | Paper only | Medium | Head count without association (also V28) |
| R76 | [Fruit counting with semantic data association (RA-L 2019)](https://www.arxiv.org/abs/1811.01417) | Paper only | High | Reproject counted objects to catch re-observations |
| R77 | [Target enumeration by Euler integrals (2009)](https://arxiv.org/pdf/1202.2934) | Paper only | Low | Head count without identities |
| R78 | [LAVAPilot; UAV planning for radio tags (2018-2020)](https://arxiv.org/abs/2007.15860) | Paper only | Medium | Onboard RFS filter and planning (also V29) |

Table 3. Motion, behaviour, soft-biometric and group-layout cues (47 entries).

| # | Item | Licence; commercial | Rating | What it offers here |
|---|---|---|---|---|
| M1 | [Social and grouping terms in an LP tracker (2011)](https://virtualhumans.mpi-inf.mpg.de/papers/lealPonsmollDagstuhl2011/lealPonsmollDagstuhl2011.pdf) | Paper only | High | Town Centre 2.5 fps switches 114 → 86 |
| M2 | [Social grouping for tracking (CVPR 2012)](https://rlair.cs.ucr.edu/papers/docs/grouptracking.pdf) | Paper only | High | Switches 60 → 39 (also G69) |
| M3 | [You'll never walk alone (ICCV 2009)](https://mlanthology.org/iccv/2009/pellegrini2009iccv-you) | No code URL found | Low-Medium | Destination term useful, avoidance not |
| M4 | [Who are you with and where are you going? (CVPR 2011)](https://mlanthology.org/cvpr/2011/yamaguchi2011cvpr-you) | Paper only | Medium-High | Hidden destination and group per track |
| M5 | [Joint trajectories and groupings (ECCV 2010)](https://virtualhumans.mpi-inf.mpg.de/papers/lealPonsmollDagstuhl2011/lealPonsmollDagstuhl2011.pdf) | Paper only (not read) | Medium | Same idea as M2 |
| M6 | [Small groups in pedestrian crowds (TPAMI 2012)](https://rlair.cs.ucr.edu/papers/docs/grouptracking.pdf) | Paper only (not read) | Medium | Group detection from ground tracks |
| M7 | [Walking behaviour of social groups (PLoS ONE 2010)](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC2850937/) | Paper only | Medium | Abreast and V formations |
| M8 | [Social groups in crowds, review (2021)](https://arxiv.org/pdf/2107.13293) | Review | Low-Medium | V-shape confirmed in field studies |
| M9 | [Tracking social groups across cameras (TCSVT)](https://users.cs.duke.edu/~tomasi/papers/ristani/ristaniTCAS16.pdf) | Paper only | Medium | stu003 switches 31 → 10 (also G71) |
| M10 | [SocialTrack (2025)](https://arxiv.org/pdf/2508.12777v2) | Paper only | Low (High in G67) | Group priors for UAV traffic |
| M11 | [Constant-velocity pedestrian model (RA-L 2020)](https://arxiv.org/abs/1903.07933) | Code, licence not checked | High (baseline) | CV beats learned predictors |
| M12 | [TrajNet++ (T-ITS 2021)](https://arxiv.org/abs/2007.03639v3) | Code public, not checked | Low | Interactions matter in dense crowds |
| M13 | [ArTIST (CVPR 2021)](https://ar5iv.labs.arxiv.org/html/2012.02337) | Code stated, not checked | Medium | Switches 293 → 231 with interaction (also G40) |
| M14 | [AM-SORT (2024)](https://arxiv.org/html/2401.13950v1) | Not checked | Low | Learned non-linear predictor |
| M15 | [Motion patterns for global consistency (ICCV 2017)](https://arxiv.org/abs/1612.00604) | No code listed | High | Site path patterns score links |
| M16 | [Online non-linear motion patterns (CVPR 2012)](https://mlanthology.org/cvpr/2012/yang2012cvpr-multi) | Paper only | High | "Someone already walked here" prior |
| M17 | [Place-dependent people tracking (ISRR 2009)](https://unpaywall.org/10.1007%2F978-3-642-19457-3_33) | Paper only | High | Learned vanish and re-appear rates |
| M18 | [Goal-hierarchy motion priors (MVA 2017 and precursors)](https://unpaywall.org/10.1007%2Fs00138-017-0832-8) | Paper only | High | Goal IMM with a standing-still mode |
| M19 | [Lagrangian relaxation to min-cost flow (CVPR 2013)](https://openaccess.thecvf.com/content_cvpr_2013/html/Butt_Multi-target_Tracking_by_2013_CVPR_paper.html) | Paper only | Medium | Velocity term inside global linking |
| M20 | [Target-specific metric learning (TPAMI 2017)](https://arxiv.org/abs/1511.06654) | Paper only | Medium | Coherent dynamics of co-moving people |
| M21 | [Intertwined flows (TPAMI 2016)](https://fleuret.org/papers/wang-et-al-tpami2016.pdf) | Paper only | Medium | Vanish only at feasible places |
| M22 | [Tracking across disjoint views (ICCV 2003)](https://patents.google.com/patent/US7450735) | Patented (US 7,450,735) | High | Learned exit-to-re-entry density |
| M23 | [k-shortest paths tracking (TPAMI 2011)](https://rlair.cs.ucr.edu/papers/docs/grouptracking.pdf) | Paper only (reference only) | Low-Medium | Ground occupancy grid |
| M24 | [Hierarchical association (ECCV 2008)](https://rlair.cs.ucr.edu/papers/docs/grouptracking.pdf) | Paper only (reference only) | Medium | Conservative tracklets first |
| M25 | [Recursive Bayesian path prediction (GCPR 2013)](https://pure.uva.nl/ws/files/29423833/157078_gcpr13.pdf) | Dataset public | Medium | Interacting-multiple-model (IMM) filter: no gain on position; sojourn times |
| M26 | [Context-based path prediction (ECCV 2014)](https://jkooij.github.io/publications/2014_pathprediction) | Paper only | Medium-High | Context drives stop/go switching |
| M27 | [RNN surrogate for an IMM filter (2019)](https://ar5iv.labs.arxiv.org/html/1902.01739) | Paper only | Low | A hand-built IMM is enough |
| M28 | [Pedestrian behaviour models survey (2021)](https://arxiv.org/pdf/2003.11959) | Survey | Low-Medium | Intent and goal models |
| M29 | [Height and stride identification (ICPR 2002)](https://www.microsoft.com/en-us/research/?p=812581) | Paper only | Medium | 49% among 45 people |
| M30 | [View-invariant height and stride (2002)](https://mlanthology.org/eccv/2002/benabdelkader2002eccv-view) | Paper only | Medium | Oblique views not fatal |
| M31 | [Stride and cadence biometric (FG 2002)](https://www.microsoft.com/en-us/research/?p=812575) | Paper only | Low | Needs step-cycle resolution |
| M32 | [DroneGait benchmark (TMM 2024)](https://www.aminer.org/pub/6579291f939a5f4082f55e9f/gait-recognition-with-drones-a-benchmark) | Not checked | Low | Views far richer than 15-40 px |
| M33 | [CVVNet (2025)](https://arxiv.org/abs/2505.01837) | Not checked | Low | Low-to-high pitch 34-37% |
| M34 | [Aerial person recognition survey (2025)](https://arxiv.org/abs/2511.17674) | Survey | Low-Medium | Reference list |
| M35 | [CASIA Gait C (2006)](https://tsapps.nist.gov/bdbc/Search/Details/574) | Access form | Low | Night infrared gait, side view (also D46) |
| M36 | [Fisher motion descriptor (2016)](https://arxiv.org/pdf/1601.06931) | Not checked | Low | 98.7% on CASIA-C |
| M37 | [TIRNGaitNet](https://arxiv.org/pdf/2201.03323) | Not checked | Low | 99.5% on CASIA-C |
| M38 | [UAV-Gait50 (2026)](https://data.mendeley.com/datasets/rkkc7d4pdk) | Not checked | Low | 3-10 m altitude only |
| M39 | [Low-resolution UAV thermal pedestrian tracking (Sensors 2016)](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC4850960/) | Open-access paper (not read) | Low-Medium | Closest sensor geometry; unread |
| M40 | [Associating groups of people (BMVC 2009)](https://bmva-archive.org.uk/bmvc/2009/Papers/Paper167/Paper167.pdf) | Paper only | Medium | Group as context for matching |
| M41 | [Group re-ID by sparse features (ICCV 2017)](https://arxiv.org/pdf/1707.09173) | Not checked | Low | Appearance-based |
| M42 | [MACG group re-ID (TPAMI)](https://arxiv.org/abs/2104.14236) | Code, licence not checked | Low-Medium | Group graph with motion features |
| M43 | [HMGL group re-ID (2024)](https://arxiv.org/html/2412.18766v1) | Paper only | Low-Medium | Rank-1 95.3 CSG, 93.9 RoadGroup |
| M44 | [ViT random walk group re-ID (2024)](https://arxiv.org/html/2410.05808v1) | Not checked | Low | Copes with layout changes |
| M45 | [Group context GNN (TMM)](https://www.wict.pku.edu.cn/huwei/docs/20200210201008151373.pdf) | Not checked | Medium | K-NN layout graph on ground positions |
| M46 | [DoT-GNN (MM 2019)](https://ar5iv.labs.arxiv.org/html/2104.14236) | Not checked | Low | Synthesised group graphs |
| M47 | [Key-person aided re-ID (BMVC 2018)](https://arxiv.org/abs/1805.10017) | Paper only | High (idea) | Resolve the easiest member first |

## Viewpoint control is the one family that manufactures evidence

If held candidates are coin flips on the evidence already logged, the only way to break them is to collect different evidence. The camera's yaw and the drone's position are the agent's only means of doing that.

No paper chooses viewpoints to minimise identity switches or IDF1. The nearest are:

- **A track-swap penalty** inside POMDP guidance of UAVs that track several ground targets. Its formula could not be retrieved ([Ragi & Chong](https://doi.org/10.1109/TAES.2013.6621824)).
- **A visual-servo law** that keeps the mean and spread of several targets' image positions inside the field of view ([Gans et al.](https://dblp.uni-trier.de/rec/journals/trob/GansHND11.html)).
- **A stand-off orbit** whose radius follows the group's extent ([Oh et al.](https://core.ac.uk/download/79712877.pdf)).
- **Camera networks** that send a mobile camera for a close-up of the person whose identity is uncertain ([Casao et al.](https://repository.tudelft.nl/record/uuid:f70d2cbf-a0f9-4e92-afed-4b157c642b3c)).

The geometry adds a rule of its own; this is the notes' calculation, not a paper's:

- **Separation shrinks along the line of sight.** At a depression angle θ, two people standing one behind the other along the line of sight appear only sin θ times as far apart as the same pair standing side by side across it. At 30° that is half as far.
- **A standing person hides ground behind him.** A 1.7 m person hides 2.9 m of ground behind him at 30°.
- **The rule.** When a crew is ambiguous, the yaw should put the crew's long axis across the line of sight.

Scheduling one narrow camera's attention among several people is a mature field, and the methods are cheap:

- **Whittle indices** have a closed form; they point the camera at the track whose uncertainty one look would cut most ([Le Ny et al.](https://arxiv.org/abs/0810.5148)).
- **A factored POMDP on real pan-tilt cameras** kept 98.2, 96.6, 93.3, 91.5 and 87% of 1, 2, 3, 4 and 5 targets observed. In simulation it beat round-robin panning ([Natarajan et al.](https://ar5iv.labs.arxiv.org/html/1209.4275)).
- **A max-min fairness objective** stops any one target, such as a lookout standing apart, from going unobserved for long ([Natarajan et al. 2014](https://www.comp.nus.edu.sg/~lowkh/pubs/aamas2014p.pdf)).
- **A restless-bandit index** exists for targets that hide when searched ([Niño-Mora & Villar](https://ideas.repec.org/p/cte/wsrepe/ws120805.html)).
- **Searching and tracking under one objective.** Putting the search for undiscovered people and the tracking of known ones into a single mutual-information objective lowered OSPA² by 12-34% against a hand-weighted planner ([UniSaT](https://arxiv.org/html/2405.15997v2)).
- **A counting objective.** Minimising the posterior variance of the number of targets is literally "be sure how many people there are" ([Hoang & Vo](https://arxiv.org/abs/1312.6215)).

These rewards have closed forms. For example, the Cauchy-Schwarz divergence between two Poisson processes is half the squared L2 distance between their intensities ([Hoang et al.](https://arxiv.org/abs/1312.6224)). About 13 yaw candidates times 3-5 positions therefore fit far inside 100 ms. Because intruders react to rotor noise, the planner also needs a keep-out term. A void-probability constraint keeps the expected number of intruders inside a hearing disc below a threshold ([Nguyen et al.](https://arxiv.org/abs/1808.04445); [Beard et al.](https://arxiv.org/abs/1510.05532)).

**Verdict: the least certain family, and potentially the most important.** It is the only one that creates evidence about which figure is which for a held candidate:

- A look at a reported man's predicted work spot, while the candidate is still in view, turns "maybe him" into exclusion.
- Keeping a crew inside one camera footprint stops the long gap from opening at all.

Four points count against it:

- **No study reports identity or head-count gains from active viewpoint control for groups of people.**
- The one comparison that included flight dynamics found an active planner no better than a steady orbit: 0.31 m against 0.30 m pose error ([ActiveMoCap](https://ar5iv.labs.arxiv.org/html/1912.08568)).
- The replay cannot test a new camera path.
- The project's replay notes show report success flat across 45-75 m, so the lever is where and when to look, not how close to stand.

The largest published gains came from better beliefs about unseen targets rather than from richer view geometry: −12 to −34% OSPA (UniSaT), and +46% detection of an evasive target ([Wu et al.](https://arxiv.org/abs/2306.11301)).

Table 4. Active viewpoint, attention scheduling, reactive targets and cheap planners (56 entries).

| # | Item | Licence; commercial | Rating | What it offers here |
|---|---|---|---|---|
| V1 | [UAV path planning via POMDP (TAES 2013)](https://doi.org/10.1109/TAES.2013.6621824) | Paper only | High | Track-swap penalty in the guidance objective |
| V2 | [Nonmyopic view planning (2013)](https://arxiv.org/abs/1309.5401) | Paper only | Medium | Offline views that split hypotheses |
| V3 | [Keeping multiple targets in view (T-RO 2011)](https://dblp.uni-trier.de/rec/journals/trob/GansHND11.html) | Paper only | High | Hold the group's image mean and spread |
| V4 | [Coordinated stand-off tracking of target groups (TAES 2015)](https://core.ac.uk/download/79712877.pdf) | Paper only | High | Orbit radius follows group extent |
| V5 | [Distributed tracking with mobile camera networks (CVIU 2024)](https://repository.tudelft.nl/record/uuid:f70d2cbf-a0f9-4e92-afed-4b157c642b3c) | Paper CC BY-NC-ND; dataset linked | Medium | Overview, then close-up of the ambiguous person |
| V6 | [ActiveMoCap (CVPR 2020)](https://ar5iv.labs.arxiv.org/html/1912.08568) | GPL-3.0; copyleft | Medium | In flight, active ≈ steady orbit |
| V7 | [Active perception formation control (RA-L 2019)](https://arxiv.org/abs/1901.07813) | ROS code stated, licence not given | Low | Second look roughly perpendicular |
| V8 | [Detection-aware drone cinematography (IROS 2020)](https://arxiv.org/abs/2009.01565) | Paper only | Medium | Prefer views with high thermal contrast |
| V9 | [Visibility-aware trajectory optimisation (2021)](https://arxiv.org/abs/2103.06742) | Code released, link not captured | Medium | Distance, angle, occlusion cost per yaw |
| V10 | [Distributed MOT with limited fields of view (TSP 2021)](https://arxiv.org/abs/2012.12990) | Code, no licence file | Medium | Label consistency across views |
| V11 | [Distraction-robust active tracking (ICML 2021)](https://arxiv.org/abs/2106.10110) | MIT; yes | Medium | Look-alike distractors as a test set |
| V12 | [Probabilistic surveillance with active cameras (ICRA 2010)](https://web4.library.adelaide.edu.au/dspace/handle/2440/87285?mode=full) | Paper only | High | Mutual information over tracks and unseen people |
| V13 | [Maximising observation of multiple targets (AAMAS 2012)](https://www.comp.nus.edu.sg/~lowkh/pubs/aamas2012p.pdf) | Paper only | Medium | Reward = targets seen at adequate resolution |
| V14 | [POMDP control of active cameras (ICDSC 2012)](https://ar5iv.labs.arxiv.org/html/1209.4275) | Paper only | Medium | 98.2-87% of 1-5 targets observed |
| V15 | [Fairness in multi-target observation (AAMAS 2014)](https://www.comp.nus.edu.sg/~lowkh/pubs/aamas2014p.pdf) | Paper only | High | Max-min: no target starves |
| V16 | [Scheduling continuous-time Kalman filters (TAC 2011)](https://arxiv.org/abs/0810.5148) | Paper only | High | Closed-form Whittle index |
| V17 | [Indexability of Kalman restless bandits (NeurIPS 2015)](https://arxiv.org/abs/1509.04541) | Paper only | Medium | Index justified in discrete time |
| V18 | [Hunting elusive hiding targets (2011/2012)](https://ideas.repec.org/p/cte/wsrepe/ws120805.html) | Paper only | High | Index for targets that hide when watched |
| V19 | [Persistent monitoring of targets with uncertain states (2019-2020)](https://arxiv.org/abs/1909.13783) | Paper only | Medium | Slew fast, then dwell |
| V20 | [Persistent monitoring and sweeping (2011)](https://arxiv.org/abs/1102.0603) | Paper only | Medium | Speed profile along a fixed loop |
| V21 | [Minimising maximum weighted latency (2012)](https://arxiv.org/abs/1202.5619) | Paper only | Medium | Bounded revisits of gap and work areas |
| V22 | [Stochastic surveillance for quickest detection (IJRR 2013)](https://arxiv.org/abs/1210.3438) | Paper only | Medium | Per-region CUSUM plus random routing |
| V23 | [GM-PHD search and tracking with limited view (T-ASE 2021)](https://arxiv.org/abs/1812.09636) | Paper only | High | Search and track in one filter (also R74) |
| V24 | [UniSaT (SciTech 2025)](https://arxiv.org/html/2405.15997v2) | No code | High | One mutual-information objective, OSPA −12 to −34% |
| V25 | [Joint discovery and tracking planning (AAAI 2020)](https://arxiv.org/abs/1911.09807) | Paper only | Medium | Submodular; greedy within 1 − 1/e |
| V26 | [Cell multi-Bernoulli search-while-tracking (TPAMI 2023)](https://arxiv.org/abs/2108.11236) | Paper only | High | Information gain that includes missed detections |
| V27 | [Multi-target visual tracking with aerial robots (IROS 2014)](https://hal.archives-ouvertes.fr/hal-01137820) | Paper only | Medium | Footprint vs resolution, greedy 1/2 |
| V28 | [Unknown number of moving targets (IJRR 2017)](https://sites.temple.edu/pdames/files/2017/07/DamesTokekarKumarIJRR2017.pdf) | Paper only | Low | Multi-robot PHD (also R75) |
| V29 | [Online UAV planning for radio-tagged objects (TSP 2019)](https://arxiv.org/abs/1808.04445) | Paper only | High | Void-probability distance constraint (also R78) |
| V30 | [Void probabilities and Cauchy-Schwarz divergence for GLMB (2015)](https://arxiv.org/abs/1510.05532) | Paper only | High | Closed-form reward and keep-out term |
| V31 | [Adaptive, risk-aware target tracking (2021)](https://arxiv.org/abs/2105.03813) | Paper only | High (as a model) | Being heard = proximity-dependent failure |
| V32 | [Tracking with sensing danger zones (2024)](https://arxiv.org/abs/2404.07880) | Paper only | Medium | Hearing disc as a chance constraint |
| V33 | [Resilient tracking with danger zones (2024)](https://arxiv.org/abs/2409.11230) | Paper only | Low | Temporary failure argues for a later revisit |
| V34 | [Resilient active target tracking (2018)](https://arxiv.org/abs/1809.04032) | Paper only | Low | Plan for k lost looks |
| V35 | [AD-VAT (ICLR 2019)](https://iclr.cc/virtual/2019/poster/1082) | MIT; yes | Medium | Evasive targets for testing patrols |
| V36 | [Adversarial search and tracking with MARL (MRS 2023)](https://arxiv.org/abs/2306.11301) | Paper only | Medium | +46% detection; learned motion prior |
| V37 | [Pursuit-evasion with visibility constraints (IJRR 2010)](https://faculty.cc.gatech.edu/~seth/ResPages/pdfs/BhaHut10.pdf) | Paper only | Low | Panel rows as obstacles |
| V38 | [Hide-and-seek then pursuit-evasion (J R Soc Interface 2014)](https://pmc.ncbi.nlm.nih.gov/articles/PMC3973372/) | Paper only | Medium | Flatter prior over hiding places |
| V39 | [Detection-averse MDP control (2019)](https://arxiv.org/abs/1908.07691) | Paper only | Medium | Longer route to stay unheard |
| V40 | [Covert planning against imperfect observers (2023)](https://arxiv.org/abs/2310.16791) | Paper only | Low | Brief approaches over loitering |
| V41 | [Surveillance evasion by Bayesian RL (AISTATS 2023)](https://arxiv.org/abs/2109.14811) | Paper only | Low | Intruders who learn the patrol |
| V42 | [Patrols with minimal Kemeny constant (TAC 2015)](https://ccdc.ucsb.edu/node/12210) | Paper only | Medium | Randomise vantage order cheaply |
| V43 | [Markov-chain surveillance survey (2020)](https://arxiv.org/abs/2008.09050) | Survey | Medium | Speed vs unpredictability metrics |
| V44 | [Random walks with traversal costs (2026)](https://arxiv.org/abs/2603.26414) | Paper only | Low | Surprise index for patrol timing |
| V45 | [RFS sensor control (Automatica 2010)](https://espace.curtin.edu.au/handle/20.500.11937/48253?show=full) | Paper only | Medium | Rényi divergence reward |
| V46 | [Reward function for PHD sensor control (TAES 2011)](https://research-repository.rmit.edu.au/articles/journal_contribution/A_note_on_the_reward_function_for_PHD_filters_with_sensor_control/27483390) | Paper only | High | Closed-form Rényi reward |
| V47 | [Sensor management via multi-Bernoulli filtering (2014)](https://arxiv.org/abs/1312.6215) | Paper only | High | Minimise head-count variance |
| V48 | [Cauchy-Schwarz divergence for Poisson processes (T-IT 2015)](https://arxiv.org/abs/1312.6224) | Paper only | High | Half the squared L2 of intensities |
| V49 | [LMB sensor control (2015)](https://arxiv.org/abs/1502.01322) | Paper only | Medium | State plus head-count error cost |
| V50 | [Multi-sensor control by coordinate descent (2018)](https://arxiv.org/abs/1702.05858) | Paper only | Medium | Optimise yaw, then position |
| V51 | [Multi-sensor control with Cauchy-Schwarz divergence (2016)](https://arxiv.org/abs/1603.08355) | Paper only | Low | Multi-sensor only |
| V52 | [Distributed LMB multi-sensor control (2026)](https://arxiv.org/abs/2604.19160) | Paper only | Low | Multi-agent only |
| V53 | [Information acquisition with sensing robots (ICRA 2014)](https://arxiv.org/abs/1309.5390) | Paper only | High | Plans offline under linear-Gaussian models |
| V54 | [Sampling-based information gathering (IJRR 2014)](https://robotics.usc.edu/publications/840) | Paper only | Low-Medium | Offline route design under a budget |
| V55 | [Q-network for active information acquisition (IROS 2019)](https://arxiv.org/abs/1910.10754) | Possible repository, no licence | Medium | Offline-trained yaw policy |
| V56 | [Distributed sampling-based information gathering (IROS 2021)](https://arxiv.org/abs/2107.11163) | Paper only | Low | Multi-robot only |

## Crowd-aware detection can fix about a dozen mistakes at most

Detection fixes act on the smallest bucket. The ceiling is about a dozen of the 62:

- the 4 badly fitted boxes, each a false alarm that also leaves a man unreported;
- the 1 wrong-class report;
- the roughly 3 men who never produced a clean frame.

The 25 men whose main blocker was a low score, a small box or the fence also had clean frames. More clean frames would give the identity decision more evidence, but would not make the decision.

Two points raise the stakes slightly:

- **One false report can poison the identity ledger.** In the development logs, a dog reported as a man held back a whole crew of three: four mistakes from one box.
- **A new detector cannot be tested in replay**, only in flights.

The cheapest crowd fixes cost nothing at inference:

- **Loss-aware label assignment** cut the miss rate by 9.53 and 5.47 points on RetinaNet and FCOS ([LLA](https://arxiv.org/abs/2101.04307)).
- **One-to-one assignment** with a 3D max filter and an auxiliary dense loss raised CrowdHuman recall from 94.2 to 96.5 and cut mMR from 54.9 to 48.9, with no non-maximum suppression (NMS) at all ([DeFCN](https://github.com/Megvii-BaseDetection/DeFCN)).
- **Occlusion-simulated augmentation** is free in a simulator ([PedHunter](https://arxiv.org/abs/1909.06826)).
- **For a centre-heatmap detector,** focal inverse-distance targets keep adjacent people as separate peaks ([FIDTM](https://arxiv.org/abs/2102.07925)), and a split loss penalises any blob that covers two annotated people ([LC-FCN](https://arxiv.org/abs/1807.09856)).

One or two extra output channels go further:

- **A head-count branch** predicts how many pedestrians a proposal contains ([CaSe](https://www.ecva.net/papers/eccv_2020/papers_ECCV/html/2678_ECCV_2020_paper.php)).
- **A body-to-head offset** keeps two overlapping bodies with distinct heads apart ([BPJDet](https://arxiv.org/abs/2212.07652), GPL-3.0).
- **A "nearby person" hallucination** relaxes suppression where a second person is likely; it added +3.9 AP and +5.1 recall on CrowdHuman ([NOH-NMS](https://arxiv.org/abs/2007.13376)).

A per-peak head-count channel with classes 1, 2 and 3+ is the useful bridge to the identity bookkeeping of the previous sections. It gives that bookkeeping a measured head count for every merged blob.

**All of these numbers are for street-level pedestrians mostly taller than 50 px. No paper measured them on 15-40 px people or in thermal imagery.** At the far end of the patrol's range a head is only 2-6 px tall.

Posture and animals make the problem harder:

- At 13.5-22° below horizontal, a lying person loses three to four times his vertical pixels.
- A dog covers about the footprint of a crouching man.

The only cheap published way to tell such look-alikes apart is late fusion. A decision tree over separate visible and thermal detections raised F1 from 90.2% to 93.0% in aerial heron surveys, and flagged false positives with 90% recall ([Dionne-Pierre et al.](https://arxiv.org/abs/2511.22768)). A thermal study of hares and roe deer warns that a high benchmark mAP hid failures in the field ([Povlsen et al.](https://doi.org/10.3390/drones8010002)).

On the compute budget:

- **A tiny detector:** a 0.24 M-parameter model runs in 4.5 ms on one i7-8700 core ([FastestDet](https://github.com/dog-qiuqiu/FastestDet)).
- **Keep the resolution:** the Pareto-optimal small YOLO models cut depth and width before they cut input resolution ([YOLOBench](https://arxiv.org/abs/2307.13901)).
- **A strong small model:** RTMDet-tiny reaches 41.1 COCO AP with 4.8 M parameters and 8.1 GFLOPs ([RTMDet](https://arxiv.org/abs/2212.07784)).
- **Shrinking to fit:** structured pruning cuts a trained model down to the budget ([DepGraph](https://arxiv.org/abs/2301.12900)).
- **Too big:** standalone crowd counters such as P2PNet carry a VGG front end of about 59 MB, more than the whole 50 MB model budget ([P2PNet](https://arxiv.org/abs/2107.12746)).

Table 5. Crowded small-person detection, head counting, thermal posture and animals, CPU detectors and compression (71 entries; the notes' C1-C72, C59 unused).

| # | Item | Licence; commercial | Rating | What it offers here |
|---|---|---|---|---|
| P1 | [OTA label assignment (CVPR 2021)](https://arxiv.org/abs/2103.14259) | Apache-2.0; yes | High | Global assignment between neighbours |
| P2 | [LLA, loss-aware assignment (2021)](https://arxiv.org/abs/2101.04307) | Not checked | High | Miss rate −9.53 / −5.47 points, training only |
| P3 | [DeFCN (CVPR 2021)](https://github.com/Megvii-BaseDetection/DeFCN) | Apache-2.0; yes | High | NMS-free; recall 94.2 → 96.5 |
| P4 | [OneNet (ICML 2021)](https://arxiv.org/abs/2012.05780) | MIT; yes | Medium | Add class cost to target assignment |
| P5 | [PedHunter (AAAI 2020)](https://arxiv.org/abs/1909.06826) | Not checked | High | Occlusion-simulated augmentation |
| P6 | [CaSe, count- and similarity-aware R-CNN (ECCV 2020)](https://www.ecva.net/papers/eccv_2020/papers_ECCV/html/2678_ECCV_2020_paper.php) | No licence declared; unclear | High | Head-count branch per proposal |
| P7 | [PS-RCNN (ICME 2020)](https://arxiv.org/abs/2003.07080) | Not checked | Low-Medium | Mask the found person, look again |
| P8 | [Double Anchor R-CNN (2019)](https://arxiv.org/abs/1909.09998) | Not checked | Medium | Head and body per anchor |
| P9 | [BPJDet (ICME 2023)](https://arxiv.org/abs/2212.07652) | GPL-3.0; copyleft | Medium | Body-to-head offset channels |
| P10 | [Beta R-CNN (NeurIPS 2020)](https://arxiv.org/abs/2210.12758) | Not checked | Low-Medium | Overlap measured on visible mass |
| P11 | [F2DNet (ICPR 2022)](https://arxiv.org/abs/2203.02331) | Apache-2.0; yes | Medium | Centre heatmap plus light rescoring head |
| P12 | [NOH-NMS (MM 2020)](https://arxiv.org/abs/2007.13376) | Not checked | Medium-High | Neighbour hallucination, +5.1 recall |
| P13 | [Confluence (2020)](https://arxiv.org/abs/2012.00257) | Not checked | Medium | IoU-free clustering, +5.3-7.2 AR |
| P14 | [Visibility-guided NMS (2020)](https://arxiv.org/abs/2006.08547) | Not checked | Medium | Suppress on visible boxes |
| P15 | [SG-NMS (ECCV 2020)](https://arxiv.org/abs/1912.01674) | Not checked | Medium | Embedding keeps overlapping neighbours |
| P16 | [GossipNet, learned NMS (2017)](https://arxiv.org/abs/1705.02950) | Custom licence (NOASSERTION) | Low-Medium | Box-only learned rescoring |
| P17 | [Relation networks (2017)](https://arxiv.org/abs/1711.11575) | MIT; yes | Low-Medium | Learned duplicate removal |
| P18 | [DDQ (CVPR 2023)](https://arxiv.org/abs/2303.12776) | Apache-2.0; yes | Low | Teacher only; 93.8 AP CrowdHuman |
| P19 | [H-DETR, hybrid matching (CVPR 2023)](https://arxiv.org/abs/2207.13080) | MIT; yes | Medium (principle) | Auxiliary one-to-many branch |
| P20 | [Group DETR (ICCV 2023)](https://arxiv.org/abs/2207.13085) | No licence declared | Low-Medium | DETR training only |
| P21 | [PED, DETR for crowds (2020)](https://arxiv.org/abs/2012.06785) | Not checked | Low | GPU |
| P22 | [LW-DETR (2024)](https://arxiv.org/abs/2406.03459) | Apache-2.0; yes | Low | Not CPU-friendly |
| P23 | [P2PNet (ICCV 2021)](https://arxiv.org/abs/2107.12746) | Custom licence (NOASSERTION) | High (head design), Low (model) | One-to-one point targets; VGG about 59 MB |
| P24 | [FIDTM (TMM)](https://arxiv.org/abs/2102.07925) | MIT; yes | High | Sharp targets keep adjacent peaks apart |
| P25 | [LC-FCN (ECCV 2018)](https://arxiv.org/abs/1807.09856) | Not checked | High | Blob-split loss |
| P26 | [Count-ception (2017)](https://arxiv.org/abs/1703.08710) | Not checked | Medium | Redundant local head-count channel |
| P27 | [CSRNet (CVPR 2018)](https://arxiv.org/abs/1802.10062) | No licence declared | Low-Medium | Density baseline, too heavy |
| P28 | [Bayesian loss for counting (ICCV 2019)](https://arxiv.org/abs/1908.03684) | Not checked | Medium | Point-supervised density loss |
| P29 | [DM-Count (NeurIPS 2020)](https://arxiv.org/abs/2009.13077) | MIT; yes | Medium | Optimal-transport density loss |
| P30 | [LSC-CNN (TPAMI 2020)](https://arxiv.org/abs/1906.07538) | MIT; yes | Low-Medium | Head-detection counting |
| P31 | [CroHD / HeadHunter (CVPR 2021)](https://arxiv.org/abs/2103.13516) | MIT; yes | Medium | Head tracking in crowds (also G34, D14) |
| P32 | [CLTR (ECCV 2022)](https://arxiv.org/abs/2202.13065) | MIT; yes | Low | GPU |
| P33 | [STEERER (ICCV 2023)](https://arxiv.org/abs/2308.10468) | MIT; yes | Low | Heavy backbone |
| P34 | [PET point-query quadtree (ICCV 2023)](https://arxiv.org/abs/2308.13814) | MIT; yes | Low-Medium | Second look only at dense blobs |
| P35 | [APGCC (ECCV 2024)](https://arxiv.org/abs/2405.10589) | MIT; yes | Medium | Stable point matching in training |
| P36 | [RGBT-CC (CVPR 2021)](https://arxiv.org/abs/2012.04529) | Not checked | Medium | 2,030 RGB-thermal pairs, 138,389 people |
| P37 | [Pixel Distill / UP-COUNT (2025)](https://arxiv.org/abs/2502.04014) | Not checked | Medium | Tiny-person points from a moving drone |
| P38 | [LCDnet (2023)](https://arxiv.org/abs/2302.05374) | Not checked | Medium | Light density net on drone RGB-thermal data |
| P39 | [Real-time crowd counting for embedded systems (2025)](https://arxiv.org/abs/2510.13250) | Not checked | Medium | 71.9 FPS on Jetson TX1 |
| P40 | [Lightweight feature-fusion counting (2024)](https://arxiv.org/abs/2401.05968) | Not checked | Low-Medium | MobileNet backbones |
| P41 | [TCFormer (2025)](https://arxiv.org/abs/2512.22203) | Not checked | Low-Medium | Head count as density grades |
| P42 | [LIMM (ECAI 2025)](https://arxiv.org/abs/2508.16970) | No licence declared | Low-Medium | Small receptive fields for tiny heads |
| P43 | [UAV human detection with optical and infrared (2020)](https://arxiv.org/abs/2008.04197) | Not checked | Medium | Anchors plus resolution: over 20% fewer misses |
| P44 | [Real-time human detection by UAVs (2024)](https://arxiv.org/abs/2401.03275) | Not checked | Low-Medium | Thermal accuracy by viewing angle |
| P45 | [Drone thermal wildlife detection study (2023)](https://arxiv.org/abs/2310.11257) | Not checked | Low-Medium | Small thermal animal negatives |
| P46 | [Hare and roe deer in thermal video (Drones 2024)](https://doi.org/10.3390/drones8010002) | Open-access paper | Medium | High mAP hid field failures |
| P47 | [Visible-thermal fusion for animal surveys (Sci Rep 2023)](https://www.nature.com/articles/s41598-023-37295-7) | Open-access paper | Medium | Fusion helps cryptic animals most |
| P48 | [Fusion or Confusion? (2025)](https://arxiv.org/abs/2511.22768) | Not checked | Medium-High | Decision-tree late fusion, F1 90.2 → 93.0 |
| P49 | [YOLA (NeurIPS 2024)](https://arxiv.org/abs/2410.18398) | No licence declared | Medium | Low-light RGB front end |
| P50 | [FeatEnHancer (ICCV 2023)](https://arxiv.org/abs/2308.03594) | Not checked | Low-Medium | +5.7 mAP on ExDark |
| P51 | [MAET (ICCV 2021)](https://arxiv.org/abs/2205.03346) | Not checked | Medium | Physically based darkening, training only |
| P52 | [Fusion factor in FPN (WACV 2021)](https://arxiv.org/abs/2011.02298) | Not checked | High (if FPN) | One scalar per level for tiny sizes |
| P53 | [SSPNet (GRSL 2021)](https://arxiv.org/abs/2107.01548) | Apache-2.0; yes | Medium | Weighted negative sampling |
| P54 | [Scale-aware AutoAug (CVPR 2021)](https://arxiv.org/abs/2103.17220) | Not checked | Medium | Scale-aware augmentation |
| P55 | [DCFL (CVPR 2023)](https://arxiv.org/abs/2304.08876) | Not checked | Low-Medium | Oriented tiny boxes for lying people |
| P56 | [CPR, coarse point supervision (CVPR 2022)](https://arxiv.org/abs/2203.09338) | MIT; yes | Low | Click labels for real footage |
| P57 | [P2BNet (ECCV 2022)](https://arxiv.org/abs/2207.06827) | MIT; yes | Low | Point-to-box labels |
| P58 | [Perceptual GAN (2017)](https://arxiv.org/abs/1706.05274) | Not checked | Low | Feature super-resolution costs inference time |
| P60 | [FastestDet](https://github.com/dog-qiuqiu/FastestDet) | BSD-3-Clause; yes | Medium | 4.5 ms on one core; COCO AP 13.0 |
| P61 | [YOLOBench (2023)](https://arxiv.org/abs/2307.13901) | Repository removed | High (guidance) | Cut depth and width before resolution |
| P62 | [RTMDet (2022)](https://arxiv.org/abs/2212.07784) | Apache-2.0; yes | Medium | Tiny: 4.8 M params, 41.1 AP |
| P63 | [EdgeYOLO (2023)](https://arxiv.org/abs/2302.07483) | Apache-2.0; yes | Medium | VisDrone AP50 44.8 |
| P64 | [Pelee (NeurIPS 2018)](https://arxiv.org/abs/1804.06882) | Apache-2.0; yes | Low | Superseded |
| P65 | [Tiny-DSOD (BMVC 2018)](https://arxiv.org/abs/1807.11013) | Custom licence (NOASSERTION) | Low | 0.95 M-parameter design point |
| P66 | [YOLO Nano (2019)](https://arxiv.org/abs/1910.01271) | No code | Low | About 4 MB model |
| P67 | [MCUBench (2024)](https://arxiv.org/abs/2409.18866) | Not checked | Low | Microcontroller trade-offs |
| P68 | [Detectors on heterogeneous edge devices (2024/2026)](https://arxiv.org/abs/2409.16808) | Not checked | Low-Medium | Accuracy gaps widen with more objects |
| P69 | [Drone person detection with YOLOv8-nano (2026)](https://arxiv.org/abs/2607.10605) | Not checked | Low-Medium | VisDrone recall 41% |
| P70 | [Integer-only inference and QAT (2017)](https://arxiv.org/abs/1712.05877) | Not checked | Medium | Quantisation-aware training for faint small peaks |
| P71 | [DepGraph / Torch-Pruning (CVPR 2023)](https://arxiv.org/abs/2301.12900) | MIT; yes | Medium-High | Structured pruning to the budget |
| P72 | [Network Slimming (ICCV 2017)](https://arxiv.org/abs/1708.06519) | MIT; yes | Medium | Channel pruning by batch-norm scale |

## No public dataset holds thermal drone crews with identities

The 47 new datasets confirm the earlier conclusion from a new angle: **no public thermal, oblique, low-altitude drone dataset with person identities exists**. None matches the patrol's line of sight of 13-22° below horizontal with people 15-40 px tall.

The closest evaluation sets for the identity problem are all RGB:

- **D-PTUAC** follows one person through a drone-filmed crowd of identical uniforms across 138 sequences; 44 trackers dropped clearly on it ([D-PTUAC](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10762134/)).
- **MDMT** has 11,454 identities from two drones, with 543,444 boxes marked as occluded ([MDMT](https://github.com/VisDrone/Multi-Drone-Multi-Object-Detection-and-Tracking)).
- **TeamTrack** has drone views of uniformly dressed players who cross constantly ([TeamTrack](https://atomscott.github.io/TeamTrack)).
- **HT21** includes two night sequences of head tracks filmed from an elevated camera ([HT21](https://motchallenge.net/data/Head_Tracking_21/)).
- **LMOT** gives track IDs under real low light ([LMOT](https://github.com/xinzwang/LMOT)).

Only five new items are clearly usable commercially:

- **MEVA and MEVID** (CC BY 4.0): visible, thermal infrared and drone video of about 100 actors, with a re-identification layer of 158 identities. Whether the infrared and drone video are annotated is not stated ([MEVA](https://mevadata.org/); [MEVID](https://github.com/Kitware/MEVID)).
- **MATRIX** (CC BY-SA 4.0): a synthetic scene filmed by eight drones, with line-of-sight flags for every camera ([MATRIX](https://github.com/KostaDakic/MATRIX)).
- **OpenThermalPose2** (MIT licence).
- **A thermal keypoint set** of 2,500 images (CC BY 4.0).

BEDLAM's licence forbids training for surveillance use outright ([BEDLAM](https://bedlam.is.tue.mpg.de/license.html)).

For prone and crawling people, two sets stand out:

- **PDIWS** composites thermal intruders into classes for creeping, crawling, stooping and climbing ([PDIWS](https://github.com/thuan-researcher/Intruder-Thermal-Dataset)).
- **AIResQ** has 17,550 thermal person boxes in atypical poses, filmed from cable cars, bridges and towers ([AIResQ](https://www.nature.com/articles/s41597-026-07663-9)).

For the decisions that matter, the project's own logs are the better dataset. They hold 1,762 replayed flights with true identities on every frame, recorded with the same rules and the same camera, and the replay reproduces 873 of 880 fresh flights.

Public sets fit two narrower roles:

- **Stress tests for a hijack guard** on look-alike crossings: D-PTUAC, MDMT, TeamTrack and SportsMOT.
- **Detector pre-training for postures:** PDIWS, AIResQ and UPPET.

Scripted look-alike intruders who deliberately cross and merge would turn the simulator into the adversarial identity benchmark that public data lacks. This is the test idea behind the distraction-robust active-tracking game ([Zhong et al.](https://arxiv.org/abs/2106.10110)). A game-engine thermal study warns that synthetic thermal frames carry "a significant domain gap" when used alone ([ARMA3 study](https://arxiv.org/pdf/2310.20412v1)).

Table 6. Datasets with person identities, night/low-light tracking, crowds and synthetic or posture data (47 entries).

| # | Item | Licence; commercial | Rating | What it offers here |
|---|---|---|---|---|
| D1 | [MEVA](https://mevadata.org/) | CC BY 4.0; yes | High | Visible, thermal and drone video, about 100 actors, open S3 |
| D2 | [MEVID](https://github.com/Kitware/MEVID) | CC BY 4.0; yes | Medium-High | 158 identities, 8,092 tracklets |
| D3 | [MMOT, drone multispectral MOT](https://github.com/annzstbl/mmot) | CC BY-NC-ND 4.0; no | Low-Medium | Near-infrared bands, 80-200 m |
| D4 | [LasHeR](https://github.com/BUGPLEASEOUT/LasHeR) | None stated; treat as research-only | Low | RGB-thermal single-object tracking |
| D5 | [PTB-TIR](https://arxiv.org/abs/1801.05944) | None stated | Low | Thermal single-pedestrian tracking |
| D6 | [CSIR-CSIO MOTIID](https://arxiv.org/html/2408.06868v2) | Not stated | Low | Ground-level thermal MOT |
| D7 | [TNO multiband collection](https://arxiv.org/html/2408.06868v2) | Not stated | Low | NIR and LWIR fusion imagery |
| D8 | [DSIAC ATR database](https://arxiv.org/html/2408.06868v2) | NATO-country researchers only; no | Low | MWIR, access-restricted |
| D9 | [BUPTCampus](https://github.com/dyhBUPT/BUPTCampus) | Academic only; no | Medium | 3,080 identities, RGB-IR tracklets |
| D10 | [M3OT](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12686387/) | Not read | Low | Vehicles only |
| D11 | [Anti-UAV410 / CST Anti-UAV](https://github.com/ZhaoJ9014/Anti-UAV) | Code MIT; data unclear | Low | Drones, not people |
| D12 | [LMOT, tracking in the dark](https://github.com/xinzwang/LMOT) | CC BY-NC 4.0 (code MIT); no | Medium | Real low-light track IDs (also G55) |
| D13 | [LLMOT (CRTrack)](https://arxiv.org/abs/2502.16809) | Not stated | Low | MOT17 darkened (also G56) |
| D14 | [HT21 / CroHD](https://motchallenge.net/data/Head_Tracking_21/) | CC BY-NC-SA 3.0; no | Medium | Elevated, two night sequences (also G34, P31) |
| D15 | [D-PTUAC](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10762134/) | Not verified | High (evaluation) | Look-alike uniformed crowd from a drone |
| D16 | [MDMT](https://github.com/VisDrone/Multi-Drone-Multi-Object-Detection-and-Tracking) | None stated; unclear | Medium-High | 11,454 identities, occlusion labels |
| D17 | [MDMOT](https://arxiv.org/html/2505.18727v1) | Not found | Low (unverified) | Multi-view drone set |
| D18 | [TeamTrack](https://atomscott.github.io/TeamTrack) | Not stated | Medium-High | Drone views of look-alike players |
| D19 | [AerialMPT and KIT AIS](https://www.dlr.de/en/eoc/about-us/remote-sensing-technology-institute/photogrammetry-and-image-analysis/public-datasets/aerialmpt-a-dataset-for-pedestrian-tracking-in-aerial-imagery) | Not stated | Low | 600-1,400 m altitude (also G52) |
| D20 | [DynUAV](https://arxiv.org/abs/2603.05970) | Not released | Low | Ego-motion benchmark (also G50) |
| D21 | [DIVOTrack](https://github.com/shengyuhao/DIVOTrack) | Licence file not read; password by e-mail | Low-Medium | Cross-view re-association |
| D22 | [SportsMOT](https://github.com/MCG-NJU/SportsMOT) | CC BY-NC 4.0; no | Medium | Look-alike crossings (also G20) |
| D23 | [PersonPath22](https://github.com/amazon-science/tracking-dataset) | CC BY-NC 4.0 (code Apache-2.0); no | Medium-Low | Amodal boxes for occlusion |
| D24 | [HiEve](https://arxiv.org/abs/2005.04490) | Not found | Medium | Long tracks in crowds; site down |
| D25 | [PANDA](https://arxiv.org/abs/2003.04852) | CC BY-NC-SA 4.0 (third-party index); no | Medium | Group labels with trajectories |
| D26 | [Wildtrack](https://www.epfl.ch/labs/cvlab/data/data-wildtrack/) | None stated; unclear | Medium | Dense crossing at 2 fps |
| D27 | [JRDB, JRDB-Act, JRDB-Social](https://jrdb.erc.monash.edu/) | CC BY-NC-SA 3.0; no | Low-Medium | Social-group membership labels |
| D28 | [GMOT-40](https://github.com/Spritea/GMOT40) | Not stated | Low | Look-alike stress test |
| D29 | [MATRIX](https://github.com/KostaDakic/MATRIX) | CC BY-SA 4.0; yes (share-alike) | Medium-High | Synthetic multi-drone people with line-of-sight flags |
| D30 | [MultiviewX](https://github.com/hou-yz/MultiviewX) | None stated | Medium | Synthetic dense crossing |
| D31 | [JTA](https://github.com/fabbrimatteo/JTA-Dataset) | CC BY-NC 4.0 plus agreement; no | Medium | Synthetic crowds, per-joint occlusion |
| D32 | [PDIWS](https://github.com/thuan-researcher/Intruder-Thermal-Dataset) | None; paper withdrawn | Medium (High for postures) | Thermal creeping and crawling intruders |
| D33 | [Thermal aerial synthetic enhancement](https://github.com/larics/thermal_aerial_synthetic) | No data licence (paper CC BY 4.0) | Medium | Paste objects into thermal frames |
| D34 | [SODA thermal segmentation](https://arxiv.org/pdf/2205.13278) | Not verified | Low | GAN-translated thermal |
| D35 | [CosFly](https://arxiv.org/abs/2605.19120) | Not read | Low | CARLA drone data generator |
| D36 | [BEDLAM / BEDLAM 2.0](https://bedlam.is.tue.mpg.de/license.html) | Non-commercial; bans surveillance use | Low | Licence rules it out |
| D37 | [UPPET thermal poses](https://huggingface.co/datasets/MCormier-KA/uppet_dataset) | CC BY-NC-SA 3.0 (parts); no | Medium | 118,924 thermal poses |
| D38 | [OpenThermalPose2](https://huggingface.co/datasets/issai/OpenThermalPose2) | MIT; yes | Medium | Thermal non-walking postures |
| D39 | [LWIRPOSE](https://arxiv.org/abs/2404.10212) | Not stated | Low | Small LWIR pose set |
| D40 | [Thermal keypoint dataset (Mendeley 2026)](https://data.mendeley.com/datasets/64dhsznpfx/1) | CC BY 4.0; yes | Low | 2,500 thermal images |
| D41 | [AIResQ](https://www.nature.com/articles/s41597-026-07663-9) | Not verified | High (detector) | Elevated thermal, atypical poses |
| D42 | [POP, partially occluded persons](https://www.mdpi.com/2313-433X/11/12/436) | Not verified | Medium (detector) | Occluded UAV thermal people |
| D43 | [UCF-ARG](https://www.crcv.ucf.edu/research/data-sets/ucf-arg/) | None stated | Medium | Aerial digging and carrying |
| D44 | [Drone-Action](https://www.mdpi.com/2504-446x/3/4/82) | Not verified | Low-Medium | Low-altitude actions |
| D45 | [AVI, aerial violent individuals](https://arxiv.org/pdf/1806.00746) | Not stated; no release | Low | Drone keypoints |
| D46 | [CASIA Gait C](https://tsapps.nist.gov/bdbc/Search/Details/574) | Research licence, not read | Low | Night infrared gait (also M35) |
| D47 | [MDOT, multi-drone single-object tracking](https://arxiv.org/pdf/2003.06994) | Not stated | Low | Single target |

## Conclusion

The catalogue changes the question more than it answers it. The new association, filtering and viewpoint papers are rich in machinery and almost empty of measurements in this regime:

- no paper tests any of these methods on thermal drone video of small groups;
- no paper reports linking accuracy across gaps of 5-60 s;
- no paper chooses viewpoints to reduce identity errors.

The project's replay, not the literature, therefore has to supply the effect sizes. The replay bounds also fix the shape of the plan. The two families that can be improved offline, the tracker and the detector, together stop short of the target even at their ceilings. The remaining mistakes sit on candidates whose evidence is balanced. When each report is matched to one box, knowing how many crew members are new does not help unless it also says which one.

So the yardstick for every remaining idea is how far it moves held-candidate precision away from the current 32-48%. Check that in replay before any flight. At least one change that collects new evidence in flight will probably be needed. Mistake counts below are on the fresh set; one mistake there is about 0.55 per 2000 seeds.

**What to try next, in order**

1. **Hijack guard in the frame-to-frame tracker.**
   - *Where:* tested in replay in minutes. Sources: G2-G4, G11, G35-G36 and R31-R33.
   - *What:* keep a two-hypothesis episode at every crossing, with at most one later swap. Keep a briefly missed reported man in place with an occluded-by link and a detection probability that drops when boxes overlap. Add a merged-measurement hypothesis. Freeze velocity and size updates from boxes that overlap a crew mate.
   - *Target:* the 10 hijack misses and the repeats that follow them.
   - *Ceiling:* 11 of 62 on the fresh set and 9 of 80 on the development set, about 6 per 2000 seeds.
   - *Published effect:* +1.0 to +2.08 HOTA as a plug-in, on RGB benchmarks.
   - *Stop rule:* drop it if repeats rise, as they did with stricter joining (142 → 172).

2. **New evidence for held candidates, tested in replay.**
   - *Where:* sources R48-R52, R63-R71, R76, M17-M18, M22 and M25-M26.
   - *What:* add four kinds of evidence, either as features of the existing P(new) model or as an exact belief per crew (at most 120 assignments):
     - exclusion carried through gaps;
     - "seen and empty" evidence at reported men's predicted spots;
     - merge/split head-count bounds;
     - behaviour states: stop or work mode, how often people vanish and re-appear at each place, and a learned density of where and when people re-enter the view.
   - *Target:* held 8, re-linked 2 and repeats 12.
   - *Ceiling:* about 22, about 12 per 2000 seeds. No published effect size exists.
   - *Go/no-go:* go ahead only if, in cross-set testing, the confident picks on held candidates are clearly right more often than the 32-48% baseline.

3. **Crew-hold and verification-look flight behaviour.**
   - *Where:* sources V1, V3-V5, V12, V15-V16, V18, V24 and V29-V30.
   - *What:*
     - keep the crew's image mean and spread inside the view, with an orbit radius that follows the group;
     - turn the crew's long axis across the line of sight;
     - spend a look on a reported man's predicted spot whenever a candidate is held;
     - schedule looks by Whittle index with a fairness floor;
     - respect a void-probability hearing limit.
   - *Target:* the same bucket as item 2, but this collects evidence the logs do not contain.
   - *Evidence and cost:* no published identity gain exists, and in the one flight comparison a steady orbit matched an active planner. It needs fresh-seed flights under the hold-out protocol.
   - *When:* this is the route to take if item 2 cannot lift held-candidate precision.

4. **Head-count head and crowd-aware training for the detector.**
   - *Where:* needs flights. Sources P1-P6, P12, P24-P25 and P48.
   - *What:* a per-peak head count (1, 2, 3+); FIDT targets with a blob-split loss; occlusion-simulated renders; loss-aware or one-to-one label assignment; a dog class with late fusion.
   - *Ceiling:* about 12: bad boxes 8, wrong class 1 and about 3 men never seen cleanly. It also supplies head-count evidence to item 2.
   - *Published effect:* +2.3 to +5.1 recall points and about −3.6 to −9.5 miss-rate points, on pedestrians taller than 50 px.

5. **Coordinates-only learned association (G8-G9), trained on the logs' true identities.**
   - *When:* only if the hand-written rules of item 1 stall.
   - *Ceiling:* the same 11 mistakes as item 1.

**Do not retry:**

- thresholds, birth rules or joining rules;
- height, gait or thermal brightness as primary identity cues;
- a full PMBM or GLMB rewrite just for calibration;
- GPU transformer trackers;
- public identity datasets as training data.
