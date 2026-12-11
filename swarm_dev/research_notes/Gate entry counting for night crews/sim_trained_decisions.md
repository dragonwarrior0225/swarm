# Learning association, novelty ("new vs already reported") and report/hover decisions from simulator ground truth, under 2 CPU cores, 100 ms per frame and 50 MB (catalogue as of 2026-12-08)

Scope note. These items are new relative to the earlier notes. Already covered there and only mentioned here: SUSHI, MPNTrack, NOOUGAT, lifted paths and multi-scan GLMB (`Moonlit night crew mistake fixes/identity_new_vs_known.md`, `Drone patrol datasets and papers/tracking_and_counting.md`); the MDP tracker with a learned Lost-state policy (G44), POMDP-IR report actions and SPRT/LLR confirmation (identity_new_vs_known.md, moonlit_fusion_temporal.md); AD-VAT, distraction-robust active tracking, MATE and gym-unrealcv (active_viewpoint_planning.md, verification_looks_revisits.md); temperature scaling for re-ID (reid_datasets_and_methods.md); ONNX Runtime INT8 and thread settings for CNNs (cpu_speed_small_models.md); "count = initial + inflow" gate counting (tracking_and_counting.md §7).

Our failure figures used for mapping come from the task brief: about 42 mistakes per 2000 seeds; 30 of them are men seen clearly but not reported (taken by a reported man's track 7.9, held 5.4, short track 3.4, collecting proof 3.4, fence ambiguity 3.2, merged two-man box 3.1); 9.1 are double reports. An earlier gradient-boosted P(new) classifier (AUC 0.90 overall, 0.71 on "held" cases) raised replay mistakes on fresh flights from 62 to 78 (repeats 12 to 20). Oracle frame-to-frame association removes only about 25 % of mistakes.

## 1. Privileged-information training (learning by cheating, asymmetric actor-critic, teacher-student, DAgger): can a ground-truth teacher train a student for report timing or hover position?

### Takeaway
Yes for hover/look choices and for anything the student can infer from what it sees. For the "who is who" part of report timing, a naive omniscient teacher reproduces exactly the classifier that already failed. Imitation then marginalises the hidden identity: this is the "imitation gap" of ADVISOR and A2D. Two things carry over from learning by cheating. On-policy supervision, where the student rolls out and the teacher relabels, gave the largest gains there. And "white-box" labels for every option are cheap for us because replay is fast. The teacher for report timing should be a cost-to-go teacher (AggreVaTe/LOLS-style counterfactual replay rollouts), not a "this candidate is a new man" label.

### Cited Findings
**Learning by cheating (LBC)**: Chen, Zhou, Koltun, Krähenbühl; CoRL 2019 — [arXiv 1912.12294](https://arxiv.org/abs/1912.12294)
- *Idea:* Stage 1 trains a privileged agent that sees the ground-truth map and the positions of all traffic participants. Stage 2 uses it as a teacher for a camera-only student, first off-policy on the same states, then on-policy: the student drives and the teacher labels whatever states the student reaches ("automatic DAgger-like training").
- *Results:* 100 % success on all tasks of the original CARLA benchmark. On NoCrash it beats the previous best by 18 percentage points absolute in the dense-traffic condition. Infractions fall by at least an order of magnitude against CILRS in most conditions.
- *Ablation (CoRL2017 navigation, test town and weather; success %):* direct one-stage imitation 20; plain two-stage 16; two-stage plus one addition 64 or 96; white-box plus on-policy 100.
  - The extracted table does not say which of 64 and 96 is which addition. The text says white-box supervision "appears to function as powerful data augmentation that is extremely effective even in the off-policy setting", which implies white-box alone gave 96.
  - "White-box" means supervising every command branch, not only the one taken.
  - Plain two-stage training "does not perform better than direct supervision".

**DAgger**: Ross, Gordon, Bagnell; AISTATS 2011 — [arXiv 1011.0686](https://arxiv.org/abs/1011.0686)
- *Theory:* A policy with error ε on the expert's state distribution can make up to T²ε mistakes over T steps on its own state distribution, and the bound is tight. The no-regret iterative scheme has a guarantee "under the distribution of observations it induces". The paper also gives a sample-complexity bound of O(T log(T/δ)) trajectories.
- *Super Tux Kart:* the supervised baseline does not improve with more expert data, "because most of the training laps are all very similar". SMILe still falls off about twice per lap after 20 iterations. DAgger "never falls off the track after 15 iterations" and almost never after 5. Each iteration was one lap, about 1000 samples.

**AggreVaTe (cost-to-go imitation)**: Ross & Bagnell, 2014 — [arXiv 1406.5979](https://arxiv.org/abs/1406.5979)
- Interactive imitation that uses cost information. Earlier interactive methods "neither require nor benefit from information about the cost of actions".

**LOLS**: Chang, Krishnamurthy, Agarwal, Daumé III, Langford; ICML 2015 — [arXiv 1502.02206](https://arxiv.org/abs/1502.02206)
- Learning to search with a local-optimality guarantee: low regret against deviations from the learned policy. It "can improve on a suboptimal reference policy", which earlier imitation methods could not.

**Imitation gap / ADVISOR**: Weihs et al.; NeurIPS 2021 — [arXiv 2007.12173](https://arxiv.org/abs/2007.12173)
- When the teacher uses privileged information the student lacks, that information "is marginalized during imitation learning", which creates an "imitation gap" and can give poor results.
- ADVISOR weights imitation and RL losses per state on the fly. It beats pure imitation, pure RL and their sequential and parallel combinations on gridworlds, multi-agent particle environments and 3D simulators. The abstract gives no numbers.

**A2D**: Warrington, Lavington, Ścibior, Schmidt, Wood; ICML 2021 — [arXiv 2012.15566](https://arxiv.org/abs/2012.15566)
- "The expert does not know what the trainee cannot see": a fully observing expert can recommend suboptimal or unsafe actions for a partially observing agent.
- A2D trains the expert to maximise the reward of the imitating agent, jointly with the agent. The resulting agent beats imitation of a fixed expert.

**Student-informed teacher training**: Messikommer, Xing, Aljalbout, Scaramuzza; ICLR 2025 — [arXiv 2412.09149](https://arxiv.org/abs/2412.09149)
- Adds the teacher-student action difference as a penalty in the teacher's reward, plus a supervised alignment step. Shown on maze navigation, vision-based quadrotor flight and manipulation; the abstract gives no numbers.

**Asymmetric actor-critic** (history-based actor, state-based critic)
- Pinto et al. 2017 — [arXiv 1710.06542](https://arxiv.org/abs/1710.06542) (reference only, not opened this session).
- Baisero & Amato (AAMAS 2022) show the state value function is, "for most environments, either ill-defined, or is well-defined but causes learning bias". Their unbiased variant (a history-state critic) converges to better policies and/or faster than symmetric and biased asymmetric baselines — [arXiv 2105.11674](https://arxiv.org/abs/2105.11674).

**Causal confusion**: de Haan, Jayaraman, Levine; NeurIPS 2019 — [arXiv 1905.11979](https://arxiv.org/abs/1905.11979)
- Under distribution shift, behaviour cloning can latch onto the wrong causes; "access to more information can yield worse performance".
- The fix uses targeted interventions (environment interaction or expert queries) and was compared against DAgger.

**Copycat problem**: Wen, Lin, Darrell, Jayaraman, Gao; NeurIPS 2020 — [arXiv 2010.14876](https://arxiv.org/abs/2010.14876)
- With observation histories, imitators learn to predict the expert's *previous* action, which is strongly autocorrelated, instead of the needed one. Distribution shift worsens this.
- The fix is adversarial removal of previous-action information from the features.

**Drone teacher-student pattern** — [arXiv 2403.12203](https://arxiv.org/abs/2403.12203)
- Agile vision-based flight trains an RL teacher with privileged state, distils it into a vision student by imitation, then fine-tunes the student with RL.

### Inferences
**Why a ground-truth "new man" teacher is the old classifier**
- The teacher's best action, "report candidate c now iff c is an unreported man", depends only on the hidden identity.
- Imitating it with a cross-entropy loss gives a student that outputs P(new | features) and acts at a threshold. That is exactly the GBM classifier that failed.
- The imitation-gap papers (ADVISOR, A2D) predict this. In the "held" cases the identity is not inferable from the student's view (AUC 0.71), so the student cannot copy the teacher.

**What to imitate instead: a cost-to-go teacher built from replay (AggreVaTe/LOLS)**
1. At each decision state s, meaning (candidate, time, tracker state), branch the replay.
   - (a) Report now.
   - (b) Hold and continue with the current rules.
   - (c) Optionally "hold for k s, then report".
2. Run each branch to the end of the flight and count final misses and repeats under the x5 score.
3. The label is the cost difference, not the identity. A held candidate gets "report" only if reporting it lowers the end-of-flight mistakes given everything the rule set will do later.
   - This automatically includes the cost of later blocking: once c is reported, its track can "take" other men, the 7.9 class.
   - It also includes the duplicate risk, the 9.1 class.

**Data and compute (my estimates)**
- Logged replay runs in minutes over thousands of flights, so 2-3 branches per decision state is affordable.
- The student is a cost-sensitive classifier or regressor (GBM or tiny MLP) over the same features.

**Use the on-policy part of DAgger inside replay ("replay-DAgger")**
- Iteration i: replay training flights with the current student mixed with the base rules (β-mixture), log every decision state it visits, label those states with the cost-to-go teacher, add them to the data set, retrain.
- Per the LBC ablation and the DAgger theory, this addresses the mismatch between states seen at training time and states the new rule creates. The latter is the most likely cause of 62 to 78 (see question 3).

**Limit of replay-DAgger**
- Replay keeps the drone path and detections fixed. Any decision that changes where the drone flies (the "collecting proof" loiter, viewpoint moves) is only approximated.
- The final student must pass a closed-loop simulator test on fresh seeds.

**Hover and look choices**
- The ground truth is inferable in part: the teacher can see where unreported men are, but so could a student that keeps a belief.
- Use a belief-aware teacher: a planner that scores candidate hover and yaw options against *sampled* true worlds consistent with the student's belief. This is Choudhury's "clairvoyant oracle + posterior sampling" (question 5).
- Alternatively use A2D or student-informed training, so the teacher does not "know" where an out-of-view man is.
- An omniscient teacher that flies straight to hidden men produces a student that learns the average destination. That is the copycat and causal-confusion risk.

**Features that encode the old rules' own decisions are copycat signals**
- Examples: "is held", "seconds since hold", "number of reported tracks within r", "already in proof collection".
- The GBM may have learned "held for a long time ⇒ actually new" in logs where the old rules decided. Once its own unlocks change the hold durations, that signal moves.
- Test by intervention: replay with these features permuted or removed and see whether the closed-loop result changes.

### Gaps
- No paper found applies privileged-teacher training to a *report-once / counting* decision. All evidence is from control (driving, flight, navigation) and multi-target tracking control.
- The exact LBC table column (which of white-box or on-policy alone gave 64 vs 96) could not be read from the extracted PDF; the inference relies on the paper's wording.
- No quantitative ADVISOR, A2D or student-informed-teacher numbers were obtained; only abstract-level claims.

## 2. Learned data association for MOT (learned affinities, GNN and transformer association, lightweight learned association for few targets): which work with motion/position only, and what do they cost on CPU?

### Takeaway
Several learned associators use geometry only and are tiny:
- PolarMOT: about 70 k parameters, trained at 2 Hz, the same rate as our decisions.
- Milan et al.'s RNN/LSTM tracker: about 300 Hz on a CPU, trained on synthetic tracks.
- MT3: a transformer trained on unlimited simulated data, which beats PMBM in the harder scenario.

At ≤ 10 targets any of them costs well under 1 ms per frame on CPU. Their training tricks matter more for us than the architectures: heavy node and frame dropout plus fake boxes, and training on the tracker's own outputs. Their ceiling is bounded by our own measurement: perfect frame-to-frame association removes only about 25 % of our mistakes. The purely learned motion-only RNN had *more* ID switches than hand-built trackers. Learned association should therefore augment the existing tracker's gating and costs, not replace it.

### Cited Findings
**PolarMOT**: Kim, Brasó, Ošep, Leal-Taixé; ECCV 2022 — [arXiv 2208.01957](https://arxiv.org/abs/2208.01957)
- *Idea:* geometry only, no appearance. Detections are nodes; edges carry relative geometry in localised polar coordinates, normalised by time. A GNN classifies edges as same object or not.
- *Size:* fully connected layers with leaky ReLU; edge and node features of 16 and 32 dimensions; "70k parameters in total".
- *Training augmentation:* random drops of whole frames, boxes and edges, 40-60 % node drop per frame, plus fake boxes (0.7-0.9 × the real count plus 1-3).
- *Data rate:* nuScenes keyframes at 2 Hz.
- *nuScenes test:* AMOTA 66.4 with 242 ID switches, against OGR3MOT 65.6 / 288 and CenterPoint 65.0 / 684.
- *Online vs offline (validation):* offline 71.14 AMOTA / 213 IDs; online 67.27 / 439. CenterPoint online is 65.91 / 562.
- *Polar ablation (trained on the 1 % mini split):* AMOTA 57.96 / 430 IDs with localised polar and time normalisation, against 52.17 / 652 without normalisation.
- *Transfer:* generalises across Boston, Singapore and Karlsruhe, and between nuScenes and KITTI, without fine-tuning.

**OGR3MOT (learnable online graph representations)**: Zaech, Dai, Liniger, Danelljan, Van Gool; RA-L 2022 — [arXiv 2104.11747](https://arxiv.org/abs/2104.11747)
- Tracks, their Kalman predictions and detections form one graph. Association, track birth and termination are learned as edge and node classification.
- nuScenes 65.6 AMOTA with 58 % fewer ID switches; best lidar-only entry in the 2021 challenge.
- Per 3DMOTFormer, it uses a two-stage "semi-online" training: stage 2 builds track nodes with a trained stage-1 model instead of ground truth. It also uses a heuristic track update at inference — [arXiv 2308.06635](https://arxiv.org/abs/2308.06635).

**3DMOTFormer**: Ding, Rehder, Schneider, Cordts, Gall; ICCV 2023 — [arXiv 2308.06635](https://arxiv.org/abs/2308.06635); code: github.com/dsx0511/3DMOTFormer
- An edge-augmented graph transformer over the track-detection bipartite graph, frame by frame, using geometry only.
- *Online training:* autoregressive and recurrent. During training the model builds tracks from its *own* predictions, exactly as at inference. Losses are accumulated over 6-frame clips (2.5 s at 2 Hz) and back-propagated through time. The stated aim is to "reduce the distribution mismatch between training and inference".
- *Results:* 71.2 AMOTA on nuScenes validation and 68.2 on test, 2.6 points over OGR3MOT and 1.8 over PolarMOT on test. A frozen model generalises to detections from another detector.

**MT3 (multitarget tracking transformer)**: Pinto, Hess, Ljungbergh, Xia, Svensson, Wymeersch; 2021 — [arXiv 2104.00734](https://arxiv.org/abs/2104.00734)
- *Setup:* position-only point measurements; 2D field ±10 m; constant-velocity targets; Poisson births; clutter; sequences of τ = 20 steps. Training data come from the known model, "unlimited", generated per batch: 600-800 k Adam steps at batch 32.
- *Task 1 (easier: λ0 = 4, pd = 0.9), GOSPA:* PMBM 1.267, MT3 1.277, δ-GLMB 1.863.
- *Task 2 (harder: λ0 = 6, pd = 0.8, more noise), GOSPA:* MT3 3.662, PMBM 4.075, δ-GLMB 4.450. Missed-target part: MT3 1.995 vs PMBM 3.225. False part: MT3 0.364 vs PMBM 0.163.
- *Ablations, GOSPA:* no intermediate decoder losses 5.055; no selection mechanism 4.587; no iterative refinement 4.094.
- It processes a whole window at once (offline-style).

**Online multi-target tracking with RNNs**: Milan, Rezatofighi, Dick, Reid, Schindler; 2016-17 — [arXiv 1604.03635](https://arxiv.org/abs/1604.03635); details from [HTML v2](https://arxiv.org/html/1604.03635v2)
- *Model:* boxes only (x, y, w, h), no appearance. A temporal RNN predicts state and an existence probability; tracks are dropped below 0.6. An LSTM outputs per-target softmax assignment probabilities over measurements plus a "missing" column, fed by the distance matrix.
- *Training data:* synthetic trajectories sampled from start and velocity statistics of real tracks, about 100 k sequences of 20 frames. Training took about 30 h on a CPU.
- *Existence smoothness:* binary cross-entropy alone made the network "terminate tracks whenever a measurement was missing". A smoothness penalty on existence changes was added.
- *Speed:* about 300 Hz on a standard CPU; 165.2 FPS in the MOT15 test table.
- *Accuracy (MOT15 test):* MOTA 19.0 with 1,490 ID switches, against MDP 30.3 / 680 and offline JPDA 23.8 / 365. It is the worst on ID switches among the trackers listed.

**Neural enhanced belief propagation (NEBP)**: Liang & Meyer — [arXiv 2203.09948](https://arxiv.org/abs/2203.09948); [arXiv 2212.08340](https://arxiv.org/abs/2212.08340); NEBP+ [arXiv 2410.06294](https://arxiv.org/abs/2410.06294)
- A GNN running alongside model-based BP supplies learned information that improves association and *rejects false-alarm measurements*. The model-based tracker is kept and the learned part corrects where the model is wrong.
- 3DMOTFormer reports itself on par with NEBP on nuScenes — [arXiv 2308.06635](https://arxiv.org/abs/2308.06635).

**ShaSTA**: Sadjadpour, Li, Ambrus, Bohg — [arXiv 2211.03919](https://arxiv.org/abs/2211.03919)
- Learned affinities with explicit learned anchors for false positive, new birth, false negative and track death, plus sequential refinement of track confidence. First among lidar-only trackers on nuScenes with CenterPoint detections.
- It relies heavily on lidar backbone features, so it is not motion-only.

### Inferences
**CPU cost at our scale (estimate)**
- A PolarMOT-size network (70 k parameters, 16/32-dimensional features) on ≤ 10 tracks × ≤ 15 detections is about 150 edges.
- A few message-passing steps cost on the order of 10⁶-10⁷ multiply-adds: well under 1 ms in numpy or onnxruntime on one core.
- MT3-style transformers over 20-step windows are larger but still about a millisecond at our sizes. Size is not the constraint; online operation is.

**Best fit for our failures: a learned edge scorer inside the existing tracker** (NEBP-style "enhance, don't replace")
- *Inputs:* time-normalised relative geometry in the image and on the ground plane, the drone's motion, box sizes, the occlusion and merge state of both ends, and the line-of-sight geometry.
- *Output:* a calibrated same-person probability used as the association cost. Gating and the "reported" bookkeeping stay rule-based.
- *Target classes:* "taken by an already-reported man's track" (7.9) and the line-of-sight merges that swap identities.

**Train it the 3DMOTFormer/OGR3MOT way: on the tracker's own outputs.** Edge features from ground-truth tracks look cleaner than those at deployment. This is the same mismatch as in question 1; the replay log is the natural source.

**Copy PolarMOT's augmentation to stress the hard cases**
- Drop whole frames: men out of view.
- Merge two nearby boxes into one: the merged two-man box, 3.1.
- Add warm-clutter boxes near the fence: fence ambiguity, 3.2.

**Expected gain is bounded.** Oracle association removes about 25 % of mistakes (about 10 per 2000). The Milan RNN result (1,490 vs 680 ID switches) warns that a motion-only learned associator can be *worse* than a tuned model-based tracker. Any learned associator must beat the current tracker on replay with fresh seeds before going further.

**MT3's main lesson is about data.** With a simulator that can generate unlimited labelled sequences, a learned set predictor matches PMBM in easy cases and beats it where hypotheses explode. It wins mainly by *fewer misses* (1.995 vs 3.225) at the cost of more false tracks (0.364 vs 0.163). Under our x5 score, more false tracks means more repeats, so its operating point would have to be moved.

### Gaps
- No CPU latency figures were found for PolarMOT, 3DMOTFormer or MT3; the cost estimates above are mine.
- No learned associator was found that was tested on drone thermal people at 2 Hz with look-alike crews. All geometry-only evidence is from lidar vehicles and pedestrians (nuScenes, KITTI), simulated point targets (MT3) or MOT15 (Milan).
- The 3DMOTFormer ablation that isolates the gain from online training could not be extracted from the PDF text.

## 3. Learned novelty ("is this a new man"), learned track birth/death/confirmation, calibration, and why our classifier looked good offline but failed in closed loop

### Takeaway
The 62 → 78 failure fits documented mechanisms:
1. **Compounding error from own-policy shift.** The classifier was trained on states produced by the old rules. Once it unlocks candidates, the tracker visits different states, and per-step errors can compound up to T²ε (DAgger).
2. **Feedback ("performative") effects.** The decision changes the data that later decisions see.
3. **Weak link between offline metrics and closed-loop results.** Codevilla; Dauner.
4. **Calibration that does not survive shift.** Ovadia.
5. **Population, selection and leakage effects:** AUC on all candidates vs 0.71 on the held ones, splits by frame instead of by seed, and copycat features.
6. **Repeated per-frame decisions on the same candidate**, which multiply the false-unlock rate. This one is my own analysis.

Fixes reported in the literature:
- on-policy aggregation (DAgger, OGR3MOT/3DMOTFormer-style training on own outputs);
- cost-to-go labels (AggreVaTe/LOLS);
- Platt or isotonic calibration on *on-policy* data;
- risk-controlling thresholds with abstention (selective classification, conformal risk control, Learn-then-Test);
- learned existence with temporal smoothing.

### Cited Findings
**Compounding error**
- An ε-error policy trained on the expert's state distribution can incur T²ε extra cost; the bound is tight. Kääriäinen's sequence example behaves as Θ(T²ε). DAgger-style training gives guarantees "under the distribution of observations it induces" — [Ross, Gordon, Bagnell 2011](https://arxiv.org/abs/1011.0686).

**Offline vs closed-loop metrics**
- Codevilla, López, Koltun, Dosovitskiy (ECCV 2018) — [arXiv 1809.04843](https://arxiv.org/abs/1809.04843):
  - "Offline prediction accuracy and actual driving quality are surprisingly weakly correlated". "A network with very low prediction error can be catastrophically bad at actual driving", and two models with identical prediction error can differ dramatically.
  - Correlation is especially low when validation data are expert trajectories from a single forward camera.
  - Better validation data (lateral cameras, action noise) and better offline metrics help. The paper adds metrics that accumulate temporally correlated, speed-weighted errors, because a sustained bias leads to a crash while uncorrelated noise does not. The thresholded relative error (TRE, α = 0.1) identified the best-driving model in 10 of 12 cases, against 6 of 12 for MSE.
- Dauner, Hallgarten, Geiger, Chitta (CoRL 2023, nuPlan) — [arXiv 2306.07962](https://arxiv.org/abs/2306.07962); [PMLR](https://proceedings.mlr.press/v229/dauner23a.html):
  - Open-loop and closed-loop evaluation are misaligned.
  - A rule-based Intelligent Driver Model from over twenty years ago beat the learned planners tested.
  - The winning hybrid kept the rule-based planner and added a learned component.

**Performative prediction**: Perdomo, Zrnic, Mendler-Dünner, Hardt; ICML 2020 — [arXiv 2002.06673](https://arxiv.org/abs/2002.06673)
- "When predictions support decisions they may influence the outcome they aim to predict".
- Performative stability means being calibrated against the outcomes that result from acting on the prediction. The paper gives necessary and sufficient conditions under which repeated retraining converges to a stable point of nearly minimal loss.

**Calibration under shift**: Ovadia et al.; NeurIPS 2019 — [arXiv 1906.02530](https://arxiv.org/abs/1906.02530)
- Under dataset shift, accuracy and calibration degrade. "Traditional post-hoc calibration does indeed fall short". Methods that marginalise over models (ensembles) held up surprisingly well.

**Calibrating boosted trees**: Niculescu-Mizil & Caruana; ICML 2005 — [mlanthology](https://mlanthology.org/icml/2005/niculescumizil2005icml-predicting)
- Platt scaling and isotonic regression were tested as corrections for 10 learning methods, with about 2000 models per problem.
- Secondary summaries disagree on the headline ranking. One says neural nets and bagged trees are best calibrated by default ([AMS abstract](https://ams.confex.com/ams/Annual2005/webprogram/Paper88928.html)). Another says boosted trees, random forests and SVMs give the best probabilities *after* calibration. I did not read the full text.

**Selective classification (reject option)**: Geifman & El-Yaniv, 2017 — [arXiv 1705.08500](https://arxiv.org/abs/1705.08500)
- Given a target risk, the method picks a rejection threshold that guarantees that risk with high probability. Example: top-5 ImageNet error of 2 % guaranteed with probability 99.9 % at almost 60 % coverage.

**Conformal risk control**: Angelopoulos, Bates, Fisch, Lei, Schuster — [arXiv 2208.02814](https://arxiv.org/abs/2208.02814)
- Controls the expected value of any monotone loss, such as a false-negative rate, tight to O(1/n). Extensions cover distribution shift and multiple risks.

**Learn then Test (LTT)**: Angelopoulos, Bates, Candès, Jordan, Lei — [arXiv 2110.01052](https://arxiv.org/abs/2110.01052)
- Recasts threshold and hyper-parameter selection as multiple hypothesis testing. Gives finite-sample guarantees for arbitrary risks and several risks at once, with no refitting.

**Leakage**: Kaufman, Rosset, Perlich; KDD 2011 / TKDD 2012 — [dblp](https://dblp.org/rec/conf/kdd/KaufmanRP11.html); [DOI](https://www.doi.org/10.1145/2382577.2382579)
- Leakage means bringing information about the target into the model that would not legitimately be available at prediction time. It is avoided by strict "learn-predict separation"; the paper proposes detection methods for data the modeller did not collect.

**Learned existence and track birth**
- *Milan et al.:* a learned existence probability trained with binary cross-entropy alone killed tracks at every missed detection; a temporal smoothness term was required — [arXiv 1604.03635](https://arxiv.org/html/1604.03635v2).
- *OGR3MOT:* birth and termination learned as node classification — [arXiv 2104.11747](https://arxiv.org/abs/2104.11747).
- *ShaSTA:* learned false-positive, new-birth, false-negative and death anchors plus sequential confidence refinement — [arXiv 2211.03919](https://arxiv.org/abs/2211.03919).
- *NEBP:* learned false-alarm rejection inside belief propagation — [arXiv 2203.09948](https://arxiv.org/abs/2203.09948).

**Training on own outputs as the shift fix in tracking**
- 3DMOTFormer trains autoregressively on its own predicted tracks "to reduce the distribution mismatch between training and inference" — [arXiv 2308.06635](https://arxiv.org/abs/2308.06635).
- OGR3MOT's stage 2 uses tracks inferred by a trained stage-1 model ([via 3DMOTFormer](https://arxiv.org/abs/2308.06635)).

**Causal confusion and copycat**
- More features can hurt under shift ([arXiv 1905.11979](https://arxiv.org/abs/1905.11979)).
- History features let the model copy the previous decision ([arXiv 2010.14876](https://arxiv.org/abs/2010.14876)).

**Learning stopping rules directly**: Becker, Cheridito, Jentzen; JMLR 2019 — [arXiv 1804.05394](https://arxiv.org/abs/1804.05394)
- "Deep optimal stopping" learns the stopping rule from Monte Carlo samples of a simulable process. It reports accurate high-dimensional results with short compute; the abstract gives no figures.

### Inferences
**Diagnosis of 62 → 78, most to least likely given the brief**

(a) *Repeated per-frame decisions.*
- If P(new) is evaluated at 2 Hz for every frame a candidate is held, one candidate gets many chances to unlock.
- At a per-decision false-unlock rate p over n frames, the per-candidate rate is 1-(1-p)^n. At p = 1 % and n = 40 (20 s held) that is 33 %; at p = 0.5 %, 18 %.
- An AUC on frames says nothing about this first-passage rate.
- *Fix:* evaluate and choose thresholds at the candidate level, on the first time the rule would unlock. Or accumulate evidence over time with hysteresis (an SPRT-style rule; see the earlier notes) instead of thresholding each frame.

(b) *The policy shifts its own state distribution.*
- Each unlock adds a reported man. That changes which later candidates are "taken" or "held", how the proof-collection logic behaves, and which track the next detection joins.
- The classifier never saw those states (T²ε; performative prediction).
- *Fix:* replay-DAgger from question 1. Retrain on states the *new* rule reaches, iterate until the decision set stops changing (performative stability), and only then check on fresh seeds.

(c) *Population mismatch.*
- AUC 0.90 on all candidates hides AUC 0.71 on the held ones, which are where it acts.
- *Fix:* train and evaluate only on the decision population, weighted by the cost of an error. Report the "held"-only replay outcome as the headline metric.

(d) *Labels that are not the decision.*
- "Candidate is a new man" is not "reporting now lowers mistakes". A track that is a new man for 5 s and then absorbs a reported man's detections can still cause a repeat.
- *Fix:* cost-to-go labels from counterfactual replay (AggreVaTe/LOLS, question 1). Alternatively treat "report now vs wait" as optimal stopping and learn the value of continuing (deep optimal stopping) from simulated or replayed outcomes.

(e) *Copycat and leakage features.*
- Features that summarise the old rules' internal decisions shift when the decision rule changes.
- Features computed with look-ahead are leakage: final track length, whether the track was later confirmed, the number of men eventually reported.
- *Check:* recompute every feature strictly causally inside replay at decision time, and drop any feature whose removal improves closed-loop replay.

(f) *Calibration shift.*
- Even a well-calibrated GBM on old-rule data is mis-calibrated on new-rule states (Ovadia).
- Calibrate with Platt or isotonic regression *on the last replay-DAgger iteration's on-policy data* from held-out flights, not on the training logs.

**Operating point under the x5 score**
- Treat "unlock" as selective classification: act only where the calibrated P(report helps) clears a threshold, otherwise keep the rule.
- Choose the threshold with LTT or conformal risk control on held-out on-policy flights so that, for example, "added repeats per 2000 ≤ r" holds with high probability.
- The guarantee assumes exchangeability between calibration and deployment. That holds only if calibration data come from the *final* policy (on-policy), which is another reason for DAgger.

**Learned birth/existence for the "short track" class (3.4)**
- A small temporal existence model (GRU or GBM over a sliding window) trained with a smoothness term (Milan) can confirm warm-blob tracks faster than a fixed count rule without killing them at each missed frame.
- It needs the same on-policy treatment.

**Expected ceiling**
- The "held" class is close to unidentifiable (AUC 0.71). The literature offers no method that makes an unidentifiable decision reliable; abstention plus a new look is the only safe action there.
- Learned decisions should be expected to help mainly in short track (3.4), proof collection (3.4) and part of taken-by-track (7.9), where the information exists but is used poorly. Held (5.4) and merged boxes (3.1) need new views (question 5).

### Gaps
- No published study measures per-frame vs per-track decision compounding for learned track-confirmation classifiers. The 1-(1-p)^n argument is mine and should be checked on our replay logs: count unlock attempts per held candidate.
- The full Niculescu-Mizil & Caruana ranking (whether boosted trees are well calibrated after Platt or isotonic scaling) was not read; summaries conflict.
- No paper was found that applies conformal risk control or LTT to tracking or counting decisions; the transfer is my inference.

## 4. Learning to count entrants: event-stream and sequence models at an entry point

### Takeaway
"Tripwire" counting at a single entrance is an established, cheap approach. Event-level counting with a low-resolution overhead thermal sensor (32×24 px, 16 fps) got 80-90 % of entry and exit events right in hard scenes and up to 100 % in simple ones. The failure mode is several people passing together, which is our crew case: men entering a few seconds apart. A learned crew-size estimator at the fence hole fits our data well: thousands of simulated entries with exact ground-truth counts. Its output is most useful as a calibrated cardinality prior for unlock decisions ("at least k+1 men entered, k reported"), not as a standalone counter.

### Cited Findings
**Low-resolution overhead thermal tripwire**: Cokbas, Ishwar, Konrad; CVPRW 2020 — [arXiv 2004.05685](https://arxiv.org/abs/2004.05685); [CVF](https://openaccess.thecvf.com/content_CVPRW_2020/papers/w6/Cokbas_Low-Resolution_Overhead_Thermal_Tripwire_for_Occupancy_Estimation_CVPRW_2020_paper.pdf); dataset [TIDOS](https://vip.bu.edu/tidos)
- *Sensor:* Melexis MLX90640, 32×24 px, 16 fps, 2.4 m overhead, 55°×35° field of view, one sensor over each of two doors.
- *Pipeline:* running-Gaussian background plus MRF gives warm blobs. An "event" is a run of frames with foreground between empty frames.
  - The baseline assumes one person per event.
  - The multi-person version tracks blobs of at least 100 px by nearest centroid through merges and splits.
  - Direction comes from the centroid crossing the mid-line. A disagreement between the first and last crossing means "lingering", and the count is left unchanged.
- *Data:* six recordings, about 118 k frames, 261 events.
- *Results, multi-person vs baseline:*
  - Count MAE: Lecture 0.003 vs 0.392; Lunch Meeting 3: 0.052 vs 0.973; Edge Cases 0.548 vs 0.868; High Activity 0.945 vs 1.431.
  - CCR_WCC (count change correct within ±1 s): High Activity 0.753 vs 0.651.
  - Stated: 80-90 % of entries and exits correct in challenging scenarios, up to 100 % in simpler ones.
- *Metric:* CCR_WCC is designed for counting systems that drift and jitter.

**Doorway IR-array counters**
- Kalman-tracked IR-array doorway counters report 89-92 % accuracy; an SVM direction classifier on a 64-pixel array about 80 % — [review, PMC8231657](https://pmc.ncbi.nlm.nih.gov/articles/PMC8231657).
- An 8×8 IR array reports 93 % occupancy accuracy — [DCOSS 2017](https://nsl.cs.uh.edu/papers/peoplecounting-dcoss17.pdf).
- Very low resolution makes both detection and direction hard; spatio-temporal filtering and majority votes help — [patent US 11193688](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/11193688).

**Set-cardinality prediction trained on simulated data**: MT3 — [arXiv 2104.00734](https://arxiv.org/abs/2104.00734)
- MT3 outputs a set of object estimates with existence probabilities, trained from unlimited model-generated sequences. In the harder scenario its missed-target GOSPA term was 1.995 vs 3.225 for PMBM (question 2). This shows that a learned set predictor can estimate "how many" well when training data are unlimited.

### Inferences
**A learned entry counter for our setting (my design; no paper does exactly this)**

*Inputs.* For the window from first detection at the hole until the crew has spread (about 30-60 s):
- per-frame warm-blob counts in a gate region around the hole;
- blob areas and aspect ratios (merged two-man blobs are wider or taller);
- inter-arrival times of new blobs;
- the drone's distance and look angle to the hole;
- the number of frames the hole was in view, because coverage gaps matter.

*Model and output.* A GBM or tiny GRU (well under 1 MB; microseconds per call) predicts the distribution P(N = 1..5) of crew size. Training labels come from simulator ground truth, which is plentiful: every logged night with an entry.

*Use.* Turn P(N > reported_so_far) into a prior that raises the cost of *holding* a candidate when the count says someone is still missing. This addresses held (5.4) and fence ambiguity (3.2). It also *raises the bar* for unlocking when the count says all men are reported, which works against the repeats (9.1).

**Why this may succeed where the P(new) classifier failed**
- Crew size is a per-night quantity, decided once and fixed after the entry window. Per-frame compounding (question 3a) does not apply.
- Crew size does not depend on the agent's later reporting decisions, so there is little performative shift.
- One caveat: whether the drone watches the hole depends on its route, so train on logs from the current patrol and re-check when the route changes.

**Failure modes to expect**
- Men entering while the hole is out of view: the counter must output "unknown" (a wide distribution), not a confident low count.
- Men bunched at the hole: the tripwire paper's "High Activity" case is its worst.
- Calibrate per coverage bin (seconds of hole visibility) and use isotonic or Platt calibration on held-out seeds.

### Gaps
- No paper was found on learned crew-size estimation at a single entry point from a moving aerial thermal camera. Evidence comes from static overhead doorway sensors.
- No LSTM or GRU doorway counter with doorway-specific accuracy was found. The LSTM figure in the review (over 98-99 %) was for toilet occupancy, not doorway traffic.
- The line-of-interest crowd counting work (Zhao et al., ECCV 2016) was not verified in this session either.

## 5. Imitation or reinforcement learning of viewpoint and hover choices for multi-target tracking (active tracking, next-best-view for disambiguation) trained in simulation: results and sample costs

### Takeaway
The best-supported recipe is **imitation of an expert planner**, then compression of it into a small network:
- the clairvoyant-oracle teacher with posterior-sampling theory (Choudhury);
- GNN imitation of greedy or sampling-based multi-target trackers (Zhou et al.; Tzes et al.);
- teacher-student active tracking (TS-VAT).

Deep RL on Kalman-belief inputs reached a planner baseline in about 13 trajectories in toy single-target settings (Jeong), but plain DQN failed there. At about 230 flights per hour, DAgger-style imitation with 5-10 iterations of a few hundred flights each is affordable. End-to-end RL over full night flights is not.

### Cited Findings
**Adaptive information gathering via imitation learning**: Choudhury, Kapoor, Ranade, Scherer, Dey; RSS 2017 — [arXiv 1705.07834](https://arxiv.org/abs/1705.07834)
- The policy imitates a "clairvoyant oracle" that knows the full world map at training time, using only the measurement history at run time.
- *Theory:* offline imitation of the clairvoyant oracle is equivalent to running the oracle online with posterior sampling, which gives near-optimality for adaptive-submodular problems.
- Shown on 2D and 3D exploration problems; "computationally inexpensive" at run time. The abstract gives no numbers.

**Learning Q-network for active information acquisition**: Jeong, Schlotfeldt, Hassani, Morari, Lee, Pappas; IROS 2019 — [arXiv 1910.10754](https://arxiv.org/abs/1910.10754); [HTML](https://arxiv.org/html/1910.10754v1)
- *State:* per-target Kalman belief (polar mean position and velocity, log det of the covariance, in-view flag) plus the nearest obstacle.
- *Reward:* minus the summed log det covariance, a penalty on its spread across targets (to avoid neglecting one target) and an obstacle penalty.
- *Network and targets:* 3 layers of 128-256 units; N = 1-3 targets.
- *Results:* ADFQ reached the ARVI planner baseline after about 13 trajectories for one target and matched or beat ARVI for N = 2 and 3 with lower variance. DQN and Double DQN failed to reach the baseline. No timing numbers.

**GNN for decentralised multi-robot target tracking**: Zhou, Sharma, Li, Prorok, Ribeiro, Tokekar, Kumar; SSRR 2022 — [arXiv 2105.08601](https://arxiv.org/abs/2105.08601)
- Imitates a greedy expert. It covers about 89 % of the targets the expert covers and runs "several orders faster", scaling to 100 robots.

**I-GBNet**: Tzes, Bousias, Chatzipantazis, Pappas — [arXiv 2209.12091](https://arxiv.org/abs/2209.12091)
- Imitation of a centralised sampling-based information-acquisition planner by a permutation-equivariant graph network that generalises to unseen configurations. Target tracking is one application.

**HiT-MAC**: Xu, Zhong, Wang; NeurIPS 2020 — [arXiv 2010.13110](https://arxiv.org/abs/2010.13110)
- Hierarchical multi-agent RL for camera-orientation target coverage. A coordinator assigns targets and executors track them. It reports better coverage, learning efficiency and scalability than baselines; the abstract gives no numbers.

**TS-VAT** — [PDF](https://isciia-itca.bit.edu.cn/docs/2024-11/ebd4a573f0834868b3b9a85f200ca691.pdf)
- Teacher-student visual active tracking: an RL teacher, then supervised training of the student, deployed on a real indoor robot. The stated motivation is to cut the cost of training visual active tracking.
- The distraction-robust tracker (Zhong et al., ICML 2021) also uses a cross-modal teacher-student scheme — [arXiv 2106.10110](https://arxiv.org/abs/2106.10110). It is covered in the earlier notes.

**Student-informed teacher training** — [arXiv 2412.09149](https://arxiv.org/abs/2412.09149)
- Shown on vision-based quadrotor flight. It makes the privileged teacher's behaviour imitable by the student.

### Inferences
**Concrete design for "where to hover and look next" (my synthesis)**

*Student policy.* Input:
- the current track belief: per track, position, covariance, reported/held/candidate status, seconds since seen;
- the entry-counter posterior (question 4);
- the coverage map.

It outputs a score for each of K candidate hover and yaw options, for example 8-16 discrete stand-off points × 3 yaw offsets. A small MLP or deep-sets network (under 100 k parameters) scores them in under 1 ms.

*Teacher.* Do not use ground-truth positions directly; that is the imitation-gap risk. Instead:
1. Sample M "possible worlds" consistent with the student's belief: hypotheses about where held, out-of-view or merged men could be. In the simulator, the true world is one draw.
2. Score each option by the expected drop in final mistakes. A cheap proxy is "number of currently ambiguous candidates resolved within 10 s"; a precise one is a short closed-loop sim rollout.
3. Choose the best option. This is Choudhury's clairvoyant-plus-posterior-sampling form, and it keeps the teacher imitable.

*Training loop.* DAgger in the closed-loop simulator:
- iteration 0 uses the current rules' flights;
- each iteration: about 300-500 fresh flights flown by the β-mixed student (1.5-2 h of sim at about 230 flights per hour), teacher labels at every decision point, aggregate, retrain;
- 5-10 iterations ≈ 10-20 h of compute;
- held-out confirmation on fresh seeds afterwards.

*Targets.* Held (5.4), merged two-man box (3.1) and part of taken-by-track (7.9). Those need a view that separates men or re-acquires one out of view.

**Why not deep RL end-to-end.** Episodes are long (minutes), decisions sparse, and the score is a whole-night count. Jeong's quick convergence was for 1-3 targets with a dense reward from belief covariance. Plain DQN failed even there. If RL is used at all, use a dense belief-entropy reward (Jeong) and an asymmetric critic with history-state input (Baisero & Amato, question 1).

### Gaps
- No published result was found for learned viewpoint selection that reduces *identity* errors or *count* errors for look-alike walking people from a UAV. All evidence measures coverage, covariance or tracking error, often in 2D.
- No sample-cost figure was found for TS-VAT or HiT-MAC, and none for Choudhury beyond "inexpensive".

## 6. Small-model formats (tiny MLP/GBM to ONNX) and how to evaluate learned decisions without fooling ourselves

### Takeaway
At ≤ 10 targets and 2 Hz, every model in this catalogue is far below the CPU and size limits. Two conversion paths are documented: onnxmltools/skl2onnx for tree-ensemble ML operators, and Hummingbird, which compiles trees into tensor operators. Both run in onnxruntime; a hand-written numpy MLP also works. The real risk is evaluation. Offline accuracy and AUC correlate weakly with closed-loop outcome (CARLA, nuPlan), and few-run comparisons need interval estimates. The gate for shipping must be closed-loop replay and then simulator results on fresh, held-out seeds, with the decision-level metric.

### Cited Findings
**Hummingbird** (Microsoft; OSDI 2020) — [arXiv 2010.04804](https://arxiv.org/abs/2010.04804); [Microsoft blog](https://opensource.microsoft.com/blog/2020/09/29/accelerate-machine-learning-models-gpu-onnx-runtime-hummingbird/)
- Compiles scikit-learn trees and forests, LightGBM and XGBoost into tensor operations and exports to PyTorch, TorchScript, ONNX or TVM.
- *Speed (vendor figures):* up to 3x faster than hand-written kernels in micro-benchmarks; random forest about 5x on CPU.
- *2020 benchmark, 1000 trees of depth 8, CPU batch:* LightGBM about 1.12 s vs about 1.02 s for the ONNX-ML form.
- `without_onnx_ml=True` produces standard NN operators instead of `TreeEnsemble*`.

**onnxmltools** — [Microsoft Fabric docs](https://learn.microsoft.com/fabric/data-science/onnx-overview); [PyPI](https://pypi.org/project/onnxmltools)
- `convert_lightgbm` with `FloatTensorType` from `onnxmltools.convert.common.data_types`; the old `onnxconverter_common` import path breaks.
- onnxmltools ≤ 1.7.0 can fail with current onnx (`No module named 'onnx.mapping'`).

**PolarMOT size.** A 70 k-parameter geometry GNN reaches the state of the art on nuScenes. Learned association does not need a large model — [arXiv 2208.01957](https://arxiv.org/abs/2208.01957).

**Offline vs closed loop**
- Weak correlation (Codevilla 2018). The thresholded relative error (TRE) picks the best driver 10 of 12 times vs 6 of 12 for MSE — [arXiv 1809.04843](https://arxiv.org/abs/1809.04843).
- Misalignment, with a rule-based planner winning (Dauner 2023) — [arXiv 2306.07962](https://arxiv.org/abs/2306.07962).

**Few-run statistics**: Agarwal, Schwarzer, Castro, Courville, Bellemare; NeurIPS 2021 outstanding paper — [arXiv 2108.13264](https://arxiv.org/abs/2108.13264)
- Point estimates from few runs gave "substantial discrepancies" against a fuller analysis on Atari 100k. The paper recommends interval estimates, the interquartile mean and performance profiles; library `rliable`.

**Leakage and learn-predict separation**: Kaufman et al. — [dblp](https://dblp.org/rec/conf/kdd/KaufmanRP11.html)

**Calibration does not transfer under shift** (Ovadia) — [arXiv 1906.02530](https://arxiv.org/abs/1906.02530)

### Inferences
**Format choice (estimate)**
- A 34-feature GBM with a few hundred trees scores ≤ 10 candidates in microseconds to well under a millisecond in native LightGBM, ONNX-ML or Hummingbird. A 2-layer MLP (64-128 units) in numpy is similar.
- Pick the format that gives *bit-identical* scores between the training code and the shipped agent: check on 10⁴ logged feature vectors.
- Pin onnxmltools ≥ 1.8.
- Keep total model size below a few MB so that an ensemble of 5 is possible. That would give ensemble-style robustness under shift (Ovadia) and a disagreement signal usable as an abstain trigger.

**Evaluation protocol for any learned decision, in order**
1. Split by seed or flight, never by frame. Feature code must be strictly causal: run it inside the replay engine at decision time.
2. Report decision-population metrics: AUC, calibration curve and per-*candidate* first-unlock error on the "held" and "taken" populations, not on all candidates.
3. Run a closed-loop replay on *training* flights after each DAgger iteration, as a performative-stability check.
4. Run a closed-loop replay on fresh flights not used in any iteration or threshold choice. The pass criterion is the x5 score and misses/repeats separately, with paired-seed bootstrap confidence intervals (Agarwal).
5. Run a closed-loop simulator test on new seeds for anything that moves the drone.
6. Add a null-candidate control (same pipeline with shuffled labels) to measure how big a "gain" pure selection noise can produce. This follows the project's own evaluation-bias lesson.

**Leading indicator for the eventual ship decision.** Follow Codevilla's examples (TRE; accumulated, temporally correlated errors) and build an offline metric that *accumulates* errors over time, for example per-candidate first-passage false-unlock rate × expected blocking cost. Validate it by checking that it ranks past candidate rules (v100, v215, v223, v228, the GBM) in the same order as their closed-loop results. Trust it only if it does.

### Gaps
- No independent, current CPU latency benchmark for ONNX `TreeEnsemble` vs native LightGBM at batch size 1 was found. The available figures are batch-mode vendor numbers from 2020. A local microbenchmark (minutes) is the reliable answer.
- No literature was found on evaluating report-once / counting decision rules specifically. The protocol above combines the cited driving, RL and calibration findings with our own past lessons.
