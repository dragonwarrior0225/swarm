# Identity bookkeeping for small look-alike crews: is this figure new or already reported?

Scope note: IDs such as R9, G2, M40 or V16 refer to entries of the earlier catalogue `/root/swarm_dev/reports/Night group tracking datasets and papers.md`. Those items are mentioned only briefly here; everything else below was not in that catalogue or in `Drone patrol datasets and papers.md`. Cost figures for 2 CPU cores are my own estimates unless a source is given.

## 1. Group / extended-target tracking with an uncertain member count: what gives a usable head count and "which detection is a new member"?

### Takeaway
Group and extended-target filters mostly estimate a group's centre, extent and graph structure. They do not say which detection is a new member. Two cheap parts carry over. The first is a recursive **head-count estimate** from how many detections a crew produces: the gamma measurement rate of GGIW models, or the binomial "N-mixture" count model from ecology. That estimate bounds how many unreported men a crew can still contain. The second is **matching the ledger to the figures in view by optimal transport with a learned "dustbin"**, taken from video individual counting. That literature counts every person in a moving-drone video exactly once, and there it beat tracker-based counts by a factor of 4-6 in counting error. The per-detection Bayes P(new) of PMBM (R9-R10) is already tested in the project's replay and is not the bottleneck.

### Cited Findings
- **GGIW-PMBM (Granström, Fatemi, Svensson; arXiv 2016; already listed as R46).** Each target carries a gamma-distributed Poisson measurement rate. Prediction is α₊ = α/η, β₊ = β/η, where η is a forgetting factor. The update is α = α₊ + |W| and β = β₊ + 1, where |W| is the number of detections assigned to the target in this scan. When two targets are close, their measurements form one cluster. There the PMBM localisation error stayed stable while the δ-GLMB and LMB errors grew. — [ar5iv 1605.06311](https://ar5iv.labs.arxiv.org/html/1605.06311)
- **Rate maintenance.** Granström and a co-author (FUSION 2012, file "GranstromO2012_PoissRate"; I could not load the page to confirm the co-author) estimate each target's measurement rate recursively with a gamma prior. They merge the gamma mixtures from different association hypotheses by analytic Kullback-Leibler minimisation. — [PDF (host unreachable during this session; summary from search snippet)](https://people.isy.liu.se/rt/karl/publications/GranstromO2012_PoissRate.pdf)
- **One object made of several sub-objects with shared kinematics.** "An extended target tracking model with multiple random matrices and unified kinematics" models each sub-object's measurement rate as gamma-distributed, the gamma being the conjugate prior of the Poisson rate. This is structurally a crew of members sharing one motion. Authors and venue were not verified. — [arXiv 1406.2135](https://ar5iv.labs.arxiv.org/html/1406.2135)
- **Augmented labelled RFS for group objects (Yang, Liang, Shi, Zhang, Cao; arXiv preprint 2024, v4 Aug 2024).** Each labelled element carries kinematic state, track label and group information. An LMB filter estimates states, labels and group structure jointly. The authors cite group formation, death, merging and splitting as the difficulty. The abstract gives no metrics, no cost and no code. — [arXiv 2403.13562](https://arxiv.org/abs/2403.13562)
- **Group-structure graphs (Gning, Mihaylova, Maskell, Pang, Godsill; IEEE TSP 59(4):1383-1396, 2011).** Each group is a graph whose nodes are targets. Graph structure and states are updated jointly by sequential Monte Carlo with a Metropolis-Hastings step. It was tested on merging, splitting and crossing groups and on real GMTI radar data. MATLAB code is on File Exchange. — [Lancaster record](https://www.research.lancs.ac.uk/portal/en/publications/group-object-structure-and-state-estimation-with-evolving-networks-and-monte-carlo-methods(06bce613-c1c9-477c-a585-c17558f8a7c0).html); [code](https://www.mathworks.com/matlabcentral/fileexchange/43906-group-object-structure-and-state-estimation-with-evolving-networks-and-monte-carlo-methods)
- **Other group-RFS work, not read.** The same search surfaced a belief-propagation method that jointly infers existence, group structure, association and states, and a Gibbs-GLMB method for resolvable groups. Its cost reportedly grows quickly with group membership. These come from search summaries only and were not opened. — [augmented LRFS related work](https://arxiv.org/html/2403.13562v4); [EURASIP JASP 2022 paper](https://link.springer.com/article/10.1186/s13634-022-00929-5)
- **N-mixture models (Royle, Biometrics 60(1):108-115, 2004).** The true abundance N at a site is latent, with a Poisson or other mixing prior. Repeated counts are modelled as y_t ~ Binomial(N, p_t). Replication makes N estimable from unmarked counts. The R package `unmarked` (`pcount`) fits it. A later review warns that N and p can be weakly identifiable. — [USGS record](https://pubs.usgs.gov/publication/5224798); [pcount docs](https://search.r-project.org/CRAN/refmans/unmarked/html/pcount.html); [review of N-mixture models](https://pubs.usgs.gov/publication/70274657)
- **Video individual counting (VIC) from moving drones.** This is the "count every person exactly once" problem. In GD3A (Fan, Wan, Han, Ma, Chan; arXiv Jan 2026), head descriptors of two frames are matched by optimal transport with an extra dustbin row and column. Descriptors left unmatched in the later frame count as inflow, that is new people. The dustbin score is predicted per frame pair by a small transformer and trained end to end. Total count = first-frame count + sum of inflows. — [arXiv 2601.12500](https://arxiv.org/html/2601.12500v1)
- **VIC results on MovingDroneCrowd++ (video-level MAE).** The values are:
  - tracker-based counts: ByteTrack 244.32, OC-SORT 188.49, MOTIP 116.61;
  - counting-style methods: DRNet 83.04, CGNet 80.85, SDNet 76.24, GD3A 40.11.
  - The adaptive dustbin lowered MAE from 54.14 to 32.25 in ablation. These ablation numbers differ from the main table, probably because they use another split (not resolved).
  - GD3A stayed stable for frame gaps from 0.04 s to 6 s. Competing methods peaked near 1 s.
  
  Source: [arXiv 2601.12500](https://arxiv.org/html/2601.12500v1)
- **Predecessor (MovingDroneCrowd, arXiv 2025).** Inflow and outflow density maps are learned from frame pairs with only enter/exit labels. Unique count = summed inflow. — [arXiv 2503.10701](https://arxiv.org/html/2503.10701v2)
- **Negative information (Koch, Information Fusion 8(1):28-39, 2007).** Expected but missing detections are treated as Bayesian evidence through a refined sensor model. Listed uses include tracking unresolved group targets and early detection of stopping ground targets. — [record](https://www.bohrium.com/paper-details/on-exploiting-negative-sensor-evidence-for-target-tracking-and-sensor-data-fusion/812132183148855296-2426); [NATO lecture notes](https://www.sto.nato.int/publications/STO%20Educational%20Notes/RTO-EN-SET-157-2011/EN-SET-157(2011)-03.pdf)
- **Already catalogued.** The earlier catalogue holds coalescence (JPDA starts one track for two close entrants: R21-R25), merged-measurement models (R31-R34), CPHD head-count distributions (R3), random-matrix group tracking (R42-R45) and head-count conservation through merges and splits (R48-R52). — see the earlier catalogue's Table 2

### Inferences
- **Crew head-count posterior (N-mixture form): the single most useful new constraint.**
  - *Rule:* P(N | counts) ∝ π(N) · Π_t Binom(y_t; N, p_t), for N ≥ max_t y_t. Here y_t counts figures in frames whose footprint covers the crew's whole work area. p_t is the simulator-calibrated per-man detection probability for that frame's range, posture and overlap. π(N) is the crew-size prior from the rules (1: 45%, 2: 35%, 3: 13%, 4: 5%, 5: 2%; [project rules note](/root/.claude/projects/-workspace/memory/sentinel-6-1-rules.md)).
  - *Use:*
    - If P(N ≤ K_reported) > ~0.9, treat every held figure in that crew as known. This attacks the 12 repeats.
    - If P(N > K_reported) is high and exactly one figure is unexplained after exclusion, report it.
  - *Caveat:* crew-mates hide each other, so misses are correlated and the binomial independence assumption breaks. Calibrate p_t on overlap from logs, or use a beta-binomial.
  - *Cost:* about 6 candidate N values × frames: microseconds.
- **GGIW gamma rate, a recursive version of the same idea.** E[rate] = α/β ≈ N·P_D, so N̂ ≈ (α/β)/P_D. The forgetting factor η sets the memory. Thin the update by the fraction of the crew area inside the footprint, or the rate under-estimates N when part of the crew is out of view. Cost is two additions per frame. It is weaker than the N-mixture form because P_D varies a lot with posture.
- **Ledger-to-figures optimal transport with a learned dustbin.**
  - *What:* replace independent per-candidate P(new) with a joint soft assignment. Rows are the reported men (predicted place, thermal bank), plus a "new" dustbin. Columns are the figures in view, plus an "unseen/elsewhere" dustbin. Sinkhorn normalisation makes it doubly stochastic, so exclusion holds by construction. This is the same object as the Shin-Guibas identity matrix (R64) with an explicit new-person column.
  - *Dustbin score:* learn it from context (gap length, crew size, visibility, count posterior) on simulator logs, mirroring GD3A's adaptive dustbin. That was the single largest ablation gain there.
  - *Cost:* a 6×6 Sinkhorn with about 50 iterations is under 1 ms in numpy. The model is a few KB.
  - *Caveat:* VIC evidence is RGB heads in dense crowds with short gaps, not thermal crews with minutes-long gaps.
- **Group-structure filters** (augmented LRFS; Gning et al.) add the concept "crew label is part of each man's state" and merge/split moves. They carry no measured identity gain and no code (augmented LRFS), or use particle MCMC (Gning). The ledger can store a crew label directly, so these are low priority. Expected cost on 2 CPUs: milliseconds to tens of milliseconds for 5 members with a few hundred particles. That is an estimate, not measured.

### Gaps
- No paper evaluates count-from-rate or N-mixture estimators on groups of 1-5 people with occlusion-correlated misses. Simulator calibration is required.
- The augmented-LRFS full text, its metrics and runtime, and the BP group-tracking paper were not read.
- No VIC paper tests thermal imagery or gaps longer than about 6 s.

## 2. Track-swap detection and repair, and which formulations trade a delayed decision against swap risk

### Takeaway
There are two usable families.
- **"Split then reconnect" boosters** learn, from ground truth, where inside a track the identity changed. That is exactly the hijack failure mode (a), and a simulator can supply unlimited switch labels.
- **Window or global formulations** make delay an explicit knob: near-online re-solving, multi-commodity flow with a "new object" commodity, count-constrained flow, lifted disjoint paths and multi-scan GLMB. The published evidence says a window of about 10 frames recovers much of the gain with mean latency under one frame. Windows longer than about 20 frames can hurt when appearance models drift.

Global solvers that need future frames cannot be used directly, because a report must box the current frame.

### Cited Findings
- **Split and Connect (Wang, Wang, Gu, Hu, Hwang; arXiv 2105.02426, 2021).** This plug-in tracklet booster has two parts:
  - a splitter (stacked temporal dilated convolutions, labels smoothed with adaptive Gaussian kernels) that predicts likely identity-switch positions inside tracklets;
  - a connector (multi-head self-attention tracklet embeddings) that re-joins pieces of the same object.
  
  The abstract claims "large improvements" in IDF1 on MOT17/MOT20 but gives no numbers. Code was not verified. — [arXiv 2105.02426](https://arxiv.org/abs/2105.02426)
- **Same idea in sports.** GTA is a plug-and-play refinement that splits tracklets containing several identities and connects tracklets of the same identity. — [arXiv 2408.13003](https://arxiv.org/abs/2408.13003v2)
- **NOMT (Choi, ICCV 2015).** It re-solves association over a window τ = 10 frames at every frame, and can "fix any association error made in the past".
  - *Latency on MOT:* 0.87 ± 2.04 frames; 77.6% of detections have zero latency.
  - *Speed:* about 10 fps on a 16-core CPU, dominated by optical flow.
  - *Against an online Hungarian baseline:* MOT identity switches 669 → 442, KITTI pedestrian 101 → 47. The baseline also differs in its potentials, so the gain is not due to the window alone.
  
  Source: [ar5iv 1504.02340](https://ar5iv.labs.arxiv.org/html/1504.02340)
- **HybridDAT (Yang, Wu, Jia; arXiv 1703.10764, 2017).** This is an online min-cost multi-commodity flow over a window Δt (latency Δt − 1 frames).
  - *Commodities:* each existing trajectory is one commodity with exactly one unit of flow. A **dummy commodity models newly appearing objects**, with a high start cost (10) and up to 20 units of flow.
  - *Window size:* windows larger than 1 frame cut identity switches and fragmentation. Performance decreased when the window was "unduly large (>20)".
  - *Solver:* column generation took 0.028-0.238 s per frame on PETS S2L1-S2L3.
  - *MOT15:* 358 identity switches against 442 for NOMT.
  
  Source: [ar5iv 1703.10764](https://ar5iv.labs.arxiv.org/html/1703.10764)
- **Multi-commodity network flow (Ben Shitrit, Berclaz, Fleuret, Fua; IEEE TPAMI 36(8):1614-1627, 2014).** It frames tracking of people whose paths cross as multi-commodity flow, with appearance used to prevent identity swaps. It works even when appearance cues are available only at widely spaced times. It was evaluated on APIDIS and world-championship basketball, ISSIA soccer and PETS'09, with better identity preservation than state of the art. Numbers were not retrieved because the PDF fetch failed. — [EPFL record](https://infoscience.epfl.ch/entities/publication/5c51e60f-d205-4f17-95c6-e85087156444/articledetails); [PDF mirror](https://typeset.io/pdf/multi-commodity-network-flow-for-tracking-multiple-people-36f6mlqi3i.pdf)
- **TINF (Dehghan et al., CVPR 2015).** It is described as a multi-commodity flow variant in which each node encodes the probability of each target identity. Details were not verified because the PDF returned 403. — [CVF PDF](https://openaccess.thecvf.com/content_cvpr_2015/papers/Dehghan_Target_Identity_Aware_Network_2015_CVPR_paper.pdf)
- **Tracking-by-Counting (Ren, Wang, Tian, Tang, Chan; IEEE TIP 2021; arXiv 2007.09509).** It is a mixed-integer flow program with **soft** count constraints, an absolute deviation between the detections in a window and the density-map count. It was solved with CPLEX at seconds per frame (2.4-16.3 s, inconsistently reported). The every-third-frame variant ran at about 0.03 s.
  - *Where it helped:* identity switches fell on LHI (63 vs 173 for GOGA; IDF1 64.6 vs 51.9) and UCSD (140 vs 184).
  - *Where it did not:* it was worse on MOT17 (2,945 vs 2,072 for Tracktor) and PETS S2L2 (531 vs 142 for MHT).
  
  Source: [ar5iv 2007.09509](https://ar5iv.labs.arxiv.org/html/2007.09509)
- **CountingMOT.** The follow-up replaces the flow optimisation with an end-to-end network, because building the flow graph was slow. — [arXiv 2212.05861](https://arxiv.org/pdf/2212.05861)
- **Lifted disjoint paths (Hornakova, Henschel, Rosenhahn, Swoboda; ICML 2020, PMLR v119).** Lifted edges reward or penalise long-range "same person" links across gaps. The problem is NP-hard. It is solved by an LP relaxation with cutting planes, and led all three main MOT benchmarks at publication. An approximate message-passing solver scales it to long sequences. That solver's venue (ICCV 2021) is from memory, not verified. — [PMLR](https://proceedings.mlr.press/v119/hornakova20a.html); [approximate solver arXiv 2108.10606](https://www.arxiv.org/pdf/2108.10606)
- **SUSHI (Cetintas, Brasó, Leal-Taixé; CVPR 2023).** A hierarchy of graph neural networks over sub-clips unifies short- and long-term association. Code is public. It is GPU-oriented. — [arXiv 2212.03038](https://arxiv.org/abs/2212.03038); [code](https://github.com/dvl-tum/sushi)
- **NOOUGAT (arXiv 2509.02111, 2025).** The sub-clip size explicitly sets the trade-off between latency and temporal context. A size of 1 gives frame-by-frame tracking. — [arXiv 2509.02111](https://arxiv.org/abs/2509.02111v1)
- **Multi-scan GLMB (Vo & Vo; IEEE TSP 67(19), 2019; FUSION 2018 conference version).** It is an analytic multi-scan labelled-RFS posterior over a window. Finding its significant components is an NP-hard multi-dimensional assignment, implemented by Gibbs sampling. A "GLMB tracker with partial smoothing" also exists. — [arXiv 1805.10038](https://arxiv.org/pdf/1805.10038); [partial smoothing, Sensors 2019](https://mdpi.com/1424-8220/19/20/4419)
- **Already catalogued.** These include:
  - MHT with N-scan pruning (R15-R16);
  - ARC-SORT's deferred one-swap correction over 30 frames (G2);
  - ID-switch detection by unfalsified control (G7);
  - MDP tracker with a learned Lost-state policy (G44);
  - trajectory-PMBM (R13).
  
  See the earlier catalogue's Tables 1-2.

### Inferences
- **A swap detector trained on simulator truth: highest value per effort for failure mode (a).**
  - *Labels:* every frame where the true person behind a track changes.
  - *Features per frame, per track:* position residual from the prediction, box height jump, thermal-embedding distance to the track's running mean, distance to the nearest other figure, overlap with the nearest other figure, and detection score.
  - *Model:* a 3-4-layer dilated 1-D convolution over the last ~32 frames, outputting P(switch at t).
  - *Action when it fires on a reported man's track:* cut the track. The segment after the cut becomes an unreported candidate scored by the ledger. The reported man returns to "lost, last seen at the cut". This stops the hijack-then-repeat chain.
  - *Cost:* about 10⁴-10⁵ multiply-adds per track per frame, tens of microseconds; under 100 KB.
  - *Replay test:* it runs on the existing logs. The replay bound for perfect frame-to-frame identity (62 → 51) caps its value at about 11 on the fresh set.
- **Window re-solving (NOMT/HybridDAT style) for crews.** Keep a window of about 10 frames of the crew's detections and re-solve the joint assignment each frame. For 5 people this is exact by enumeration or Murty k-best, at sub-millisecond cost.
  - *Constraint:* a report must box the current frame. A decision revised after L frames is therefore only actionable if the figure is still in view, so the lag must be bought through the wait rule of Section 4.
- **Multi-commodity flow with a "new" commodity is the exact formal version of the ledger.** Commodities are the reported men plus a dummy "unreported" commodity with a start cost. Constraints are one unit of flow per reported man and sparse appearance evidence where available.
  - *Size:* about 5 commodities × 10-30 frames × ≤10 figures is a small LP.
  - *Cost:* HybridDAT's 0.03-0.24 s per frame suggests running it only when a candidate is held, or every few seconds, rather than every frame. This must be benchmarked against the 500 ms per-frame window shared by 5 decisions ([project rules note](/root/.claude/projects/-workspace/memory/sentinel-6-1-rules.md)).
- **Count constraints.** The crew head-count posterior from Section 1 can enter the window assignment as a soft count penalty, as in Tracking-by-Counting. That published evidence is mixed (fewer switches on two sets, more on two others), so treat it as a feature to test, not a fix.
- **Lifted paths, SUSHI and multi-scan GLMB** are too heavy or GPU-bound for per-frame use. Their main value here is offline: run them on simulator logs as a "what could have been known with hindsight" analysis to size the gap between online and smoothed identity.

### Gaps
- Split and Connect's numbers and code were not retrieved.
- No paper measures swap detection on thermal drone video of crews, or at gaps above about 30 frames.
- No study gives a delay-versus-swap curve beyond about 30 frames for small groups.
- TINF and the multi-commodity paper's numeric results were not retrieved.

## 3. Long-gap re-identification for look-alike people: which cues besides appearance help, and how are they fused with a spatio-temporal prior?

### Takeaway
Three findings carry the most evidence:
1. Fusing a learned spatio-temporal prior with appearance multiplicatively, through logistic smoothing (st-ReID), lifted Market-1501 rank-1 from 91.2% to 98.1%, mainly by vetoing impossible matches.
2. A lost person should be compared using the mean over the whole stored feature bank, with its own threshold (GHOST).
3. The only family designed for look-alike members of one group learns **individual-specific identity online**, using crops from one tracklet as positives and crops from tracklets seen at the same time as negatives (idtracker.ai, TRex).

Role and group context are plausible constraints but have weak or no measured identity gains. Dempster-Shafer identity offers little over calibrated Bayesian probabilities when a simulator supplies calibration data.

### Cited Findings
- **st-ReID (Wang, Lai, Huang, Xie; AAAI 2019, 33:8933-8940).**
  - *Method:* a two-stream model of appearance plus camera/time. A fast Histogram-Parzen estimate gives the spatio-temporal probability, and a "logistic smoothing" joint metric fuses it with appearance similarity.
  - *Results:* rank-1 on Market-1501 rose from 91.2% to 98.1%, and on DukeMTMC-reID from 83.8% to 94.4%.
  - *Code:* GitHub Wanggcong/Spatial-Temporal-Re-identification (licence not checked).
  
  Source: [AAAI](https://ojs.aaai.org/index.php/AAAI/article/view/4921); [arXiv 1812.03282](https://arxiv.org/abs/1812.03282v1)
- **GHOST (Seidenschwarz et al., CVPR 2023).**
  - *Cue analysis:* for highly visible boxes, appearance beats motion for both short- and long-term links. Under low visibility, motion tends to win for long occlusions. With a moving camera, all sequences showed higher correct-association rates for appearance than for motion.
  - *Inactive tracks:* they are compared by the **mean distance over all stored detections** (a "proxy distance") with a separate threshold from active tracks. Inactive tracks are kept for 50 frames, and performance "drops heavily" with zero patience.
  - *Ablation on MOT17 val (IDF1):* basic 72.2, + separate thresholds 72.7, + proxy distance 73.6, + on-the-fly domain adaptation 75.3. Motion weights were 0.4-0.8 depending on the dataset.
  - *Code:* [dvl-tum/GHOST](https://github.com/dvl-tum/GHOST).
  
  Source: [ar5iv 2206.04656](https://ar5iv.labs.arxiv.org/html/2206.04656)
- **idtracker.ai (Romero-Ferrero et al., Nature Methods 2019).** It identifies unmarked look-alike animals in groups of up to 100. Its identity network is trained on "global fragments", stretches where all N animals are visible and separate at once, and it cannot start if no global fragment exists. — [Nature Methods PDF](https://www.nature.com/articles/s41592-018-0295-5.pdf); [bioRxiv](https://www.biorxiv.org/content/10.1101/280735v1.full-text)
- **New idtracker.ai (Torrents, Costa, de Polavieja; eLife reviewed preprint 2025).** Identification is recast as contrastive representation learning.
  - *Pairs:* positive pairs are two images from the same fragment; negative pairs are images from two fragments that coexist in the video. Global fragments are no longer required.
  - *Claims:* more accurate and much faster. Search summaries disagree on how much faster ("up to 440×" vs "up to 700×"), probably because they describe different preprint versions; this is not peer-reviewed.
  
  Source: [eLife reviewed preprint](https://elifesciences.org/reviewed-preprints/107602); [reviews](https://elifesciences.org/reviewed-preprints/107602v1/reviews)
- **TRex (Walter & Couzin, eLife 2021; article CC BY).** A visual-identification network distinguishes unmarked individuals, up to about 100, and is used to **detect and correct tracking mistakes**. It is 2.5-46.7× faster with 2-10× less memory than comparable software, and tracks up to about 256 individuals in real time. Reviewers note it assumes controlled lighting and a stationary camera. — [eLife 64000](https://elifesciences.org/articles/64000); [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC8096434)
- **Roles and groups in aerial video (Shu, Xie, Rothrock, Todorovic, Zhu; CVPR 2015 oral).** Groups, events and per-person roles are inferred jointly from noisy tracklets with a spatio-temporal AND-OR graph, using MCMC and dynamic programming. Example role pairs are deliverer/receiver and guide/tourist. Tracking itself was weak: precision and recall of about 31% and 39%, figures from a secondary summary not verified in the paper. — [arXiv 1505.05957](https://arxiv.org/pdf/1505.05957); [CVF page](https://openaccess.thecvf.com/content_cvpr_2015/html/Shu_Joint_Inference_of_2015_CVPR_paper.html)
- **Evidential (Dempster-Shafer) data association.** A 2012 J. Intelligent & Robotic Systems paper handles target emergence and disappearance by detecting and managing conflict mass that arises because the frame of discernment is not exhaustive. Conflict on the open world then signals a new target. Search snippets attribute it inconsistently (Megherbi et al. vs Dallil, Ouldali and Oussalah), so check the DOI before citing. — [Springer 10.1007/s10846-011-9640-y](https://link.springer.com/article/10.1007/s10846-011-9640-y)
- **Distributed identity management with belief vectors (Hwang, Roy, Balakrishnan, Tomlin; CDC 2004).** — [MIT PDF](https://www.mit.edu/~hamsa/pubs/CDC04_HRBT.pdf)
- **Overview comparing Bayesian, Dempster-Shafer and PCR5 combination for tracking (Blasch, Dezert, Pannetier; SPIE 2013).** — [Zenodo PDF](https://zenodo.org/records/22621/files/OverviewDempsterShafer.pdf)
- **Already catalogued.**
  - Height is a weak cue: 49% among 45 people (M29). Gait degrades at high pitch (M33).
  - Group-context re-ID uses layout graphs and key-person aid (M40-M47).
  - Identity matrices and Fourier or information-form identity beliefs (R64-R72).
  - Place-dependent re-appearance rates and learned exit-to-re-entry densities (M17, M22; M22 is patented).
  
  See the earlier catalogue's Tables 2-3.

### Inferences
- **st-ReID-style gap prior.**
  - *Fit:* from simulator logs, by Histogram-Parzen, fit P(re-appearance displacement, angle relative to the crew centre | gap Δt, last activity, role, crew size) for the *same* man versus a *different* man of the crew.
  - *Fuse:* combine with thermal similarity through a logistic-smoothed product, so that a near-zero spatio-temporal probability vetoes a match.
  - *Use:* a log-likelihood-ratio feature for P(new), or a hard veto. Because the 34 features already include distances and times, the expected gain lies in the **joint, multiplicative** form, not the information content. It is cheap to test in replay.
  - *Cost:* a table lookup.
- **Crew-specific identity learned during the night: the only cue family built for look-alikes.**
  - *Training pairs:* crops from one clean tracklet are positives. Crops from two tracklets that are co-visible in the same frame are guaranteed negatives.
  - *Fit:* a per-crew linear discriminant (LDA or whitening) on the existing thermal embedding, so no CNN training is needed. Then compare a held candidate with each reported man's feature bank using GHOST's mean "proxy" distance and a gap-specific threshold.
  - *Use:* when the discriminant separates crew-mates (cross-validated within the night), it moves held candidates' p away from 0.5. That is the property the 32-48% held-candidate precision lacks.
  - *Cost:* a 64×64 covariance update and solve, under 1 ms, once per new co-visible pair.
  - *Risk:* idtracker.ai and TRex assume static cameras, controlled light and many pixels per animal. At 7-60 px thermal there may be little individual signal.
  - *Offline test:* crew-mate AUC with versus without per-night adaptation, on held-candidate pairs only.
- **Role as a ledger field.** Mark a man as a lookout (stays near the fence gap) or a worker (at the cable tables). A held figure at the lookout spot while the reported lookout is accounted for elsewhere is new. A held figure at a worker's predicted table is probably that worker. This needs a role classifier on track history, which the simulator can label. Role re-identification carries no published identity gain; the only aerial role paper had poor tracking.
- **Negative ("seen and empty") evidence.** Koch's formalism justifies the earlier catalogue's proposal: when a reported man's predicted spot was in view with high calibrated P_D and nothing was detected, down-weight "the held figure elsewhere is not him". The formalism is ready; P_D(range, posture, overlap) must come from logs.
- **Dempster-Shafer.** Its benefit is in combining sources of unknown reliability. With simulator calibration, Bayesian log-odds as in R66 are simpler and at least as good. Low priority.

### Gaps
- No paper reports re-identification accuracy for 7-60 px thermal crops of people after gaps of 5-300 s.
- No paper tests per-session contrastive identity on humans in aerial thermal video.
- The UCLA paper's tracking numbers were not verified at source.
- The st-ReID gain comes from multi-camera transit priors on static cameras. Its size for a single moving camera is unknown.

## 4. Decision theory: report, hold or wait for another look when a miss and a duplicate cost the same

### Takeaway
- **The baseline rules.** With equal costs the Bayes rule is to report iff p = P(new) ≥ 0.5 (R35). Holding is free when p < 0.5.
- **When waiting pays.** For p > 0.5 it pays only if the chance q of another informative look before the person is lost is high enough. With a decisive next look, wait iff q > 2 − 1/p; equivalently, report now iff p ≥ 1/(2 − q). This is my derivation, not a paper's.
- **Which look to take.** Active sequential hypothesis testing (Chernoff, Naghshvar-Javidi) answers this.
- **Solving it offline.** POMDP-IR's "prediction actions" give a model with an explicit report/commit action that can be solved offline into a lookup table.
- **Chow's reject rule** is the static special case. Its optimality needs calibrated posteriors, which held candidates lack.

### Cited Findings
- **Local rule: waiting has a real cost.** A report is judged "in the very frame you boxed", on the main or zoom image of the current decision. Only the first valid report of a person counts, and up to 20 reports are allowed per patrol. A report must therefore box a figure visible in the current frame, so waiting requires the figure to be re-acquired. — [solar_patrol.md](/workspace/swarm/docs/families/solar_patrol.md)
- **Chow (IEEE Trans. Information Theory 16(1):41-46, 1970).** The optimal reject rule assigns the most probable class when the maximum posterior is at least a threshold set by the reject cost, and rejects otherwise. The error rate can be computed from the reject function. Optimality requires the true posteriors. With estimated posteriors, Fumera, Roli and Giacinto showed that class-specific reject thresholds do better. — [record](https://scilit.net/publications/658ce4ef3a82419c5e0f8499ced57d4f)
- **Active sequential hypothesis testing (Naghshvar & Javidi; Annals of Statistics 41(6):2703-2738, 2013).** The decision maker picks among K sensing actions, each with a different observation distribution, and decides when to stop. This generalises Chernoff's sequential design of experiments. The paper gives dynamic-programming lower bounds and two heuristic policies with upper bounds. The companion "Sequentiality and Adaptivity Gains in Active Hypothesis Testing" quantifies the gains from being sequential and adaptive. — [Project Euclid](https://projecteuclid.org/journals/annals-of-statistics/volume-41/issue-6/Active-sequential-hypothesis-testing/10.1214/13-AOS1144.pdf); [arXiv 1203.4626](https://arxiv.org/abs/1203.4626v4); [arXiv 1211.2291](https://www.arxiv.org/abs/1211.2291)
- **POMDP-IR (Spaan, Veiga, Lima; JAAMAS 29(6):1157-1185, 2015).** It adds "prediction actions" that declare a belief about the hidden state and earn reward for a correct prediction, while staying a standard POMDP. It was tested in robot-assisted surveillance. It is equivalent to ρPOMDP, and greedy point-based value iteration exploits its independence structure. — [TU Delft record](https://repository.tudelft.nl/record/uuid:1b6a0295-1193-42e6-b1a9-ef0a44da0668); [Satsangi, Whiteson, Spaan 2018](https://link.springer.com/10.1007/s10514-017-9666-5)
- **Castañón (IEEE CDC 1997), "Approximate dynamic programming for sensor management".** It schedules multi-mode sensor looks to classify many unknown objects by a deadline under resource constraints. The approach is hierarchical, combining stochastic dynamic programming with non-differentiable optimisation, and was demonstrated on 10,000 objects. — [record](https://manuscript.isc.ac/Inventory/49/321253.htm); [follow-up DTIC report](https://apps.dtic.mil/sti/pdfs/ADA453568.pdf)
- **Already catalogued.**
  - Report iff r ≥ 0.5 under GOSPA-type equal costs (R35-R36).
  - The SPRT (R39).
  - Under a stochastic deadline, the optimal threshold falls toward 0.5 as the deadline nears (R40-R41).
  - Whittle-index look scheduling (V16-V18).
  
  See the earlier catalogue's Tables 2 and 4.

### Inferences
- **One-step look-ahead rule (my derivation; it assumes re-acquisition is independent of the hypothesis).**
  - *Setup:* let p = P(new) now; q = P(at least one more informative look at this figure before he is lost or hidden, or the flight ends); p′ = the posterior after that look, with E[p′] = p.
  - *Costs:* report now costs 1 − p; never report costs p; wait costs q·E[min(p′, 1−p′)] + (1−q)·p.
  - *Result:* for p ≥ 0.5, waiting beats reporting iff **q·E[(2p′−1)⁺] > 2p − 1**. For p < 0.5, waiting always weakly beats holding, so keep watching.
  - *Decisive looks* (p′ ∈ {0, 1}): wait iff q > 2 − 1/p, that is report-now threshold τ(q) = 1/(2 − q).
  
  | q (chance of another decisive look) | τ(q), report-now threshold |
  |---|---|
  | 0 | 0.5 |
  | 0.5 | 0.67 |
  | 0.8 | 0.83 |
  
  - *Partially informative looks* need a higher q.
  - *Size of the gain:* at p = 0.6 and q = 0.5, waiting saves 0.1 expected errors per candidate. This matches the Frazier-Yu shape (R40): as the end of the flight or the end of visibility approaches, q → 0 and τ → 0.5.
- **Fitting the rule on simulator logs.**
  - *q:* a small classifier on (posture, running or prone, range, frames since first seen, time left, planned path covers the spot?).
  - *E[(2p′−1)⁺]:* from the empirical evolution of the existing P(new) model between consecutive clean frames, binned by context.
  - *Online:* two table lookups per held candidate, so cost is negligible.
  - *Benefit:* this replaces the single 0.5 threshold with a context-dependent τ(q). By the earlier catalogue's analysis that alone cannot fix coin flips. It does decide **when spending flight time on a further look is worth it**.
- **Choosing the look (Chernoff / Naghshvar-Javidi).** Compare the expected Bayes-risk reduction of:
  - (i) keeping the candidate centred for k more frames, which adds appearance and position evidence;
  - (ii) yawing to the reported man's predicted spot. If he is seen there, the candidate is new, so p′ → 1 when P_D is high. If the spot is empty, negative evidence makes "candidate = him" more likely.
  
  Both expectations can be computed in closed form from simulator-calibrated P_D and the per-man re-appearance prior of Section 3, for microseconds per decision. Action (ii) usually dominates when the predicted spot is reachable within one yaw step, because its outcome is nearly decisive.
- **Offline POMDP-IR policy.**
  - *State:* {new, known} × {candidate visible, hidden} × {reported man at spot, elsewhere}.
  - *Actions:* {watch candidate, look at spot, report, drop}.
  - *Rewards:* +1/−1 for a correct or wrong report, the equal-cost structure.
  - *Solve:* offline on a discretised belief grid into a lookup table; online cost is nil.
  - *Value:* it handles multi-step look sequences that the one-step rule ignores.
- **Several held candidates at once.** Castañón-style Lagrangian relaxation, or the Whittle indices already catalogued (V16), turns the shared camera into per-candidate indices: give the next look to the largest expected risk reduction per second.
- **Chow's rule.** Because held-candidate posteriors are miscalibrated, use thresholds fitted per context bucket, following Fumera et al., not one global threshold.

### Gaps
- No paper treats "report each person exactly once from a moving camera with possible re-acquisition" as a stopping problem. The rule above is the notes' derivation and must be validated in replay and flights.
- Whether re-acquisition probability differs between new and known figures is unknown. If it does, the independence assumption fails and q must be conditioned on the hypothesis.

## 5. Public datasets of small groups tracked with identities in thermal or aerial video

### Takeaway
The earlier conclusion stands: **no public thermal, oblique, low-altitude drone dataset of small crews with persistent identities was found.** The new finds are RGB:
- DroneCrowd: head trajectories, with 3,000 night frames;
- MovingDroneCrowd++: day and night moving-drone video at 3-20 m with persistent head IDs. It is the only public benchmark whose metric is "count each person once";
- the UCLA Aerial Event set: small groups with roles from a drone;
- BU-TIV: a thermal set with MOT annotations, though which scenes contain people was not verified.

The simulator remains the identity training and test source.

### Cited Findings
- **DroneCrowd (Wen et al., CVPR 2021).** 112 clips, 33,600 frames at 1920×1080 and 25 fps, about 20,800 head trajectories and 4.8 M head points. Illumination attributes are cloudy, sunny and night, with 3,000 night frames. The best tracking T-mAP was about 32.5 (STNNet). No licence is stated. It is downloadable from Baidu or Google Drive (challenge version 1.03 GB; full version separate). — [ar5iv 2105.02440](https://ar5iv.labs.arxiv.org/html/2105.02440); [GitHub](https://github.com/VisDrone/DroneCrowd)
- **MovingDroneCrowd++ (Fan et al., arXiv Jan 2026).** 120 clips from 44 scenes, 7,197 frames, 638,718 head boxes and 27,866 trajectories, with an identity per head across each clip. Altitude is about 3-20 m with camera pitch 45-90°. Day and night are balanced, including night markets. Code and data are said to be on GitHub; the licence was not stated in the excerpt read. — [arXiv 2601.12500](https://arxiv.org/html/2601.12500v1)
- **MovingDroneCrowd (2025 predecessor).** It has inflow and outflow labels for counting from fast-moving drones under diverse illumination. — [arXiv 2503.10701](https://arxiv.org/html/2503.10701v2)
- **UCLA Aerial Event dataset (Shu et al., CVPR 2015).**
  - *Footage:* hex-rotor drone over picnic areas; 27 videos of 2-5 min at 1920×1080 and 60 fps, with about 15 actors per video.
  - *Annotations:* groups, events and roles, with frames registered to a panorama.
  - *Caveat:* these figures come from secondary summaries. The arXiv abstract confirms the drone, the scene and that the data were released, but not the counts. Download location and licence were not found.
  
  Source: [arXiv 1505.05957](https://arxiv.org/pdf/1505.05957); [Papers with Code entry](https://paperswithcode.com/dataset/ucla-aerial-event-dataset)
- **BU-TIV (Wu, Fuller, Theriault, Betke; CVPR workshops 2014).** Thermal 16-bit PNG sequences from FLIR SC8000 cameras: seven scenes, more than 60,000 frames, calibration files for multi-view tasks and XML tracking annotations. The site's MOT task text mentions bats. The multi-object evaluation code was marked "coming soon", and the PTB-TIR authors note there is no evaluation code. — [BU-TIV page](https://csr.bu.edu/BU-TIV/BUTIV.html); [CVF page](https://openaccess.thecvf.com/content_cvpr_workshops_2014/W04/html/Wu_A_Thermal_Infrared_2014_CVPR_paper.html)
- **Thermal pedestrian MOT challenge (TP-MOT, PBVS 2025).** It is the same tripod-camera TMOT data already listed in `Drone patrol datasets and papers.md`, so it is not new. A strong thermal baseline reports +15.6 MOTA and +22.5 IDF1 over the dataset baseline, with public code. — [CVF TP-MOT](https://openaccess.thecvf.com/content/CVPR2025W/PBVS/html/Ahmar_Thermal_Pedestrian_Multiple_Object_Tracking_Challenge_TP-MOT_CVPRW_2025_paper.html); [CVPR 2025 entry](https://cvpr.thecvf.com/virtual/2025/35880)
- **Other entries.** PETS'09 is a classic elevated-view set of small crossing groups, used to evaluate identity preservation in the multi-commodity flow paper (licence not checked). — [EPFL record](https://infoscience.epfl.ch/entities/publication/5c51e60f-d205-4f17-95c6-e85087156444/articledetails)
- **Already catalogued.** VT-MOT drone part (thermal 640×512, identities, no licence), MONET, Okutama-Action, Stanford Drone, D-PTUAC, MDMT, TeamTrack, MEVA/MEVID and MATRIX. — see the earlier catalogue's Table 6 and `Drone patrol datasets and papers.md`

### Inferences
- **MovingDroneCrowd++.** It is the best public check that an OT-with-dustbin "count once" matcher works at night from a moving drone. It is RGB and dense-crowd, with heads 3-20 m below, so it can validate the method but not train the thermal identity model.
- **UCLA Aerial Event.** It is the only public set found with small groups and **roles** from a drone. If it can be obtained, use it to sanity-check a role classifier, not identity.
- **Simulator logs.** They should be extended with scripted adversarial crews: look-alike outfits, deliberate crossing, freezing in contact, and split arrivals. Those logs become the training and test set for the swap detector (Section 2), the dustbin matcher (Section 1) and the q/τ wait rule (Section 4).

### Gaps
- Licences of DroneCrowd, MovingDroneCrowd++, UCLA Aerial Event and BU-TIV are not stated or were not found.
- Whether BU-TIV contains annotated pedestrian groups was not verified.
- No thermal drone dataset with persistent person identities through gaps of minutes was found, which confirms the earlier catalogue's conclusion.
