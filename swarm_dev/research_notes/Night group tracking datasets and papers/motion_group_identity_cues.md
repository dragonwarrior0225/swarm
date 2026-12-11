# Motion- and behaviour-based cues for keeping people's identities apart when appearance is nearly useless (low-resolution thermal, look-alike group members): a catalogue of papers, 2000-2026 (state as of December 2026)

Scope: 47 papers and datasets that are new relative to `Drone patrol datasets and papers/reid_datasets_and_methods.md`, `tracking_and_counting.md` and the merged report. I checked them against those files by arXiv id and by title or author. Two papers that were already listed there are not catalogued again. MotionTrack (arXiv 2303.10404) and Portmann et al. ICRA 2014 (ASL-TID) appear below only as supporting evidence and are marked "already listed".

Entry format: title, first author et al., year, venue, link, code and licence, key idea, headline result, CPU feasibility, and "Apply here", rated High, Medium or Low.

Verification levels:
- "[read]": numbers taken from the full text in this session.
- "[abstract]": the abstract or a metadata page was read.
- "[snippet]": known only from search-result text.
- "[ref only]": seen only in another paper's reference list.

Context assumed when judging fit:
- Hovering at 18 m, people at 45-75 m slant range. The depression angle is about 13-22 degrees (my arithmetic).
- People are 15-40 px tall, so roughly 4-12 cm per pixel vertically (my arithmetic, for a 1.75 m person).
- Ground positions are accurate to about 0.5 m.
- Groups of 1-5 enter through one gap, walk to the panel rows, split into roles (cutter, lookout, carrier) and may hide or run.
- The budget is 2 CPU cores and about 100 ms per decision.

## 1. How much do interaction-aware or group-aware motion models reduce ID switches compared with constant velocity?

### Takeaway
Group and social terms cut ID switches by 25-70 % in older global trackers on low-frame-rate or degraded data:
- Town Centre at 2.5 fps: 114 -> 86.
- Town Centre with social grouping: 60 -> 39.
- Simulated data with 50 % outliers: -70 %.

Most of that gain comes from the "group members move together" term and from global (batch) optimisation, not from collision-avoidance forces. On modern benchmarks, learned interaction modules give only modest identity gains (MOT17 val: IDs 293 -> 231 for ArTIST, 402 -> 390 for MotionTrack). As a predictor, constant velocity is as good as or better than single-output neural predictors. Neighbours' histories do not help those predictors.

### Cited Findings

#### 1a. Social-force and group walking models used inside trackers

