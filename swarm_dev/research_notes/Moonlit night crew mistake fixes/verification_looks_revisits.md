# Scheduling extra looks (confirmation dwells, verification glances, revisits, viewpoint changes) for one moving sensor that must count a crew and keep "already reported" identities, under a fixed mission time (notes as of 2026-12-08)

Scope: radar and sensor-management practice (confirm dwells, adaptive revisit intervals, task value, threshold policies), active hypothesis testing and multi-view selection for groups of people, search-versus-track switching rules, search games and escape behaviour of targets that hear the searcher, and open-source tools that score identity. **32 new entries (L1-L32).** Items already in the earlier catalogues are not repeated: the 56 viewpoint/scheduling entries V1-V56 (Ragi & Chong, Gans, Oh, Sommerlade & Reid, Natarajan, Le Ny Whittle index, Niño-Mora hiding targets, UniSaT, Cell-MB, void probability, ActiveMoCap, AD-VAT and others), the confirmation-logic entries (M-of-N, SPRT, van Keuk sequential track extraction, Koch & van Keuk resolution model, identity-management filters), and the acoustics and search-theory items (Bache, Glennie, Schedl, Doull, Parandekar, US Coast Guard, NPS hearing thresholds). They are mentioned only as "(earlier catalogue)".

Entry format: **Title**, authors, year, venue, link, code/licence. *Idea*. *Result*. *Verified*: what was read ("full text" means I read the numbers myself; "abstract only" means search summaries or the abstract). *Apply here*: how the drone's behaviour would change (rated High/Medium/Low). *Cost*: extra flight time and CPU. Flight-time costs are my estimates under stated assumptions: horizontal speed 4.5 m/s, yaw slew 45-90 deg/s (assumed, not measured), and 2 detection frames per second (the rate named in the earlier report). Numbers marked "my arithmetic" are not from a paper.

## 1. Radar and sensor-management practice: confirmation dwells, track-maintenance revisit rates, information-gain and task-value scheduling. Which rules transfer to a pan/tilt camera on a drone?

### Takeaway
Multifunction-radar practice gives four rules that map directly onto the camera. (1) A fresh detection gets an immediate confirmation look at the very next dwell. Its priority sits between search and track, and a track that misses is re-looked quickly before it is allowed to coast. (2) Revisit intervals are set per track from manoeuvre statistics and resolution (the van Keuk-Blackman law): fast or closely spaced targets get shorter revisits. (3) Information-driven scheduling matched a periodic scan that used about 13 times as many looks, and periodic scanning was the case that produced "which track is which" confusion. A non-myopic rule (look first at targets that are about to become invisible) halved track loss, from 22 % to 11 %. (4) Optimal sensor-scheduling policies have threshold structure. That justifies a three-band rule (report / look again / drop) whose thresholds depend on how often new targets are expected to appear.

### Cited Findings

**L1. Search and Track Scheduling for Multifunction Phased Array Radar** (MathWorks Radar Toolbox example; vendor documentation) — [example page](https://www.mathworks.com/help/radar/ug/search-and-track-scheduling-multifunction-phased-array-radar-system-2.html). *Idea*: a resource manager creates search, confirm and track jobs and executes them by priority and due time. *Rules (full text)*:
- Priorities are search 1000, confirm 2000 and track 3000.
- A confirm job is created after a search detection and scheduled for the next dwell at the detection's angle. The page says the confirmation beam is sent "immediately"; one dwell is about 6.67 ms.
- Track revisit is 0.5 s if range ≥ 50 km, otherwise 0.1 s. A track job that got **no detection is revisited in 0.1 s** so the target is not lost.
- Each time a track job pre-empts a search job, that search job's priority rises by 100, which prevents search starvation.
- The tracker uses `ConfirmationThreshold [2 3]` (conventionally 2 detections in 3 updates; the page does not define it) and `DeletionThreshold 5`.
- After the targets were found, the radar time split was about 80 % search and 20 % track.

A companion example adapts revisits to each track's properties instead of using one mode-based rate — [adaptive example](https://uk.mathworks.com/help/radar/ug/adaptive-tracking-of-manuevering-targets-with-managed-radar.html). *Apply here (High)*:
- (a) A new thermal candidate gets 2-3 more frames at the same bearing before the camera moves on (the confirm job).
- (b) When a reported person is missing from a frame where he was predicted, re-look within a short interval before letting his track coast. This is the radar form of the "verification glance".
- (c) Give the deferred loop/search task a priority that grows each time a confirm or verify look pre-empts it, so glances cannot eat the loop.

*Cost*: a confirm look is 1-1.5 s (2-3 frames); a verify re-look is 2-4 s including yaw there and back. CPU is negligible.

**L2. Dwell Time Optimization of Alert-Confirm Detection for Active Phased Array Radars** — E. H. Kim & J. Park, 2019, J. Electromagnetic Engineering and Science 19(2):107-114, DOI [10.26866/jees.2019.19.2.107](https://doi.org/10.26866/jees.2019.19.2.107) — [record](https://koreascience.kr/article/JAKO201932963400191.pub). *Idea*: two-step sequential detection. An "alert" uses a low threshold; a longer "confirm" dwell is triggered only by an alert, which limits false alarms. The dwell times and false-alarm probabilities of both steps are optimised under a total false-alarm budget and a maximum dwell per position, **as a function of the mean new-target appearance rate**. *Result*: alert-confirm "increases the maximum detection range even with a shorter frame time than that of uniform scanning" (abstract; no percentage given). *Verified*: abstract only. *Apply here (Medium)*: during the loop, run the detector at a lower "alert" threshold and spend a short confirm dwell only on alerts. Make the alert threshold depend on the expected arrival rate of undiscovered intruders: lower (more confirms) during the entry window, higher once the way-in watch suggests the crew is complete. *Cost*: about 1-2 s per alert; it replaces approaches, so it is time-neutral if alerts are rare.

**L3. Alert-Confirm Track Confirmation for Radar** — I. V. L. Clarkson & J. L. Williams, 2019 International Radar Conference (RADAR), Toulon, pp. 1-5, DOI 10.1109/RADAR41533.2019.171251 — [CSIRO summary](https://research.csiro.au/robotics/?p=7220); [IEEE](https://ieeexplore.ieee.org/document/9079021). *Idea*: tentative tracks form on an alert. **Only if the alert occurs within a specified range is the scan interrupted**, and the hypothesised target is briefly tracked with several track-confirmation dwells. It is confirmed when an IPDA track-quality metric exceeds a threshold. The policy is analysed and optimised with a "tracker operating characteristic" (confirmed-true-track probability versus false-track rate). *Result*: the figure compares track-while-scan with alert-confirm; no numbers on the summary page. *Verified*: summary page only. *Apply here (Medium)*: interrupt the loop only for candidates inside **confusion zones**, meaning within a gate of a reported person's last position or near the way-in. Elsewhere, let the loop's natural revisit confirm. Tune the number of confirm frames with the same operating-characteristic plot built from logged flights. *Cost*: as L2.

**L4. On Phased-Array Radar Tracking and Parameter Control** — G. van Keuk & S. S. Blackman, 1993, IEEE TAES 29(1):186-194, DOI 10.1109/7.249124 — [IEEE](https://ieeexplore.ieee.org/document/249124); [record](https://www.bohrium.com/paper-details/on-phased-array-radar-tracking-and-parameter-control/812459014846676994-2511). *Idea*: the "KBS" strategy chooses each track's revisit interval so that the predicted angular error stays at a set fraction (the "track sharpness" v0) of the beamwidth. It also optimises SNR and detection threshold and derives the minimum energy for track maintenance (abstract). *Formula (verified via L5, which restates it)*: v0 solves 1 + (β/2 + 2)·v0² − α·β·v0^2.4 = 0, with α = 0.4·f·(R·θbw·√Σ/Θ)^0.4. Here f is the update rate (1/T), R the range, θbw the half beamwidth, Θ the Singer manoeuvre standard deviation, Σ the manoeuvre correlation time, and β an SNR and false-alarm term ([Cox & van Rossum, eq. 3-4](https://arxiv.org/abs/2501.17873)). The revisit interval therefore scales with (resolution × √manoeuvre time / manoeuvre size)^0.4 and very steeply (about v0^2.4) with the required sharpness. *Verified*: formula from L5's full text; original paper not read. *Apply here (High, as a principle)*: give each reported or held person his own revisit deadline. It is shorter when he moves fast or stands close to another person, so "resolution" becomes the gap to the nearest crew member. A crew that bunches or starts running moves up the look queue. *Cost*: none; it reorders looks.

**L5. Split-Aperture Phased Array Radar Resource Management for Tracking Tasks** — P. B. Cox & W. L. van Rossum, accepted IEEE TAES 2025; arXiv [2501.17873](https://arxiv.org/abs/2501.17873). *Idea*: Q-RAM (quality-of-service resource allocation) over tracking tasks, with KBS as the quality model and an "adaptive fast traversal" solver. The authors note that Q-RAM plus KBS has much lower complexity than neural, entropy, nonlinear-optimisation or dynamic-programming allocators. *Result (full text)*:
- Update rates are chosen from 0.2-6 Hz.
- Utility is 1 at ≤ 1 mrad angular error and 0 at ≥ 3 mrad.
- "The KBS model requires an increased update frequency for fast maneuvering targets close by the radar to avoid target loss."
- Implemented in Python/NumPy/SciPy.

*Apply here (Medium)*: allocate look-seconds among crews and lone intruders by **marginal utility per second**, with a ramp utility on identity certainty (for example 0 below P = 0.6 and 1 above 0.95). Q-RAM's greedy marginal-utility ordering then decides which crew gets the next glance. *Cost*: CPU trivial for fewer than 10 tasks.

**L6. Sensor Management Using an Active Sensing Approach** — C. Kreucher, K. Kastella & A. O. Hero, 2005, Signal Processing 85(3):607-624 — [author PDF](https://chriskreucher.github.io/papers/2005SP.pdf). *Idea*: a particle filter over the joint multitarget density (number and states of targets). Each step it measures the cells with the highest expected Rényi divergence. *Result (full text)*:
- With three simulated targets, the managed scheme with 24 looks per step matched the periodic scan with about **312 looks** (about 13 times as efficient).
- In the periodic case "the non-managed scenario has confusion about which tracks correspond to which target as the covariance ellipses overlap".
- On 10 real vehicle trajectories that often came within one resolution cell, α = 0.5 lost no track in 50 runs, while α ≈ 1 and α = 0.1 lost tracks on several occasions.
- In a scenario where half the region is hidden every other step, **myopic scheduling lost track about 22 % of the time and non-myopic 11 %**. The non-myopic policy "prefers to measure those targets that will be invisible at the next time step".
- With 500 particles and 10 targets it ran about 10 % slower than real time on a 3 GHz PC.

*Apply here (High)*: two rules. (a) Concentrate looks on where people are; a fixed scan pattern is what produces overlapping-uncertainty identity confusion. (b) **Before turning away from a crew, or when a member is about to pass behind a panel row, spend the last look on the person who will be invisible next.** *Cost*: the rule is free. A particle filter over the joint density is heavy, but a Gaussian per-person version of the "who disappears next" test is trivial.

**L7. Hidden Markov Model Multiarm Bandits: A Methodology for Beam Scheduling in Multitarget Tracking** — V. Krishnamurthy & R. J. Evans, 2001, IEEE Trans. Signal Processing 49(12):2893-2908 — [dblp](https://dblp.org/rec/journals/tsp/KrishnamurthyE01); [Melbourne record](https://findanexpert.unimelb.edu.au/scholarlywork/247908-hidden-markov-model-multiarm-bandits--a-methodology-for-beam-scheduling-in-multitarget-tracking). *Idea*: beam scheduling posed as a multi-armed bandit whose arms are hidden Markov models. It has a finite-dimensional optimal solution via the Gittins index, with optimal and suboptimal ways of computing the index (abstract). *Verified*: abstract only. *Apply here (Medium)*: compute offline a priority index per person for a small hidden state (working / walking / lying flat / gone) and look at the highest index. The plain-bandit assumption that an unwatched person's state is frozen is wrong here; the restless versions are in the earlier catalogue (V16-V18). *Cost*: table lookup.

**L8. Structured Threshold Policies for Dynamic Sensor Scheduling: A POMDP Approach** — V. Krishnamurthy & D. V. Djonin, 2007, IEEE Trans. Signal Processing 55(10):4938-4957 — [dblp](https://dblp.dagstuhl.de/rec/journals/tsp/KrishnamurthyD07.html). Also **"Optimal Threshold Policies for Multivariate POMDPs in Radar Resource Management"** (same authors, 2009) — [researchr](https://researchr.org/publication/KrishnamurthyD09/bibtex); book treatment in [Krishnamurthy, *Partially Observed Markov Decision Processes*, ch. "POMDPs in controlled sensing and sensor scheduling"](https://www.cambridge.org/core/books/abs/partially-observed-markov-decision-processes/pomdps-in-controlled-sensing-and-sensor-scheduling/ECF4CA460C0F077FAC987F58A1FBF4BB). *Idea*: under monotone-likelihood-ratio (TP2) conditions on dynamics, observations and costs, the optimal choice of measurement has a **threshold structure in the belief**. Stochastic approximation finds the best threshold policy (abstracts). *Verified*: abstracts only. *Apply here (High, as justification)*: for a held candidate with belief p = P(new, not yet reported), a policy of the form "report if p ≥ p_hi, drop if p ≤ p_lo, otherwise take another look (glance, hold or sideways move)" is the structurally right family. Tune p_lo and p_hi by stochastic approximation in the simulator rather than by hand. *Cost*: CPU none; tuning offline.

**L9. Optimal Search: A Practical Interpretation of Information-Driven Sensor Management** — F. Katsilieris & Y. Boers (an IEEE-style listing adds H. Driessen), FUSION (year believed 2012, not re-checked) — [Twente record](https://research.utwente.nl/en/publications/8f394265-81f1-44f8-bab9-e76993a2e5df). *Idea*: when searching for a target, the action maximising the expected KL divergence is the same as the action maximising detection probability. A companion paper argues that information-driven criteria are justified by uncertainty reduction ([Aoki, Bagchi, Mandal & Boers, "A theoretical look at information-driven sensor management criteria"](https://research.utwente.nl/en/publications/a-theoretical-look-at-information-driven-sensor-management-criter/)). *Verified*: abstracts only. *Apply here (Medium)*: for the pure-search part of the mission a simple "point where P(detect a new person) is highest" rule loses nothing against information rewards. Reserve information or decision-theoretic scoring for identity decisions. *Cost*: none.

**L10. Sensor Management: Past, Present, and Future** — A. O. Hero & D. Cochran, 2011 survey (IEEE Sensors Journal; volume and pages not re-checked) — [arXiv 1109.2363](https://ar5iv.arxiv.org/html/1109.2363). *Idea*: survey of myopic and non-myopic, information-driven and task-driven sensor management, including radar beam scheduling. *Verified*: title and listing only. *Apply here (Low)*: background reference.

### Inferences
- **Radar rule set translated (synthesis).** Treat the camera like a multifunction radar with three job types: search (loop / unsearched patches) < confirm (new candidate) < verify (re-look at a reported person who may be confused with a held candidate). Each job has a due time, and deferred search priority ages up (L1). The confirm look happens on the next frames, never "later in the loop" (L1-L3). A missed reported person gets one fast re-look before his track coasts (L1). Revisit deadlines are per person and shrink with speed and with closeness to a neighbour (L4-L5). The last look before leaving a crew goes to whoever will be invisible next (L6).
- **A KBS-like revisit deadline for people (my arithmetic, illustrative).** With a constant-velocity tracker, the predicted 1σ position error after T seconds unseen is about √(σp0² + σv²·T²). Require it to stay below half the gap d to the nearest other person (the fraction 0.5 is my choice; the radar "track sharpness" value was not verified here). With σp0 = 0.3 m and a working person (σv ≈ 0.3 m/s, assumed):
  - d = 2 m allows T ≈ 3.2 s unseen;
  - d = 1 m allows only T ≈ 1.3 s;
  - a runner (σv ≈ 2 m/s) at d = 2 m allows T ≈ 0.5 s.

  So a 2-4 s glance away is safe for a crew working ≥ 2 m apart. It is not safe for people within about 1 m of each other or for people who are moving fast. Those cases need a continuous hold, or else acceptance that identity must be rebuilt from count logic afterwards.
- **Why "information-driven" beat periodic in L6 is relevant to identity.** The only paper here that comments on identity found that scanning without regard to the beliefs let covariance ellipses grow until they overlapped, which created confusion. That is the mechanism behind "a reported person's track jumps to an adjacent new person" after the drone has been away.
- **Confirm-threshold schedule (from L2).** The optimal alert threshold depends on the new-target arrival rate. That argues for time-varying detection thresholds tied to the entry model: permissive with many confirm looks early, strict late.

### Gaps
- Exact numeric gains of alert-confirm (L2, L3) were not available. The full texts were not reachable.
- No source gives a camera-specific (rather than beam-specific) revisit law; the person-revisit numbers above are my arithmetic.
- The commonly quoted "typical" track-sharpness values could not be verified, so none is given.
- L7-L10 were read at abstract level only.

## 2. Active perception for occlusion: viewpoints that separate people in a group, angular separation, active multi-target tracking with a UAV, and reported gains in identity or counting metrics

### Takeaway
Still **no study reports IDF1, ID-switch or count gains from active viewpoint control for groups of people**. The new evidence is indirect but quantitative:
- **Multi-person view selection (ACTOR).** Planned views cut 3-D pose error by roughly 25-30 % against a fixed 90°-spread heuristic when only 3-4 views are allowed. The advantage nearly vanishes by 10 views. The task is declared finished once every person has been seen from at least two viewpoints.
- **Multi-aspect classification (Ji/Parr/Carin).** Adaptive stopping mattered more than look-ahead. Planning views reached 94.7 % against 90.7 % (myopic) and 86.1 % (fixed sampling) with about half the looks.
- **Formal basis.** Chernoff-style active hypothesis testing supports choosing the single most discriminating look, which is what a glance at a reported man's last spot is.
- **Occlusion-aware placement.** An occlusion-aware, diminishing-returns pixel objective gained 13.9 % in cluttered multi-actor scenes. A patent selects the viewpoint that maximises the end-to-end separation of partly hidden objects.

### Cited Findings

**L11. Domes to Drones: Self-Supervised Active Triangulation for 3D Human Pose Reconstruction (ACTOR)** — A. Pirinen, E. Gärtner & C. Sminchisescu, NeurIPS 2019 — [paper PDF](https://papers.nips.cc/paper_files/paper/2019/file/c3e4035af2a1cde9f21e1ae1951ac80b-Paper.pdf); code [github.com/sminchisescu-research/actor](https://github.com/sminchisescu-research/actor) (BSD-3-Clause per GitHub API; 0 stars, last push 2019). *Idea*: a deep-RL policy picks the next camera (azimuth, elevation) in CMU Panoptic multi-person scenes. People are matched across views by appearance models plus the Hungarian algorithm. **An "active-view" ends once each person's joints have been seen from at least two different viewpoints, or when the view budget is exhausted.** The reward includes the minimum covered fraction over people ([PDF](https://papers.nips.cc/paper_files/paper/2019/file/c3e4035af2a1cde9f21e1ae1951ac80b-Paper.pdf)). *Result (full text, Table 1, multi-person scenes, mean error in mm per joint)*:

| Views allowed | ACTOR | Max-Azim (views at 90°, 180°, 270° from the first) | Random |
|---|---|---|---|
| 3 | 281.5 | 375.8 | 469.9 |
| 4 | 201.0 | 288.4 | 316.1 |
| 10 | 122.1 | 128.6 | 188.3 |
| Auto-stop | 125.6 (8.84 views on average) | 132.0 (9.01) | 142.7 (9.34) |

An oracle using ground truth reached 94.5 with 6.67 views. The authors say the advantage is "most pronounced for complex multi-people scenes". A 9 cm Crazyflie drone proof of concept reconstructed two people after 5 chosen viewpoints, with 11.5 px reprojection error against 35.4 px using all 33 sampled views. Reviewers noted that ACTOR approaches Max-Azim at 10 cameras and that people were static within a "time-freeze" ([reviews](https://papers.nips.cc/paper/2019/file/c3e4035af2a1cde9f21e1ae1951ac80b-Reviews.html)). *Apply here (High for the rules, Low for the network)*:
- (a) **Hold-on-crew stopping rule**: hold or revisit until each crew member has been seen *separated* in at least two distinct looks (different times or viewpoints), or the per-crew budget runs out.
- (b) When only 1-3 extra views are affordable, choosing them matters most. A fixed "spread the views in azimuth" rule is the strong baseline, and its gap to a smarter planner closes as views accumulate.

*Cost*: the rules are free. Each new viewpoint costs a sideways move (see Inferences).

**L12. Nonmyopic Multiaspect Sensing With Partially Observable Markov Decision Processes** — S. Ji, R. Parr & L. Carin, 2007, IEEE Trans. Signal Processing 55(6):2720-2730, DOI 10.1109/TSP.2007.893747 — [author PDF](https://sji.soc.uconn.edu/papers/POMDP_TSP.pdf); [Duke record](https://scholars.duke.edu/individual/pub703221). *Idea*: the target's appearance depends on aspect angle (a hidden Markov state). Each action chooses the next relative orientation (and sensor sub-band). The POMDP policy decides both where to look next and **when to stop and classify**. A "reset" variant handles many targets under a finite sensing budget: it "stops sensing early" on hard cases and moves to the next target, trading errors on hard targets for more targets handled. *Result (full text)*:
- A myopic look-picker with an adaptive stopping criterion was "significantly" better than the same picker with a fixed number of looks ("this adaptive stopping is important").
- The POMDP was slightly better than myopic-with-stopping at equal average looks, with the advantage growing as the misclassification cost rises.
- Choosing both angle and sub-band, correct classification was 94.72 % (POMDP), 90.72 % (myopic, 4 actions) and 86.11 % (fixed-sampling HMM), with the POMDP using "almost half the number of actions".
- Policy lookup was essentially instantaneous (PBVI offline; 25 states, 15 actions, 25 observations). The myopic method took 0.02 s CPU per action.

*Apply here (High)*: end crew holds and repeated looks by a **posterior-threshold stopping rule**, not a fixed hold time. Cap the time per crew (the reset idea) and move on once the expected gain per second falls below that of searching. Viewpoint changes are the action that pays when one aspect is ambiguous. *Cost*: CPU none at run time if the policy is precomputed offline over a coarse belief grid.

**L13. Active Sequential Hypothesis Testing** — M. Naghshvar & T. Javidi, 2013, Annals of Statistics 41(6):2703-2738, DOI 10.1214/13-AOS1144 — [arXiv 1203.4626](https://arxiv.org/abs/1203.4626); [Project Euclid PDF](https://projecteuclid.org/journals/annals-of-statistics/volume-41/issue-6/Active-sequential-hypothesis-testing/10.1214/13-AOS1144.pdf). *Idea*: the generalisation of Chernoff's 1959 "sequential design of experiments": choose which experiment (here, which look) to perform next and when to stop and declare a hypothesis. Lower bounds come from dynamic programming; two heuristic action-selection policies are analysed. The first is asymptotically optimal as the penalty for a wrong declaration grows; the second is optimal only in limited settings such as noisy dynamic search (abstract). *Verified*: abstract only. *Apply here (High, as the decision rule for idea 1)*: the hypotheses are H0 "held figure is a new person (reported man A is still at his spot)" and H1 "held figure is A". Candidate looks are (i) a glance at A's predicted spot, (ii) another look at the held figure, and (iii) a sideways move. Pick the look whose predicted outcome distributions differ most between H0 and H1 (largest expected KL divergence), and stop at a posterior threshold (with L8 thresholds). *Cost*: CPU trivial for two hypotheses and three actions.

**L14. Greedy Perspectives: Multi-Drone View Planning for Collaborative Perception in Cluttered Environments** — K. Suresh, A. Rauniyar, M. Corah & S. Scherer, arXiv [2310.10863v3](https://arxiv.org/html/2310.10863v3) (2024; venue not stated on the page). *Idea*: score drone views of several moving actors by **per-face pixel density**, rendered with an OpenGL rasteriser over a 2.5-D height map and cylinder actors, so obstacles and other actors occlude. Each face's reward is the **square root** of its summed pixel density (diminishing returns), which makes the objective monotone submodular, so greedy gets at least 50 % of optimal. *Result (full text)*: sequential greedy beat a formation planner by +11 % (Merge), +12 % (Corridor) and +20 % (Forest); 13.9 % on average over these cluttered scenes. It was about −2 % in open scenes. **No identity or tracking metric**; real-time operation is future work. *Apply here (Medium)*: for candidate yaws or positions, render the crew as cylinders (plus the panel rows) and score Σ_person √(unoccluded pixels). The square root prefers views where every member is partly visible over views where some members are large and others hidden, which is what separation needs. *Cost*: a handful of 5-cylinder renders per decision, probably milliseconds on CPU (my assessment).

**L15. Control apparatus, object detection system, object detection method and program** — Toyota Motor Corp., US patent [US10957067B2](https://patents.google.com/patent/US10957067B2/en) (priority 2018, granted 2021-03-23). *Idea*: when an object is partly shielded by others, evaluate candidate sensor viewpoints by extracting a distance image for each. Pick the viewpoint with **"the longest distance between both ends"** of the target objects, or with the largest distance between the axis of the unrecognised object and those of recognised ones. It is claimed to reduce sensor movements and detection time; no quantitative results. *Verified*: description read (claims section truncated). *Apply here (Medium)*: an engineering precedent for idea (3). Score candidate positions by the predicted image-space spread of the crew's end members (equivalently, by how close the crew's long axis is to perpendicular to the line of sight). *Cost*: CPU trivial; flight cost as for any sideways move.

**L16. Coordinate-Aligned Multi-Camera Collaboration for Active Multi-Object Tracking** — Z. Fang et al., 2022, arXiv [2202.10881](https://arxiv.org/abs/2202.10881v1). *Idea*: cameras adjust their poses collaboratively to maximise **coverage** of targets, trained by centralised multi-agent RL in a 3-D virtual environment with global plus local reward terms (search summary). *Verified*: abstract only; no identity metric found. *Apply here (Low)*: shows the learned route exists but measures coverage only.

**Supporting findings**
- Kreucher et al. (L6) give the only explicit statement found linking scheduling to identity: periodic scanning produced "confusion about which tracks correspond to which target as the covariance ellipses overlap", while belief-driven looks kept ellipses tight — [PDF](https://chriskreucher.github.io/papers/2005SP.pdf).
- A December 2024 multi-drone, multi-actor capture planner notes that earlier multi-drone systems "often fail to account for multi-view consistency" under occlusion (abstract only) — [CoCap, arXiv 2412.20695](https://arxiv.org/html/2412.20695v1).
- A search for "active camera viewpoint planning … identity switches" found no paper that reports ID-switch reductions from viewpoint control. Greedy Perspectives, CoCap, Casao et al. (earlier catalogue) and Tallamraju et al. (earlier catalogue) were the nearest hits.

### Inferences
- **Concrete rule for idea (1), the verification glance (my arithmetic with assumed rates).** Assume a glance at reported man A's predicted spot detects him with P_D = 0.7 if he is still standing there, and that a false detection there has P_FA = 0.05.
  - A detection multiplies the odds of "held figure is new" by 14. A miss divides them by about 3.2.
  - From even odds, the glance cuts the expected error on that candidate from 0.50 to 0.175: one glance is worth about 0.33 avoided mistakes.
  - If A was last seen lying flat (P_D ≈ 0.3), a miss divides the odds by only 1.36. The expected error falls only to 0.375, worth about 0.13 mistakes.
  - The expected information per glance is 1.50 nats (standing) against 0.32 nats (lying), so by the L13 criterion the glance is the right look **when A is likely visible**. When A is likely hidden, a sideways move or an extra look at the held figure is the better experiment.
  - Do the glance at once: the per-person revisit deadline in Q1 is about 1-3 s for close, working people.
  - If A's spot and the held figure fit in one footprint, choose that yaw; the glance is then free.
- **Concrete rule for idea (2), hold on a crew.** Use L11's stopping rule: each member seen separated in at least two distinct looks or viewpoints. Use L12's adaptive stopping: release when every member's identity posterior is outside the [p_lo, p_hi] band of L8, and cap the per-crew hold (L12's reset). Use L6's exit rule: the last look goes to whoever will be hidden next.
- **Concrete rule for idea (3), the sideways move.** Score candidate stand-off positions on the circle at the current range by the end-to-end image separation of the crew (L15) or by Σ√(unoccluded pixels) (L14). The earlier catalogue's perpendicular-to-long-axis rule is the closed form. ACTOR's Max-Azim baseline (L11) supports a fixed "next view 90° around" when no better estimate exists.
- **Flight cost of a sideways move (my arithmetic).** Moving around the crew at constant range R takes an arc of R·Δθ. At R = 60 m: 31 m for 30° (about 7 s at 4.5 m/s), 47 m for 45° (about 10.5 s), 94 m for 90° (about 21 s). At R = 45 m, 45° costs about 8 s. Keeping the range constant keeps the hearing exposure unchanged. A chord is shorter (85 m for 90° at 60 m) but brings the drone to 42 m from the crew.
- **Expected size of the gain.** In both quantitative studies (L11, L12) the planned-view gain is largest when few extra looks are affordable and shrinks as looks accumulate. That matches a 6-minute mission with 3-5 person crews: the first one or two well-chosen looks per crew are worth far more than a long hold.

### Gaps
- No IDF1, ID-switch or head-count result for active viewpoint control of people was found; L11 measures pose error, L12 classification and L14 view reward.
- L13 and L16 were read at abstract level. The P_D and P_FA values in the glance arithmetic are assumptions to be replaced by logged night statistics.
- No thermal-specific multi-person view-selection study was found.

## 3. Search versus track under a time limit: when to stay with known people and when to search for new ones

### Takeaway
Two closed-form or low-cost switching rules exist for a gimballed camera on one UAV.
- **Skoglar et al.** compare a "new-target search" rate against a per-target "re-find/track" rate, both in comparable units, with a single knob. Their results show the trade-off: search-heavy found 5 of 5 targets but let known ones drift; balanced found 4 of 5; track-heavy found 3 of 5.
- **Pitre et al.** price search and track by information value and replan on random events.

Decision-time analyses (Chung & Burdick) and false-positive search theory (Kress et al.) frame each held candidate as a decision with an expected time-to-decision. Aerial-survey simulations show the cost of *blind* revisits of moving targets: re-imaging the same ground inflated the count of one moving animal from 1.1 (no overlap) to 3.2 (60 % overlap).

### Cited Findings

**L17. Road Target Search and Tracking with Gimballed Vision Sensor on an Unmanned Aerial Vehicle** — P. Skoglar, U. Orguner, D. Törnqvist & F. Gustafsson, 2012, Remote Sensing 4(7):2076-2111, DOI 10.3390/rs4072076 — [MDPI full text](https://www.mdpi.com/2072-4292/4/7/2076) (open access). *Idea*: a high-level planner with three modes: new-target search, tracking, and known-target search (re-finding a target that left the view). *Rules (full text, Algorithm 1)*:
- If a new target is detected in the frame, track it immediately for a fixed number of steps, then re-decide.
- Otherwise score new-target search as μ0R0 = m·ν/(m·ν·τ + L). Here m is the expected number of undiscovered targets, ν the search speed, τ a mode-transition time and L the total road length still to search.
- Score each known target j as μjRj = (τ + 4·tr[Pj]xy/ν)^-1 · (1 − e^(−αp·tr[Pj]xy)), where Pj is its position covariance.
- Take the maximum; αp sets the balance.

*Result (simulation, 5 targets, urban roads)*:
- αp = 10^-6 (search-heavy): "all five targets … discovered", but known targets' uncertainty grows because they are not revisited.
- αp = 0.002: four of five discovered.
- αp = 0.1: three of five, two of them found only because they were near the followed target.
- Tracking three targets at once was feasible; four was "challenging".
- No real-flight metrics.

*Apply here (High)*: the decision "glance at / return to crew j, or keep flying the loop" can use exactly this pair of rates:
- m comes from the entry model (crew size seen at the way-in minus people reported).
- L is the remaining unsearched area; ν is the search rate in area per second.
- τ is the slew-plus-settle time of a glance; tr(Pj) comes from the person's track.

As m falls towards zero (the way-in count is accounted for), re-looks at known people win automatically. *Cost*: CPU trivial; tuning αp offline.

**L18. UAV Route Planning for Joint Search and Track Missions — An Information-Value Approach** — R. R. Pitre, X. R. Li & R. Delbalzo, 2012, IEEE TAES 48(3):2551-2565 — [IEEE record](https://www.infona.pl/resource/bwmeta1.element.ieee-art-000006237608); dissertation "An Information Value Approach to Route Planning for UAV Search and Track Missions", Univ. New Orleans 2011 — [record](https://scholarworks.uno.edu/td/1403). *Idea*: one metric values the information gathered on new and on previously detected targets ("conflicting objectives of detecting new targets and monitoring previously detected targets"). The planning horizon is derived for plan updates triggered by **Poisson random events**; particle swarm optimisation (abstracts). *Verified*: abstracts only (dissertation PDF refused automated access). *Apply here (Medium)*: replan on events (new detection, person lost, held candidate created) rather than on a fixed clock, with a horizon matched to the expected time between such events. *Cost*: PSO is too heavy on board; the event-triggered replanning idea is free.

**L19. Analysis of Search Decision Making Using Probabilistic Search Strategies** — T. H. Chung & J. W. Burdick, 2012, IEEE Trans. Robotics 28(1):132-144, DOI 10.1109/TRO.2011.2170333 — [dblp](https://dblp.dagstuhl.de/rec/journals/trob/ChungB12.html); ICRA 2007 precursor "A Decision-Making Framework for Control Strategies in Probabilistic Search" — [Caltech record](https://authors.library.caltech.edu/records/k53vp-a7m53). *Idea*: the objective is the **expected time until a decision** ("target is here" or "target absent"), with Bayesian updates that include false positives and false negatives, closed-form expressions and analytic bounds. *Result*: a secondary summary says adaptive strategies such as "saccadic" search (jump to the most likely cell) substantially reduce expected time to decision versus non-adaptive sweeps, and that myopic search performs well — [summary](https://www.bohrium.com/paper-details/analysis-of-search-decision-making-using-probabilistic-search-strategies/813368337894473728-2461). *Verified*: abstract and secondary summary only. *Apply here (Medium)*: score each pending identity decision by its expected time to decision under each look, and spend time where a decision is closest to being made.

**L20. Optimal Discrete Search with Imperfect Specificity** — M. Kress, K. Y. Lin & R. Szechtman, 2008, Mathematical Methods of Operations Research 68(3):539-549, DOI [10.1007/s00186-007-0197-2](https://link.springer.com/doi/10.1007/s00186-007-0197-2) — [RePEc](https://ideas.repec.org/a/spr/mathme/v68y2008i3p539-549.html). *Idea*: discrete search where the sensor can give **false positives** (earlier theory allowed only missed detections), minimising expected search time. *Verified*: abstract only. *Apply here (Low-Medium)*: the formal model for "investigate a doubtful cue or keep searching" when cues can be false.

**L21. The Eye and the Fist: Optimizing Search and Interdiction** — M. Kress, J. O. Royset & N. Rozen, 2012, European J. Operational Research 220(2):550-558 — [RePEc](https://ideas.repec.org/a/eee/ejores/v220y2012i2p550-558.html); [NPS record](https://calhoun.nps.edu/entities/publication/eb34129f-e3a4-4bc9-a87e-0152baf6027d). *Idea*: a stochastic dynamic program for an airborne sensor plus an interceptor. The optimum is intractable; a simple heuristic intercepts at least 60 % as many hostile objects as the optimal policy in maritime case studies (abstract). *Apply here (Low)*: evidence that simple index-like heuristics capture most of the value in search-and-act problems.

**L22. On the Move: Influence of Animal Movements on Count Error During Drone Surveys** — E. A. Schultz et al. (7 authors), 2024, Ecology and Evolution 14:e70287, DOI [10.1002/ece3.70287](https://doi.org/10.1002/ece3.70287) — [PMC11439628](https://pmc.ncbi.nlm.nih.gov/articles/PMC11439628/) (full text read via Europe PMC). *Idea*: an agent-based simulation of one moving animal under six drone patterns: lawnmower with 60/40/20/0 % image overlap, belt transect, and systematic points. *Result (full text)*:
- A lawnmower with 0 % overlap was least biased: 1.1 ± 0.6 animals counted for 1 true animal, with 73.2 % of runs exactly correct.
- With 20 / 40 / 60 % overlap the counts were 1.4 ± 0.9 / 1.9 ± 1.4 / 3.2 ± 2.7, and the exactly-correct rate fell to 63 % / 45.7 % / 33.6 %.
- With 60 % and 40 % overlap the average count and its variability "nearly" doubled as animal speed rose from 2 to 10 m/s (random and biased walks).
- Transects and systematic points tended to omit the animal (0.2 and 0.4 counted).
- "Flight pattern was the most important variable influencing count accuracy."

*Apply here (High, as a warning)*: every loop pass over ground where a reported person may have moved is a chance to double-report him. Blind re-coverage is the duplicate generator. Revisits of such ground should either carry identity (a verification look linked to the reported track) or suppress new reports there unless a count check passes, for example more people seen at once than were reported. *Cost*: none (a reporting rule).

**Supporting findings**
- An aerial-survey review classes errors as non-detection, counting error ("inaccurate enumeration of group size") and misidentification. It reports that nearly three quarters of the methods literature addresses non-detection, while group-size counting error is studied far less (search summary) — [Davis et al. 2022, Ecology and Evolution](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC8931709/).
- Ji, Parr & Carin's "reset" POMDP (L12) is the classification analogue of the search-or-track switch: under a finite budget it stops early on a hard target and moves on — [PDF](https://sji.soc.uconn.edu/papers/POMDP_TSP.pdf).

### Inferences
- **Skoglar's rule (L17) in the patrol's terms (synthesis).** Search value per second ≈ m·ν/(m·ν·τ + L_remaining). Glance or track value for person j ≈ (τ_glance + 4·tr(Pj)/ν_slew)^-1·(1 − e^(−α·tr(Pj))). Add a third option for held candidates: the expected mistakes avoided per second of a verify look (Q2 arithmetic: about 0.33 mistakes per 2-4 s when the reported man is likely visible). These three rates can be compared directly when all are expressed as expected mistakes avoided per second. The searched-area score enters as a small value per square metre of new coverage.
- **Mission-time budget (my arithmetic).** With 2-4 s per glance and at most about 10 held candidates in a bad mission, glances cost at most about 40 s of 360 s. One 45° sideways move per 3+ crew costs about 10 s. A crew hold capped at about 15-20 s adds the rest. Two crews with full treatment come to roughly 60-80 s, which would have to come out of the late "unsearched patches" phase, the part of the mission that adds the least.
- **Time-varying balance.** The expected number of undiscovered intruders m is high during the entry window and low after the way-in watch has seen the crew enter. Skoglar's rule then tilts automatically from search towards verification later in the mission, and Kim & Park's appearance-rate result (L2) tilts the confirm thresholds the same way.

### Gaps
- No search-and-track paper uses identity or count error as its objective; L17 counts targets discovered, L18 is abstract-level.
- L19 and L20 numbers are unverified (abstract or secondary summary only).
- L22 simulates one animal; no multi-animal or crew double-count study was found.

## 4. Methods that use the targets' reaction to the observer (noise, being heard) when planning stand-off distance, approach direction and re-search

### Takeaway
No planner models humans hearing a drone (as in the earlier catalogue). Three new sources give usable rules.
- **Escape-behaviour meta-analysis.** Approach speed (r = 0.38) and directness of approach (r = 0.29) each increase flight-initiation distance. Distance to refuge has the largest effect (r = 0.43).
- **Drone approach trials on birds.** Overhead (vertical) approaches triggered reactions where oblique approaches at 20-60° did not; speed, colour and repetition had no measurable effect.
- **Expanding-area (flaming datum) search theory.** After a target knowingly flees, the best possible re-find probability is 1 − exp(−VW/(πU²τ)). It falls with the delay τ before the search starts and with the square of escape speed U.

An expired patent adds azimuth-dependent acoustic signatures as a path-planning input (a 3 dB example).

### Cited Findings

**L23. Fear in Animals: A Meta-Analysis and Review of Risk Assessment** — T. Stankowich & D. T. Blumstein, 2005, Proc. R. Soc. B 272:2627-2634 — [PMC1559976](https://pmc.ncbi.nlm.nih.gov/articles/PMC1559976); [lab PDF](https://blumsteinlab.eeb.ucla.edu/wp-content/uploads/sites/104/2017/05/Stankowich_etal_2005.pdf). *Result (full text, Table 1)*: effect sizes on flight-initiation distance:

| Factor | r | Studies | Notes |
|---|---|---|---|
| Predator speed | 0.38 | 10 | Reptiles 0.67 |
| Directness of approach | 0.29 | 11 | |
| Predator size | 0.34 | 7 | |
| Distance to refuge | 0.43 | 17 | Largest effect |
| Group size | about −0.01 overall | | Fish tolerate closer approach in larger schools; other taxa flee from farther in larger groups |

Experience with predators also amplifies perceived risk. *Apply here (Medium; transfer from animals to people is unverified)*: viewpoint changes near a crew should be slow and **tangential** (constant range), never a direct approach. Expect crews working far from their way-out (the fence hole) to react earlier than those near it, so the stand-off can be tighter near the hole and must be wider deep inside the park. *Cost*: none (a choice of geometry and speed).

**L24. Approaching Birds with Drones: First Experiments and Ethical Guidelines** — E. Vas, A. Lescroël, O. Duriez, G. Boguszewski & D. Grémillet, 2015, Biology Letters 11:20140754 — [PMC4360097](https://pmc.ncbi.nlm.nih.gov/articles/PMC4360097); [BOU summary](https://www.bou.org.uk/of-drones-and-birds/). *Idea and result*:
- 204 approach flights on mallards, flamingos and greenshanks, varying colour, speed (2-8 m/s) and approach angle (20°, 30°, 60°, 90° from horizontal; 90° means descending from directly above).
- Speed, colour and repeated flights had no measurable effect.
- Birds reacted more to vertical approaches: mallards showed no reaction at 20-60° but reacted in 8 of 9 cases at 90°, at 4-8 m.
- 80 % of flights reached 4 m from unaffected birds.

*Verified*: from search summaries of the paper; the full text was not read. *Apply here (Medium, animal evidence)*: never overfly or descend onto a crew to separate it. Lateral viewpoint changes at constant height are the low-reaction option, which favours idea (3) over a closer or overhead look. *Cost*: none.

**L25. Expanding Area Search Experiments** — A. R. Washburn, 1980, Naval Postgraduate School report NPS55-80-017 — [PDF](https://archive.org/download/expandingareasea00wash/expandingareasea00wash.pdf); [OCR text](https://archive.org/stream/expandingareasea00wash/expandingareasea00wash_djvu.txt). Related: R. Hohzaki & A. Washburn, Military Operations Research 6(4) (flaming-datum problem; read only via a search snippet, which describes the detection rate at time t as effort divided by the area of the expanding circle) — [NPS PDF](https://calhoun.nps.edu/bitstream/handle/10945/38405/Washburn_MORV6N4.pdf?sequence=1). *Idea*: an evader who knows he was detected at time 0 flees at speed U. The searcher (speed V, sweep width W) starts after a delay τ and searches the expanding "farthest-on circle". *Formula (Coggins, as reported; the OCR is garbled and this reconstruction matches the expanding-area derivation)*: P_detect(t) = 1 − exp[−(V·W/(π·U²))·(1/τ − 1/t)]. *Result*: in human-subject game experiments the formula was "an imperfect but reasonably good approximation" when the evader is evasive. Good searcher tactics: stay inside the farthest-on circle, go at top speed, keep a large turning radius. Good evader tactics: a random direction at top speed, sometimes pausing. *Apply here (High)*: re-search a scattered crew **immediately**, inside the farthest-on circle around where they were heard. The value of re-searching falls quickly with delay (see Inferences). *Cost*: CPU trivial.

**L26. A Helicopter Versus Submarine Search Game** — J. M. Danskin, 1968, Operations Research 16(3):509-517 — [INFORMS](https://pubsonline.informs.org/doi/abs/10.1287/opre.16.3.509); [RePEc](https://ideas.repec.org/a/inm/oropre/v16y1968i3p509-517.html). *Idea*: a zero-sum game in which helicopters with dipping sonar search for a submarine that was sighted shortly before and is escaping at a known maximum speed (cookie-cutter detection). The helicopters "should, generally speaking, spiral inward in the relative speed circle" (abstract and review snippets). A 2018 follow-up in the same framework found that disjoint dips are not necessarily optimal — [Ben Yoash, Atkinson & Kress, Military OR 2018](https://faculty.nps.edu/mkress/docs/MilOR2018.pdf). *Verified*: abstract and snippets only. *Apply here (Low-Medium)*: when re-searching scattered people, use a spiral that keeps pace with the growing farthest-on circle, not a return to the original spot.

**L27. Flight Path Planning to Reduce Detection of an Unmanned Aerial Vehicle** — Honeywell International, US patent [US7970532B2](https://patents.google.com/patent/US7970532B2/en) (filed 2007, granted 2011, expired; DARPA contract). *Idea*: the planner uses points of interest (observers), terrain, and acoustic, threat, flora and weather databases. It reduces detection by proximity, visual cues (silhouette against terrain rather than sky, tree lines), acoustic cues (**noise as a function of azimuth and polar angle relative to the listener**, masking by tree lines) and infrared cues (airframe shields the exhaust). *Result*: an illustrative example gives about 58 dBA at a 60° azimuth against about 55 dBA at 15°, a 3 dB difference; not a field test. *Apply here (Low-Medium)*: if the drone's noise is directional (front/back versus side), choose the heading during sideways moves so the quieter aspect faces the crew. Prefer paths that keep inverter stations or panel tables between the drone and the crew as masking. A 3 dB change shrinks a noise-limited hearing radius by about 30 % under the inverse-square model in the earlier catalogue. *Cost*: none if heading is free; small if the route bends.

### Inferences
- **How fast re-search loses value (my arithmetic with L25's formula; W and U assumed).** Take V = 4.5 m/s and an effective thermal sweep width W = 60 m for a standing or running person.
  - Running (U = 3 m/s): V·W/(π·U²) ≈ 9.6 s. The best achievable re-find probability is about 0.85 if the search starts within 5 s, 0.62 after 10 s and 0.27 after 30 s.
  - Brisk walking (U = 1.5 m/s): about 0.98, 0.72 and 0.47 after 10, 30 and 60 s.

  The fenced site bounds the circle, so late values are underestimates. People who lie flat shrink W sharply, so for hiders the formula overestimates. **Rule: an immediate, short re-search of the farthest-on circle beats a later sweep. After about 30 s a runner is better left to the loop.** Anyone re-found inside the farthest-on circles of several unseen crew members is identity-ambiguous. Report him only if a count check shows more people than were already reported (ties into L22).
- **Approach geometry (synthesis of L23, L24, L27 and the earlier catalogue).** Change viewpoint by moving tangentially at constant range and height, slowly near the crew. Never fly towards or over it, and present the quiet acoustic aspect. This makes idea (3) the lowest-reaction way of buying new evidence, while a closer look is the highest-reaction way.
- **Refuge effect.** If intruders behave like the meta-analysed prey, crews deep inside the park (far from the hole) will freeze, lie flat or run at longer range than crews near the hole. Verification looks deep inside the park should therefore be glances from stand-off rather than repositioning moves. This is speculative: no human data.

### Gaps
- No human data on noticing or reaction distance to small drones versus approach speed, direction or height was found (animals only).
- L24 details come from secondary summaries; L25's formula is a reconstruction from garbled OCR (consistent with theory); L26 is abstract-level.
- No planner combines acoustic detectability with multi-person identity or counting.

## 5. Open-source planners and benchmarks with UAV multi-person tracking and identity metrics

### Takeaway
**No open benchmark combines active camera or UAV control with person identity metrics.** The closest usable pieces:
- **Stone Soup** (MIT): sensor managers with pluggable reward functions and an RL example, and SIAP identity metrics (ID completeness, correctness, ambiguity, rate of track-number change, longest track segment) plus CLEAR MOT and OSPA. Its targets are points, so there is no imaging or occlusion.
- **MATE** (MIT): rotating/zooming camera agents against evasive targets, scored by coverage.
- **ACTOR** (BSD-3): multi-person view selection on CMU Panoptic.
- **gym-unrealcv** and **UnrealZoo** (Apache-2.0): photo-realistic embodied tracking environments.

The earlier catalogue's AD-VAT / distraction-robust tracking code (MIT) and the MOT scoring tools are not repeated.

### Cited Findings

**L28. Stone Soup** (UK Dstl tracking framework) — [github.com/dstl/Stone-Soup](https://github.com/dstl/Stone-Soup), **MIT** licence per GitHub API (691 stars, pushed 2026-12-07). *Contents*:
- Sensor managers: the base manager tries every sensor/action configuration and keeps the maximum reward; a greedy variant handles each sensor in isolation — [sensor managers](https://stonesoup.readthedocs.io/en/v1.9.1/stonesoup.sensormanager.html).
- Actionable sensors: for example, a radar's dwell centre is an actionable property, so an action is "point here".
- Reward functions: `UncertaintyRewardFunction` picks the look that gives the largest drop in the Frobenius norm of track covariances — [tutorial](https://stonesoup.readthedocs.io/en/v1.9/auto_tutorials/sensormanagement/01_SingleSensorManagement.html). There are also field-of-view-interaction and area-of-interest rewards, which can be multiplied or switched — [FOV example](https://stonesoup.readthedocs.io/en/latest/auto_examples/sensormanagement/fov_interaction.html); [AOI example](https://stonesoup.readthedocs.io/en/v1.9/auto_examples/sensormanagement/area_of_interest_sensor_management.html).
- A Deep-Q-Network sensor-manager example — [RL example](https://stonesoup.readthedocs.io/en/v1.2/auto_examples/Reinforcement_Learning_Sensor_Manager.html).
- Metric generators: track-to-truth, OSPA, PCRB, uncertainty and CLEAR MOT — [metrics docs](https://stonesoup.readthedocs.io/en/latest/stonesoup.metricgenerator.html). The source defines `SIAPMetrics` and `IDSIAPMetrics`, including "SIAP ID Completeness", "SIAP ID Correctness", "SIAP ID Ambiguity", "SIAP Rate of Track Number Change" and "SIAP Longest Track Segment" — [source](https://github.com/dstl/Stone-Soup/blob/main/stonesoup/metricgenerator/tracktotruthmetrics.py).

*Apply here (High for offline prototyping)*: model the drone camera as an actionable sensor (yaw plus position), the crew as point targets with a merged-measurement model, and the glance/hold/sideways policies as custom reward functions. Score them with the SIAP identity metrics and the rate of track-number change, which is the closest standard proxy for "reported twice". It is Python and CPU-only. *Limits*: no image formation, so occlusion must be scripted. Commercial use is fine under MIT.

**L29. MATE: Benchmarking Multi-Agent Reinforcement Learning in Distributed Target Coverage Control** — X. Pan et al., NeurIPS 2022 Datasets and Benchmarks — [paper](https://proceedings.neurips.cc/paper_files/paper/2022/hash/b2a1c152f14a4b842a9ddb3bd84c62a1-Abstract.html); code [github.com/XuehaiPan/mate](https://github.com/XuehaiPan/mate), **MIT** (GitHub API; 49 stars, last push 2023-03-31). *Idea*: an asymmetric game. "Cameras" are directional sensors that rotate or zoom their perception area to maximise the coverage rate of targets. Targets move cargo between warehouses while **minimising exposure to the cameras** (evasive). It benchmarks cooperation, communication, scalability, robustness and asymmetric self-play — [paper](https://proceedings.neurips.cc/paper_files/paper/2022/hash/b2a1c152f14a4b842a9ddb3bd84c62a1-Abstract.html). *Apply here (Medium)*: a lightweight test bed for yaw-scheduling policies against targets that avoid being watched. *Limits*: coverage metric only (no identity); 2-D abstraction.

**L30. ACTOR code** (see L11) — [github.com/sminchisescu-research/actor](https://github.com/sminchisescu-research/actor), **BSD-3-Clause**; uses OpenPose and CMU Panoptic multi-person scenes. *Apply here (Low-Medium)*: the only open multi-person active-view-selection code found. It is useful to sanity-check "spread the views" heuristics on real multi-person occlusion; it is not a tracking-identity benchmark.

**L31. gym-unrealcv** — [github.com/zfw1226/gym-unrealcv](https://github.com/zfw1226/gym-unrealcv), **Apache-2.0** (456 stars, pushed 2026-01-15): "Unreal environments for reinforcement learning", the environment family behind the active-tracking work in the earlier catalogue. **UnrealZoo** — [github.com/UnrealZoo/unrealzoo-gym](https://github.com/UnrealZoo/unrealzoo-gym), **Apache-2.0** (382 stars, pushed 2026-10-17), described as "[ICCV 2025 Highlights] Large-scale photo-realistic virtual worlds for embodied AI". *Verified*: licence and description via GitHub API only. Whether these environments include drone agents and multi-person identity scoring was not checked. *Apply here (Low)*: photo-realistic option if image-level occlusion between crew members must be simulated; needs a GPU and Unreal Engine, which conflicts with the 2-core budget for anything but offline use.

**L32. Pose-assisted multi-camera collaboration for active object tracking** — Li et al., 2020, arXiv [2001.05161](https://arxiv.org/pdf/2001.05161). *Idea*: cameras share pose information; a vision-based RL controller plus a switcher decide whether to follow vision or pose (search summary). *Apply here (Low)*: single-target; listed only to close the search.

**Supporting findings**
- Searches for an "embodied" or "active" multi-object tracking benchmark with IDF1 or ID switches found only coverage-scored multi-camera RL work (L16, L29) — [CAMC](https://ar5iv.labs.arxiv.org/html/2202.10881).

### Inferences
- **Practical test harness (synthesis).** The cheapest path to evidence for the three ideas is a Stone Soup scenario that replays the simulator's logged crew trajectories as truth. It would use the drone's camera footprint as an actionable sensor, a merged-measurement (resolution) model for people within about 1-2 m along the line of sight, and the SIAP rate-of-track-number-change and ID metrics as scores. A/B test the rules: confirm-next-frame, verification glance (L13 with assumed P_D), hold-until-two-separated-looks (L11/L12) and tangential 45° move (L14/L15). Use the hold-out protocol from the earlier evaluation lessons.
- MATE suits stress-testing a yaw scheduler against watch-avoiding targets. It cannot answer the identity question.

### Gaps
- No UAV multi-person tracking benchmark with active control and identity metrics exists in what was found. Identity metrics must be computed in-house (Stone Soup SIAP or the earlier catalogue's MOT tools).
- UnrealZoo's task list (drones, multi-human tracking) was not verified; its README could not be retrieved.
- Code for L14 and L16 was not located.