**Exploiting pedestrian interaction via global optimization and social behaviors** (also titled "Everybody needs somebody: modeling social and grouping behavior on a linear programming multiple people tracker")
- Leal-Taixé, Pons-Moll, Rosenhahn. ICCV Workshops 2011; extended chapter 2012.
- Links: [PDF](https://virtualhumans.mpi-inf.mpg.de/papers/lealPonsmollDagstuhl2011/lealPonsmollDagstuhl2011.pdf), [MPI page](https://ps.is.tuebingen.mpg.de/publications/lealponsiccvw2011). Code: none found. [read]
- Key idea: a social-force term (constant desired speed plus collision avoidance) and a grouping term (group members keep similar velocity) are added as edge costs in a min-cost-flow / linear-programming tracker. The solution is iterated so that the forces use velocities from the previous solution.
- Results, Town Centre at 2.5 fps, no appearance for any method (identity switches):

  | Method | ID switches | Tracking accuracy |
  |---|---|---|
  | Benfold-Reid | 259 | — |
  | Yamaguchi-style Kalman + social + group | 196 | 63.3 |
  | Pellegrini Kalman + social | 183 | 63.4 |
  | Plain LP network flow (Zhang 2008) | 114 | 65.7 |
  | LP + social + group (proposed) | 86 | 67.3 |

- With 50 % outliers on ETH-type ground-truth data, SFM+GR cuts identity switches by 70 % relative to distance-only.
- Grouping is "key" when a member misses two consecutive detections and a swap creates no extreme velocity change.
- Group detection on ground truth: 61 % of groups correct, 26 % partial, 13 % missed, 7 % spurious.
- On PETS2009, where people change direction and groups form and split often, the social terms "do not significantly improve" results, and the predictive social trackers do worse than LP.
- Speed gate: results converge once the maximum allowed speed is 3-5 m/s or more, and stay stable for higher values.
- CPU: yes. A min-cost flow over 2-5 people is microseconds to milliseconds.
- **Apply here: High.** Two lessons. First, use a global or sliding-window assignment instead of greedy predictive association. Second, add a grouping cost: members walking together should keep velocity agreement and must not exchange places without evidence. The authors' own data show the gain is largest when detections are missing or noisy, which is the bunching case.

**Improving multi-target tracking via social grouping**
- Qin, Shelton. CVPR 2012 (DOI 10.1109/CVPR.2012.6247899); extended in IEEE TPAMI 38(10) 2016.
- Links: [PDF](https://rlair.cs.ucr.edu/papers/docs/grouptracking.pdf). Code: none found. [read]
- Key idea: tracklet-to-tracklet linking and tracklet-to-group assignment are solved jointly by Lagrange dual decomposition: Hungarian for links, K-means for groups. A link is penalised when the joined trajectory deviates from its group's mean trajectory.
- Results (ID switches):

  | Dataset | Baseline affinity | Social grouping | Other |
  |---|---|---|---|
  | Town Centre (220 tracks, 3 min) | 60 | 39 (-35 %); MT 76.8 -> 83.2 %; fragments 37 -> 28 | — |
  | CAVIAR | 12 | 6 | 8 (MCMC prediction) |

- In their example the baseline links person 12's last tracklet to person 6's first, and the group term rejects it because person 6 "deviates seriously from the mean trajectory" of the group.
- CPU: yes (Hungarian plus K-means).
- **Apply here: High.** "Does this candidate continuation stay with its group's mean path?" is a direct, cheap penalty when linking a re-appearing tracklet to a group of 3-5 people.

**You'll never walk alone: modeling social behavior for multi-target tracking**
- Pellegrini, Ess, Schindler, Van Gool. ICCV 2009, pp. 261-268, DOI 10.1109/ICCV.2009.5459260.
- Links: [dblp](https://dblp.dagstuhl.de/rec/conf/iccv/PellegriniESG09.html), [abstract](https://mlanthology.org/iccv/2009/pellegrini2009iccv-you). Code: the authors' code was used by Leal-Taixé et al.; no URL found. [abstract]
- Key idea: Linear Trajectory Avoidance (LTA). Each person's next velocity minimises an energy combining desired speed, destination and predicted collision avoidance with others. It is learned from bird's-eye footage and used as the motion model of a tracker.
- Headline: improves tracking, "especially during occlusions" (abstract). In the Town Centre comparison above it gives 183 ID switches, against 114 for plain LP.
- CPU: yes.
- **Apply here: Low-Medium.** Collision avoidance matters little for 3-5 cooperating people. The useful part is the destination term (see section 2).

**Who are you with and where are you going?**
- Yamaguchi, Berg, Ortiz, Berg. CVPR 2011, DOI 10.1109/CVPR.2011.5995468.
- Links: [abstract](https://mlanthology.org/cvpr/2011/yamaguchi2011cvpr-you). Code: none found. [abstract]
- Key idea: an agent-based energy model whose hidden variables are each person's destination and group membership. It targets low-resolution, low-frame-rate video with frames "sometimes every few seconds".
- Headline: improvements are largest when appearance observations are infrequent (abstract). In Leal-Taixé's re-implementation it gives 196 ID switches on Town Centre at 2.5 fps.
- CPU: yes.
- **Apply here: Medium-High.** Infer two hidden variables per track: destination (panel-row slot or the gap) and group id. Use them as priors when observations stop for seconds.

**Improving data association by joint modeling of pedestrian trajectories and groupings**
- Pellegrini, Ess, Van Gool. ECCV 2010. [ref only — cited in the Leal-Taixé chapter](https://virtualhumans.mpi-inf.mpg.de/papers/lealPonsmollDagstuhl2011/lealPonsmollDagstuhl2011.pdf)
- Key idea: joint inference of trajectories and group relations. Not read.
- **Apply here: Medium.** Same idea as Qin and Shelton.

**Vision-based analysis of small groups in pedestrian crowds**
- Ge, Collins, Ruback. IEEE TPAMI (listed as 2011 in the citing paper; printed 2012). [ref only — cited in Qin and Shelton](https://rlair.cs.ucr.edu/papers/docs/grouptracking.pdf)
- Key idea: bottom-up hierarchical clustering of trajectories into small groups using proximity and velocity. Used as the group detector in later trackers.
- **Apply here: Medium.** A ready recipe for "who is with whom" from ground tracks only.

**The walking behaviour of pedestrian social groups and its impact on crowd dynamics**
- Moussaïd, Perozo, Garnier, Helbing, Theraulaz. PLoS ONE 5(4): e10047, 2010.
- Links: [PMC](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC2850937/). [abstract]
- Key idea: about 1,500 natural groups were analysed.
  - At low density, members walk side by side, in a line perpendicular to the walking direction.
  - As density rises, the line bends forward into a V. A press summary reports V for groups of three and U for groups of four.
  - Walking speed falls linearly with group size.
- CPU: n/a (a model, not an algorithm).
- **Apply here: Medium.** Gives a formation prior for "walking from gap to panels". With no crowd, expect abreast or V layouts with stable left-right order, and slower walking for larger groups. Use the formation to predict where an occluded member is.

**Social groups in pedestrian crowds: review of their influence on the dynamics and their modelling**
- arXiv 2107.13293, 2021 (authors not checked). [snippet]
- Links: [arXiv](https://arxiv.org/pdf/2107.13293)
- Headline: the V-shape has since been confirmed in several other field studies (a student union building, a church congress, an underground facility in Japan).
- **Apply here: Low-Medium.** Background and further references on group formation models.

**Tracking social groups within and across cameras**
- Solera, Calderara, Ristani, Tomasi, Cucchiara. IEEE TCSVT. The PDF file name says 2016; the venue is from the file name and the journal style and was not confirmed.
- Links: [PDF](https://users.cs.duke.edu/~tomasi/papers/ristani/ristaniTCAS16.pdf). Dataset: DukeMTMC-Groups. [read]
- Key idea: groups are the atomic tracked entities. A structural-SVM-learned similarity links groups within and across disjoint cameras.
- Results (CLEAR MOT on group-averaged trajectories, groups modelled vs every person treated as a singleton):

  | Sequence | ID switches | MOTA |
  |---|---|---|
  | stu003 (dense) | 31 -> 10 | 59.4 -> 79.2 |
  | eth | 12 -> 9 | 81.9 -> 88.7 |

- Learning the weights gives +15 % F1 over a hand-tuned baseline on DukeMTMC-Groups.
- With a fully automatic pipeline, groups help "only when both the density and the number of groups are consistently high".
- CPU: yes.
- **Apply here: Medium.** Treating the bunch as one entity "group of k", and resolving members only when they separate, is the safe fallback. Gains depend on how often groups actually occur.

**SocialTrack** (UAV small-target tracker with group prior modelling and group motion compensation)
- arXiv 2508.12777, August 2025. [snippet]
- Links: [arXiv](https://arxiv.org/pdf/2508.12777v2)
- Headline: combines detector changes, trajectory filtering, group priors and spatio-temporal prediction for UAV urban-traffic scenes. Its focus is vehicles rather than people.
- CPU: unknown.
- **Apply here: Low.** A recent sign that group priors are being revived for drone tracking. Not read.

#### 1b. Constant velocity compared with learned and interaction-aware predictors

**What the constant velocity model can teach us about pedestrian motion prediction**
- Schöller, Aravantinos, Lay, Knoll. IEEE RA-L 2020 (ICRA 2020), arXiv 1903.07933.
- Links: [arXiv](https://arxiv.org/abs/1903.07933), [code](https://github.com/cschoeller/constant_velocity_pedestrian_motion); licence not checked. [read]
- Key idea: the CVM extrapolates only the last displacement (two time steps). CVM-S adds sampled angular noise.
- Results, ETH/UCY, 3.2 s observed and 4.8 s predicted, average ADE/FDE in metres:

  | Model | ADE | FDE |
  |---|---|---|
  | CVM | 0.39 | 0.83 |
  | RED | 0.44 | 0.91 |
  | SR-LSTM | 0.45 | 0.94 |
  | SoPhie (best of 20) | 0.54 | 1.15 |
  | Social GAN (best of 20) | 0.32 | 0.60 |
  | CVM-S (best of 20) | 0.28 | 0.56 |

- The networks put 68-80 % of their attribution on the last displacement. Removing their history leaves ADE unchanged (FF 0.42 -> 0.41).
- Adding neighbours' histories, or even neighbours' true futures, did not beat no-neighbour models. The authors conclude interactions are "less relevant than commonly believed".
- CPU: trivial.
- **Apply here: High (as a baseline).** Use a short-memory, damped constant velocity in world coordinates. Do not invest in learned social predictors for 1-5 people. Spend the effort on group, destination and state priors instead.

**Human trajectory forecasting in crowds: a deep learning perspective (TrajNet++)**
- Kothari, Kreiss, Alahi. IEEE T-ITS 2021 (DOI 10.1109/TITS.2021.3069362), arXiv 2007.03639.
- Links: [arXiv](https://arxiv.org/abs/2007.03639v3). TrajNet++ code is public (not checked here). [abstract]
- Key idea: an interaction-centric benchmark with collision-based "social acceptability" metrics. It argues that learned interaction models beat handcrafted ones on interaction-heavy scenes.
- Headline: the proposed method beats competitive baselines on real and synthetic TrajNet++ (abstract only).
- CPU: small LSTMs; feasible but unnecessary.
- **Apply here: Low.** A counterweight to Schöller: interaction helps where interactions dominate (dense crowds), which is not this scene.

**Probabilistic tracklet scoring and inpainting for multiple object tracking (ArTIST)**
- Saleh, Aliakbarian, Rezatofighi, Salzmann, Gould. CVPR 2021, arXiv 2012.02337 (earlier version arXiv 2004.07482).
- Links: [arXiv](https://ar5iv.labs.arxiv.org/html/2012.02337), [CVF](https://openaccess.thecvf.com/content/CVPR2021/papers/Saleh_Probabilistic_Tracklet_Scoring_and_Inpainting_for_Multiple_Object_Tracking_CVPR_2021_paper.pdf). Code: stated public, URL not checked. [read]
- Key idea: an autoregressive model over discretised box velocities (K = 1,024 clusters per component), with a 256-D interaction input. It scores how natural a tracklet continuation is, and fills gaps by sampling 50 candidate paths. Tracks end after 30 unobserved frames.
- Results, MOT17 val ablations:

  | Comparison | IDF1 | ID switches |
  |---|---|---|
  | Isolated -> with interaction | 62.0 -> 66.5 | 293 -> 231 |
  | No inpainting -> inpainting | 60.7 -> 66.5 | 292 -> 231 |
  | No motion / Kalman / ArTIST motion | 60.7 / 61.9 / 66.5 | 614 / 247 / 231 |

- CPU: an RNN per tracklet with 50 samples is probably affordable for 5 tracks, but not verified.
- **Apply here: Medium.** The transferable part is "score a candidate link by the likelihood of the motion that fills the gap" (inpaint, then score). A hand-made likelihood (speed and turn priors plus destination) does the same on CPU.

**AM-SORT: adaptable motion predictor with historical trajectory embedding for MOT**
- arXiv 2401.13950, 2024. [snippet]
- Links: [arXiv](https://arxiv.org/html/2401.13950v1)
- Key idea: replaces the Kalman filter in a SORT-type tracker with a learned transformer predictor, for non-linear motion under occlusion.
- CPU: small transformer; feasible but untested.
- **Apply here: Low.** Learned non-linear predictors target dance and sports motion, not purposeful walking.

Supporting evidence, MotionTrack (Qin et al., CVPR 2023, arXiv 2303.10404), **already listed** in `tracking_and_counting.md` as a table entry. Ablation figures read from the [PDF](https://arxiv.org/pdf/2303.10404) [read]:
- MOT17 val with the Interaction Module then the Refind Module: ID switches 402 -> 390 -> 378; IDF1 82.6 -> 83.0 -> 83.7.
- Raising the lost-track limit from 30 to 120 frames:
  - their motion-based re-find: IDF1 +0.7;
  - IoU-based re-find: IDF1 -0.8;
  - ReID-based re-find: IDF1 -6.8, MOTA -9.5.
- The Refind Module takes the last 30 positions of each lost track, scores (lost track, detection) pairs with small convolutions and an MLP, and corrects the gap path linearly with the observed error.

### Inferences
- Measured gains split into two regimes:
  - Classic global trackers at low frame rate and degraded detections: -25 % to -70 % ID switches from group and social terms.
  - Modern learned trackers on MOT17: -3 % (MotionTrack) to -21 % (ArTIST) ID switches.
- The bunching and occlusion failure here is the first regime: few people, missing detections, no useful appearance.
- Two parts of these models are worth taking:
  1. A grouping term: members keep a common velocity and their relative order, and a link is penalised if it leaves the group's mean path.
  2. Global or sliding-window association instead of greedy frame-by-frame matching. Greedy predictive social trackers had more ID switches (183 and 196) than plain LP (114) on the same detections.
- Collision-avoidance forces and learned social predictors add little for 3-5 cooperating people (Schöller; Leal-Taixé's PETS result).
- The MotionTrack ablation suggests that appearance-driven re-linking gets worse as the allowed gap grows, while motion-driven re-linking gets slightly better. This is consistent with the earlier project finding that thermal appearance gave no gain.
- Formation priors (side by side, V, U) are useful only while the group walks. After the split into roles, a per-person destination or state prior (sections 2 and 3) replaces them.

### Gaps
- No paper evaluates group or social motion terms on thermal, aerial or drone footage of small groups. All numbers come from fixed RGB cameras (Town Centre, CAVIAR, PETS, ETH, MOT17).
- The Pellegrini 2010, Ge 2012 and TrajNet++ results were not read; there are no numbers for them here.
- No paper gives ID-switch counts separately for "group of 3-5 bunches and re-separates", which is the exact failure here.
- MambaTrack (state-space learned motion model, ACM MM 2024) turned up in search, but its arXiv id was not verified, so it is not catalogued.

## 2. What are the best cheap ways to link tracklets across gaps of 5-60 s when appearance is weak?

### Takeaway
The cheap and well-supported recipe is a tracklet graph solved globally (Hungarian or min-cost flow over a sliding window). Edge costs come from three things:
- reachability and a higher-order (constant-velocity or "stays put") motion fit;
- learned scene priors: where people go, where they stop, how long they are out of view;
- group coherence.

Learned behavioural patterns and destination priors are what make long-gap links consistent (Maksai; Yang and Nevatia; Luber; Madrigal). Camera-network methods model "left view here, re-entered there after Δt" as a learned space-time density, which maps directly onto "left the camera footprint and came back" (Javed).

### Cited Findings

#### 2a. Destination- and scene-aware motion priors

**Globally consistent multi-people tracking using motion patterns**
- Maksai, Wang, Fleuret, Fua. ICCV 2017, arXiv 1612.00604. The venue is from my own knowledge; the arXiv page lists none.
- Links: [arXiv](https://arxiv.org/abs/1612.00604). Code: none listed. [abstract]
- Key idea: infer behavioural patterns (typical paths through the scene) from ground truth, or without supervision, and use them to impose global consistency when linking tracklets. This replaces local smoothness constraints.
- Headline: improves several existing trackers; the unsupervised variant gives similar gains (abstract; numbers not read).
- CPU: pattern fitting is offline; linking cost is cheap.
- **Apply here: High.** The site has a fixed set of paths: gap -> row k -> panel slot -> gap. Fit them from logged flights and score each candidate link by how well the joined trajectory follows one pattern.

**Multi-target tracking by online learning of non-linear motion patterns and robust appearance models**
- Yang, Nevatia. CVPR 2012, pp. 1918-1925, DOI 10.1109/CVPR.2012.6247892.
- Links: [abstract](https://mlanthology.org/cvpr/2012/yang2012cvpr-multi), [PDF](https://projet.liris.cnrs.fr/imagine/pub/proceedings/CVPR2012/data/papers/257_O2C-03.pdf). [abstract]
- Key idea: build a non-linear motion map online from confident tracklets, so that a gap between two tracklets is explained by a path someone else has already walked. Also uses online-learned moving groups and tracklet completion for tracks that do not reach entry or exit points.
- Headline: improves on three public datasets (abstract).
- CPU: yes.
- **Apply here: High.** Crews in one flight reuse the same corridors. "Someone already walked from here to there" is a strong gap-filling prior, needs no appearance, and can be learned within a single flight.

**Place-dependent people tracking**
- Luber, Tipaldi, Arras. ISRR 2009, in Robotics Research, STAR vol. 70 (2011). One listing labels it IJRR; the venue is inconsistent across sources.
- Links: [DOI via Unpaywall](https://unpaywall.org/10.1007%2F978-3-642-19457-3_33). [abstract]
- Key idea: learn a non-homogeneous spatial Poisson process of human activity events (appear, disappear, occlusion, motion) on a map. Use it to set hypothesis probabilities in a multi-hypothesis tracker, and for place-dependent motion prediction.
- Headline: refined hypothesis probabilities and better place-dependent predictions (abstract).
- CPU: yes.
- **Apply here: High.** Learn, from logs, the rates of "a person vanishes here" (behind panel rows, lying flat, crouching) and "a person re-appears here". A disappearance at a panel then implies "still there, hidden", not "left".

**Motion priors based on goals hierarchies in pedestrian tracking applications** and precursors
- Madrigal, Hayet. Machine Vision and Applications 28(3-4): 341-359, 2017.
- Precursors:
  - "Goal-oriented visual tracking of pedestrians with motion priors in semi-crowded scenes" (ICRA 2015);
  - "Intention-aware multiple pedestrian tracking" (ICPR 2014);
  - "Evaluation of multiple motion models for multiple pedestrian visual tracking" (AVSS 2013).
- Links: [DOI](https://unpaywall.org/10.1007%2Fs00138-017-0832-8), [dblp](https://dblp.uni-trier.de/rec/journals/mva/MadrigalH17.html). [abstract]
- Key idea: learn "goals" (places where people leave the scene or change direction) and one motion-prior map per goal, in a coarse-to-fine hierarchy. Run them as competing models in an IMM particle filter, so that tracking and goal estimation happen together.
- The ICPR 2014 version uses four competing modes: going straight, finding one's way, walking around, and standing still.
- Headline: no numbers read.
- CPU: an IMM particle filter for 5 people is affordable (my estimate).
- **Apply here: High.** Goals here are the gap and each panel-row slot. The posterior over goals is also an identity cue: a re-appearing person whose heading points at row 3 more likely belongs to the track whose goal was row 3.

#### 2b. Global tracklet linking with motion only

**Multi-target tracking by Lagrangian relaxation to min-cost network flow**
- Butt, Collins. CVPR 2013, pp. 1846-1853.
- Links: [CVF](https://openaccess.thecvf.com/content_cvpr_2013/html/Butt_Multi-target_Tracking_by_2013_CVPR_paper.html). [abstract]
- Key idea: min-cost flow cannot express constant-velocity (three-frame) smoothness. Lagrangian relaxation turns the problem into a series of min-cost-flow problems that keep a higher-order motion term.
- Headline: beats standard network flow and earlier higher-order methods (abstract).
- CPU: yes, for small graphs.
- **Apply here: Medium.** Shows how to keep a velocity-consistency term inside a global linker. With 5 people and a handful of tracklets, brute-force enumeration over permutations is simpler.

**Tracklet association by online target-specific metric learning and coherent dynamics estimation**
- Wang, Wang, Chan, Wang. IEEE TPAMI 2017 (in press 2016), arXiv 1511.06654.
- Links: [arXiv](https://arxiv.org/abs/1511.06654). [abstract]
- Key idea: network-flow tracklet association using an appearance cue plus "coherent dynamics" estimated online, with cue weights learned to handle occlusion and interactions.
- Headline: beats state-of-the-art trackers on public datasets (abstract).
- CPU: the motion part, yes.
- **Apply here: Medium.** Coherent motion of co-moving people is the motion analogue of the grouping term in section 1.

**Tracking interacting objects using intertwined flows**
- Wang, Türetken, Fleuret, Fua. IEEE TPAMI 38(11), 2016. Precursor: "Tracking interacting objects optimally using integer programming", ECCV 2014.
- Links: [PDF](https://fleuret.org/papers/wang-et-al-tpami2016.pdf), [EPFL](https://infoscience.epfl.ch/record/210040?ln=en). [abstract]
- Key idea: a network-flow mixed-integer program with intertwined flows for "container" and "containee" objects. Objects may appear or vanish only where a container is, so invisible objects are inferred from the objects that hold them.
- Demonstrated on people carrying and dropping bags, cars and pedestrians, and ball passing. Tracklet-based version runs in real time.
- CPU: yes, for small graphs.
- **Apply here: Medium.** Carried items and hiding are the same constraint: a hidden or lying person can "vanish" only at a feasible hiding place. Cable bundles appearing at a panel tie that panel to a specific worker track.

**Tracking across multiple cameras with disjoint views**
- Javed, Rasheed, Shafique, Shah. ICCV 2003; patent US 7,450,735 (2008).
- Links: [patent](https://patents.google.com/patent/US7450735), [UCF STARS](https://stars.library.ucf.edu/scopus2000/2082). [abstract]
- Key idea: learn by kernel density estimation the joint density of exit location, entry location, velocity and transition time between non-overlapping views. Combine it with an appearance likelihood in a MAP linker. No calibration or site model is needed.
- CPU: yes.
- **Apply here: High.** Treat "out of the camera footprint" as a blind region. From logs, learn p(re-entry position, Δt | exit position, exit velocity, role). The weak appearance term can simply be dropped.

**Multiple object tracking using k-shortest paths optimization**
- Berclaz, Fleuret, Türetken, Fua. IEEE TPAMI 2011. [ref only — cited in Qin and Shelton](https://rlair.cs.ucr.edu/papers/docs/grouptracking.pdf)
- Key idea: global tracking on a discretised ground occupancy grid via k-shortest paths.
- **Apply here: Low-Medium.** The ground-grid formulation fits world positions, but it needs an occupancy map per frame.

**Robust object tracking by hierarchical association of detection responses**
- Huang, Wu, Nevatia. ECCV 2008. [ref only — cited in Qin and Shelton](https://rlair.cs.ucr.edu/papers/docs/grouptracking.pdf)
- Key idea: a three-level hierarchy:
  1. conservative low-level tracklets;
  2. Hungarian linking of tracklets;
  3. high-level scene-knowledge refinement (entry and exit zones, occluders).
- **Apply here: Medium.** The standard skeleton for "conservative tracklets first, link later".

### Inferences
- A concrete linker that fits the budget:
  1. Keep tracklets short and conservative: break them at every bunch, cross or exit event.
  2. When people separate or re-enter, solve the assignment between ending and starting tracklets by Hungarian matching. Alternatively, enumerate all permutations for ≤5 people (at most 120) over a window of 30-120 s.
  3. Edge cost = −log of the product of:
     - a reachability/speed term (gate at 1.5-2 m/s walking, 5-6 m/s running);
     - a motion-fit term: velocity continuity for walkers, "stays put" for stationary people (section 3);
     - a destination or path-pattern likelihood (Maksai, Madrigal, Yang-Nevatia);
     - a place-dependent disappearance and re-appearance likelihood (Luber, Javed);
     - a group-mean-path term (Qin-Shelton).
- These terms are all CPU-cheap. All but the motion term can be learned offline from the logged flights, with no new labels: the simulator supplies true identities.
- The Leal-Taixé result that a generous speed gate (≥3-5 m/s) does no harm under global optimisation suggests the gate should be loose and the priors should do the discrimination.

### Gaps
- No paper reports linking accuracy as a function of gap length in the 5-60 s range for people. Most stop at about 1-4 s (30-120 frames).
- The Maksai, Yang-Nevatia, Luber and Madrigal papers were read at abstract level only; their gains were not extracted.

## 3. Do stop-and-go / IMM models help when people stop at work locations and later move on?

### Takeaway
For current-position accuracy at high frame rate and low noise, IMMs give "no significant performance gain" over constant velocity (Schneider and Gavrila). They help in prediction: up to 30 cm less lateral error at 1.9 s ahead during manoeuvres, and context-driven switching (stop at the kerb) beats plain switching dynamics. For identity across long stops and occlusions, the value of a stop mode is mainly in what the filter predicts during the gap: zero drift and small covariance. That is an inference from the cited sojourn-time and goal-IMM work, not a published ID-switch result.

### Cited Findings

**Pedestrian path prediction with recursive Bayesian filters: a comparative study**
- Schneider, Gavrila. GCPR 2013, LNCS, pp. 174-183, DOI 10.1007/978-3-642-40602-7_18.
- Links: [manuscript](https://pure.uva.nl/ws/files/29423833/157078_gcpr13.pdf). Dataset made public. [read]
- Key idea: compares EKF with constant velocity (CV), constant acceleration (CA) and constant turn (CT) against IMM(CV,CA) and IMM(CV,CT*), on stereo pedestrian data covering crossing, stopping, bending in and starting.
- Results:
  - Current-position estimation: "no significant performance gain" of IMMs over CV, attributed to the high sampling rate and low measurement error.
  - Prediction 1.9 s ahead: IMM(CV,CT*) improves lateral position by up to 30 cm during manoeuvres. CT alone is up to 36 cm better than CV while turning. IMM(CV,CA) does not beat CV, and CA predictions were "far off".
  - Learned mean sojourn times: straight walking 6.66 s, manoeuvre 1.67 s, turning 2.50 s.
- CPU: trivial.
- **Apply here: Medium.** Do not expect IMM to fix per-frame association. Use measured sojourn times (here: minutes at a panel, seconds of walking) to set the mode-transition matrix.

**Context-based pedestrian path prediction**
- Kooij, Schneider, Flohr, Gavrila. ECCV 2014, LNCS 8694, pp. 618-633, DOI 10.1007/978-3-319-10599-4_40.
- Links: [project page](https://jkooij.github.io/publications/2014_pathprediction), [TU Delft](https://repository.tudelft.nl/record/uuid:04d01200-f369-4f5d-b8c4-123a183f0e67). [abstract]
- Key idea: a switching linear dynamical system (walk and stop modes) with latent context on top: awareness from head orientation, criticality, and distance to the kerb. Context drives the stop/go switch.
- Headline: more accurate than plain SLDS at a 1 s horizon, and slightly better than a heavier state-of-the-art method (abstract).
- CPU: yes.
- **Apply here: Medium-High.** The context variable here is "distance to the nearest panel slot or to the gap". A person arriving at a panel is likely to stop. A person leaving with a load is likely heading to the gap.

**Madrigal and Hayet goal-IMM series** (MVA 2017, ICRA 2015, ICPR 2014, AVSS 2013; see section 2)
- [abstract](https://projet.liris.cnrs.fr/imagine/pub/proceedings/ICPR-2014/data/5209e122.pdf)
- An explicit "standing still" mode competes with "going straight", "finding one's way" and "walking around" in an IMM particle filter. Later versions condition the modes on learned goals.
- **Apply here: High.** This is the stop-and-go design closest to the scenario.

**An RNN-based IMM filter surrogate**
- Becker, Hug, Hübner, Arens (Fraunhofer IOSB). arXiv 1902.01739, 2019. Authors from my own knowledge; the affiliation comes from the arXiv page header.
- Links: [arXiv](https://ar5iv.labs.arxiv.org/html/1902.01739). [snippet]
- Key idea: an RNN trained to imitate or replace an IMM for manoeuvring targets. It cites Schneider and Gavrila as the IMM pedestrian reference.
- CPU: small RNN; feasible.
- **Apply here: Low.** A hand-built 2-3 mode IMM is more transparent and enough.

**Pedestrian models for autonomous driving Part II: high-level models of human behavior**
- Camara et al. IEEE T-ITS 2021, arXiv 2003.11959. First author from my own knowledge.
- Links: [arXiv](https://arxiv.org/pdf/2003.11959). [snippet]
- Survey of pedestrian intention, goal and game-theoretic models. Covers the IMM and EKF short-horizon studies above.
- **Apply here: Low-Medium.** Further reading on intent and goal models.

### Inferences
- The failure mode at stops is not position accuracy. It is what the tracker does during the gap.
  - A CV filter carries the last walking velocity into a stopped person, so the predicted position drifts metres away within seconds and the covariance blows up.
  - The re-appearing person then fits the wrong neighbour, or no one.
- A 3-mode IMM avoids this cheaply:
  - stationary or working: v = 0, small process noise;
  - walking: CV with damped velocity;
  - running or fleeing: CV with large process noise.
  - Transition rates should come from logged sojourn times; per Schneider and Gavrila, published walking segments are about 7 s.
- The posterior mode probability is a behaviour cue for identity. A tracklet that ended in the stationary mode at panel P should be linked preferentially to a detection near P. A tracklet that ended in walking mode toward the gap should be linked near the gap.
- Lying flat or hiding should be its own "stationary, unobservable" mode with a long time-out. This mirrors Luber's place-dependent occlusion probabilities.

### Gaps
- No paper found reports ID switches with and without a stop mode. The evidence is about prediction error (Schneider and Gavrila, Kooij), or is at abstract level (Madrigal).
- None of the IMM studies cover stops lasting minutes. Published sojourn times are seconds.

## 4. Are gait, size or thermal-intensity cues usable at 15-40 px height, and how discriminative are they?

### Takeaway
At low resolution with a side view, height plus stride identifies a person among about 45 only about half the time (49 %, against 21 % for stride alone). For 2-5 candidates that is a weak but real tie-breaker. Height accuracy was about 3.5 cm, but that was with far more pixels per person than here. Gait works very well on close-range night-infrared side views (CASIA-C, 98.7-99.5 %). It collapses as the camera looks down: up to 60 % worse from low to high pitch on drone data. Within-group thermal-intensity signatures have no published low-resolution evidence. Treat all three as weak, slowly accumulated tie-breakers, behind motion and role cues.

### Cited Findings

#### 4a. Height, stride and cadence (soft biometrics from low-resolution video)

**Person identification using automatic height and stride estimation**
- BenAbdelkader, Cutler, Davis. ICPR 2002, pp. 377-380.
- Links: [Microsoft Research](https://www.microsoft.com/en-us/research/?p=812581). [abstract]
- Key idea: estimate stature and stride from calibrated monocular low-resolution video.
- Headline:
  - 45 people × 4 samples: 49 % correct identification using height and stride, 21 % with stride only.
  - Height accurate to about 3.5 cm.
  - Robust to lighting, clothing and tracking errors.
- CPU: trivial.
- **Apply here: Medium.** Accumulate a per-track height estimate (top of the hot blob to the ground point, from known geometry) over standing frames only, and use it as a tie-breaker between 2-5 candidates.
  - Caveat (my arithmetic): at 4-12 cm per pixel and ±0.5 m ground error, single-frame height noise is about 1-2 px, i.e. 5-20 cm. That is comparable to typical differences between adults, so only means over many frames help.

**View-invariant estimation of height and stride for gait recognition**
- BenAbdelkader, Cutler, Davis. ECCV 2002 (Biometric Authentication workshop).
- Links: [abstract](https://mlanthology.org/eccv/2002/benabdelkader2002eccv-view). [abstract]
- Headline: 47 % identification for 41 people fronto-parallel and 65 % for 17 people non-fronto-parallel, against 18 % and 51 % with stride and cadence only.
- **Apply here: Medium.** Same use as above. The oblique view is not fatal.

**Stride and cadence as a biometric in automatic person identification and verification**
- BenAbdelkader, Cutler, Davis. IEEE FG 2002.
- Links: [Microsoft Research](https://www.microsoft.com/en-us/research/?p=812575). [abstract]
- Headline: verification EER 11 %, identification 40 % for 17 people.
- CPU: trivial, but needs a frame rate high enough to resolve the step cycle (about 2 steps per second).
- **Apply here: Low.** With thermal at 15-40 px and possible low frame rates, stride and cadence are unlikely to be measurable reliably. A carried load changes both.

#### 4b. Gait from aerial or drone views and in night infrared

**Gait recognition with drones: a benchmark (DroneGait)**
- Li et al. IEEE Transactions on Multimedia 26: 3530-3540, 2024, DOI 10.1109/TMM.2023.3312931.
- Links: [AMiner](https://www.aminer.org/pub/6579291f939a5f4082f55e9f/gait-recognition-with-drones-a-benchmark). [abstract]
- Key idea: 22k sequences, 96 subjects, vertical view angles from about 0° to 80°. Proposes "Vertical Distillation" for high views.
- CPU: silhouette CNNs (GaitSet / GaitBase class); feasible but needs clean silhouettes.
- **Apply here: Low.** The views and resolutions are much richer than 15-40 px thermal.

**CVVNet: a cross-vertical-view network for gait recognition**
- arXiv 2505.01837, 2025.
- Links: [arXiv](https://arxiv.org/abs/2505.01837). [snippet]
- Headline on DroneGait:
  - Same view, low pitch: 99.6 / 99.7 / 99.9 % (normal / bag / coat).
  - Low-to-high cross-view: 34.3 / 36.0 / 36.7 %.
  - Mid-to-high: 55.3 / 55.5 / 58.6 %.
  - Authors report "up to 60 % accuracy degradation" from low to high vertical view.
- **Apply here: Low.** Gait identity is fragile as soon as viewing pitch changes, and the drone's relative pitch to each person changes all the time.

**Person recognition in aerial surveillance: a decade survey**
- Nguyen, Liu, Fookes, Sridharan, Liu, Ross. arXiv 2511.17674, November 2025, accepted at IEEE T-BIOM.
- Links: [arXiv](https://arxiv.org/abs/2511.17674). [abstract]
- More than 150 papers on aerial detection, identification and re-identification, with dataset lists. The gait sections were not read.
- **Apply here: Low-Medium.** The reference list to mine for aerial gait and soft biometrics.

**CASIA Gait Database C** (infrared, night)
- Tan et al. ICPR 2006 "Efficient night gait recognition based on template matching" (citation from memory).
- Links: [NIST BDBC record](https://tsapps.nist.gov/bdbc/Search/Details/574); details from the [survey arXiv 1903.10744](https://arxiv.org/pdf/1903.10744) and [survey arXiv 2201.03323](https://arxiv.org/pdf/2201.03323). [snippet]
- Content: 153 subjects, recorded at night with a thermal camera, normal / slow / fast walking and with a bag. Single side view. Silhouettes on request via a form.
- **Apply here: Low.** Proves thermal night gait is discriminative close up and side-on. It is not evidence for 15-40 px oblique views. Do not download (access form).

**Fisher motion descriptor for multiview gait recognition**
- Castro et al. arXiv 1601.06931. First author from my own knowledge.
- Links: [arXiv](https://arxiv.org/pdf/1601.06931). [snippet]
- Headline: 98.7 % on all 153 CASIA-C subjects in one scenario. The person detector "showed a poor performance on the infrared images", so background segmentation was used instead.
- **Apply here: Low.**

**TIRNGaitNet** (thermal infrared night gait, similarity CNN)
- Manssor et al. (venue not verified). [snippet via search](https://arxiv.org/pdf/2201.03323)
- Headline: 99.5 % on CASIA-C (normal walking) and 97.0 % on the DHU night set.
- **Apply here: Low.** Same caveats as CASIA-C.

**UAV-Gait50**
- Mendeley Data, dataset only, listing dated March 2026.
- Links: [Mendeley](https://data.mendeley.com/datasets/rkkc7d4pdk). [snippet]
- Content: drone silhouettes of 50 people from 3-10 m altitude, with clothing variation.
- **Apply here: Low.** Far closer than 45-75 m. Not peer-reviewed.

#### 4c. Thermal-signature cues
- No paper was found that measures how well within-frame relative thermal intensity tells apart members of a small group at low resolution.
- The thermal-only re-ID results found are cross-modal, or at higher resolution. One recent benchmark reports RGB->TIR Rank-1 of only 11.24 %, against 34.00 % for RGB->NIR [snippet; source not pinned, from search summary over arXiv 2503.10931](https://export.arxiv.org/pdf/2503.10931).

**Pedestrian detection and tracking from low-resolution unmanned aerial vehicle thermal imagery**
- Ma et al. Sensors 16(4): 446, 2016.
- Links: [MDPI](https://www2.mdpi.com/1424-8220/16/4/446), [PMC](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC4850960/). [snippet; title only]
- **Apply here: Low-Medium.** Not read. The closest match in sensor and geometry; worth reading for the tracking cues it uses.
- The ICRA 2014 aerial thermal people tracking paper (Portmann et al.) is **already listed** in earlier notes.

### Inferences
- **Body height**: the only geometric soft biometric likely to survive 15-40 px.
  - Use it only from standing, upright, unoccluded frames (exclude crouching cutters and lying people).
  - Estimate it as a running median per tracklet, with its own standard error.
  - Use it as a likelihood ratio only when two candidate tracks differ by more than about 2 standard errors.
  - Expected value: a tie-breaker for perhaps a minority of pairs, not a primary cue. This is an estimate scaled down from BenAbdelkader's 49 % for 45 people, which had higher resolution.
- **Gait or stride**: not recommended. View-pitch sensitivity (CVVNet) and pixel counts make it unreliable here.
- **Thermal intensity**: the earlier finding that thermal-crop embeddings gave no gain, plus the absence of literature, argue against more work on this. A cheap check is still possible on logs: is each person's mean apparent brightness, ranked within the same frame (same auto-gain), stable over time, and how often do two members of the same crew swap rank? If swaps are rare, the rank is usable as a pairwise tie-breaker.

### Gaps
- No study was found that measures height-estimation accuracy, or the identification value of height, from an oblique drone thermal view at 45-75 m.
- No study was found on stability of per-person thermal brightness within a group, or how it varies with exertion, clothing and auto-gain.
- DroneGait's own baseline numbers were not read; only the follow-up CVVNet numbers are available.

## 5. How is the relative arrangement of group members used to resolve identities after occlusion?

### Takeaway
Group re-ID represents a group as a graph of members and their spatial layout, and matches individuals jointly as a bipartite or permutation problem inside the group. On RGB benchmarks it reaches about 95 % Rank-1 (HMGL: 95.3 on CSG, 93.9 on RoadGroup). The ideas that carry over to thermal are appearance-free:
- the group as context (Zheng 2009);
- K-nearest-neighbour layout graphs (GCGNN);
- anchoring on the most reliably identified "key persons" plus temporal order (Chen 2018).

Robustness to members leaving and joining is the acknowledged weak point.

### Cited Findings

**Associating groups of people**
- Zheng, Gong, Xiang. BMVC 2009, DOI 10.5244/C.23.23; also a chapter in the Springer book "Person Re-Identification" (2014).
- Links: [PDF](https://bmva-archive.org.uk/bmvc/2009/Papers/Paper167/Paper167.pdf). [abstract]
- Key idea: use the group a person walks with as visual context for matching that person. Group descriptors are less affected by occlusion. Composition changes and varying aspect ratios are the new difficulties.
- Headline: group context "notably improves" individual matching for any base re-ID method (i-LIDS MCTS airport data).
- CPU: yes (hand-crafted features).
- **Apply here: Medium.** The group itself (size, centroid path, member count) is a context feature for linking individuals.

**Group re-identification via unsupervised transfer of sparse features encoding**
- Lisanti, Martinel, Del Bimbo, Foresti. ICCV 2017, arXiv 1707.09173.
- Links: [arXiv](https://arxiv.org/pdf/1707.09173). [snippet]
- **Apply here: Low.** Appearance-based.

**Learning multi-attention context graph for group-based re-identification (MACG)**
- Yan, Qin, Ni, Chen, Liu, Zhu, Zheng, Yang, Shao. IEEE TPAMI (DOI 10.1109/TPAMI.2020.3032542), arXiv 2104.14236.
- Links: [arXiv](https://arxiv.org/abs/2104.14236), [code](https://github.com/daodaofr/group_reid); licence not checked. [abstract]
- Key idea: group members are graph nodes. Multi-level attention models intra- and inter-group context, and the node features serve "group-aware person re-ID". Introduces a group re-ID dataset of more than 3.8K images and 1.5K groups.
- CPU: GNN over 5 nodes is cheap; the CNN features are not.
- **Apply here: Low-Medium.** Swap appearance node features for motion and role features: speed, mode, height, goal.

**Hierarchical multi-graphs learning for robust group re-identification (HMGL)**
- Liu, Liu, Xu, Zhang, Ge, Weng. arXiv 2412.18766, December 2024.
- Links: [arXiv](https://arxiv.org/html/2412.18766v1). Code: none linked. [read, HTML]
- Key idea: separate appearance, occlusion, foreground and implicit graphs (layout from box overlap and visible keypoints). Matching at three levels: individual (bipartite), local (spectral sub-groups) and global.
- Results (Rank-1 / mAP):

  | Method | CSG | RoadGroup |
  |---|---|---|
  | HMGL | 95.3 / 94.4 | 93.9 / 95.4 |
  | Best prior (UMSOT on CSG, 3DT on RoadGroup) | 93.6 | 91.4 |

- The authors acknowledge difficulty with "complex intra-group relationships" and dynamic membership.
- CPU: heavy (pose detector plus GNN).
- **Apply here: Low-Medium.** The individual-level bipartite matching inside a matched group is the transferable piece.

**Vision transformer based random walk for group re-identification**
- arXiv 2410.05808, 2024.
- Links: [arXiv](https://arxiv.org/html/2410.05808v1). [snippet]
- Key idea: a random-walk module rebuilds the member graph to cope with member and layout changes.
- **Apply here: Low.**

**Group context graph neural network (GCGNN)**
- Zhu et al. IEEE Transactions on Multimedia (year not verified).
- Links: [PKU PDF](https://www.wict.pku.edu.cn/huwei/docs/20200210201008151373.pdf). [snippet]
- Key idea: each group is a spatial K-nearest-neighbour graph. The motivation is that people close together are likely to stay together across cameras.
- **Apply here: Medium.** A K-NN layout graph on ground positions is cheap. Edge persistence across a bunching event constrains the permutation.

**DoT-GNN: domain-transferred graph neural network for group re-identification**
- Huang et al. ACM MM 2019 (title expansion from my own knowledge). [snippet via search summary](https://ar5iv.labs.arxiv.org/html/2104.14236)
- Key idea: graph of pairwise member relations. Synthesises group-style training graphs from single-person re-ID data.
- **Apply here: Low.**

**Key person aided re-identification in partially ordered pedestrian set**
- Chen, Cao, Hu, Peng. BMVC 2018, arXiv 1805.10017.
- Links: [arXiv](https://arxiv.org/abs/1805.10017). [abstract]
- Key idea: some people are easy to re-identify ("key persons", chosen by a K-NN saliency measure). A partial order by entering time links them to the query and narrows the candidates.
- Headline: "improves the matching accuracy greatly at all ranks" on two video sets (no numbers read).
- CPU: yes.
- **Apply here: High (idea).** In a crew, resolve the easiest member first, then constrain the rest by order. The easy member might be the one isolated at a far panel, the stationary lookout, or the one whose height stands out. Order cues are the order of passing through the gap and left-right order across the line of sight.

Formation and coherence priors from section 1 (Moussaïd 2010; Qin-Shelton 2012; Leal-Taixé 2011; Solera) are the motion-side counterpart of layout matching.

### Inferences
- **Layout-consistent permutation assignment.** For a group of n ≤ 5 that bunched and re-separated, or left and re-entered view, score every permutation (at most 120) of old identities to new tracklets. Score each one by the sum of:
  1. per-person motion likelihoods across the gap (section 2);
  2. stationary-mode anchoring (section 3);
  3. layout consistency: relative positions in the group frame (centroid plus heading), and preserved left-right and front-back order unless a crossing was observed;
  4. soft-biometric tie-breakers (height).
- **Key-person anchoring.** Fix the highest-margin member first and then re-solve the rest (Chen 2018).
- **Defer when ambiguous.** If the best and second-best permutations are within a margin, keep the group as "k people" and defer, as in Solera's groups-as-entities fallback.
- **Role as identity.** After the split, a person's role is a persistent identity cue over tens of seconds to minutes: cutter at panel P, lookout at vantage point V, carrier shuttling on the gap-P route. Link by role continuity (same anchor place, same shuttle route) rather than by look. This follows from the place-dependent and goal-prior papers (Luber, Madrigal, Maksai). No paper evaluates role continuity for identity directly.

### Gaps
- All group re-ID benchmarks (CSG, RoadGroup, DukeMTMC-Groups, i-LIDS MCTS) are RGB and appearance-based. No thermal or appearance-free group re-ID evaluation was found.
- No paper was found that uses task or role (working at a fixed spot, shuttling) as an identity cue in multi-person tracking. The closest are place-dependent priors (Luber) and goal-conditioned IMMs (Madrigal).
- Not catalogued, because they were not verified in this session: Choi and Savarese, "A unified framework for multi-target tracking and collective activity recognition" (ECCV 2012; [PDF link seen in search](https://vhosts.eecs.umich.edu/vision/papers/choi_eccv_12.pdf)). Cutler and Davis on periodic-motion analysis (TPAMI 2000). Rudenko et al., the trajectory-prediction survey (IJRR 2020).
