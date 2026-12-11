# Counting / cardinality-based multi-target reasoning: how many distinct people has one drone seen when appearance identity is unreliable

Scope note: setting is 1 drone, 390 s, wide colour camera + 3x/7x pointable zoom, 1-5 look-alike intruders working 1-6 m apart and entering through one fence hole within seconds; each must be reported exactly once. Budget: 2 CPU cores, 500 ms/frame, <= 50 MB of models. Source quality: most RFS numbers below come from the authors' own simulation studies (self-reported, MATLAB, synthetic targets). Anything not directly sourced is under "Inferences" and labelled as such.

## 1. Random finite set filters (PHD, CPHD, LMB, GLMB, PMBM): cardinality under a narrow moving FOV, missed detections and clutter; measured cardinality errors for 1-5 targets; CPU cost

### Takeaway
The PMBM family is the best-supported choice for small counts: in the closest published analogues (2 targets that move close then split; 4 targets born from the SAME location at different times with pD = 0.80) it had the fewest missed targets of PMBM / delta-GLMB / LMB, ran 4-9x faster than delta-GLMB, and its Poisson "never-detected" intensity is exactly a coverage map for a narrow moving FOV (it is multiplied by the miss probability wherever the camera looked). Its weakness is slow removal of departed targets (more false targets), which in this task maps to "repeats" unless departures are modelled.

### Cited Findings
- Extended-target PMBM vs delta-GLMB vs LMB, 100 Monte Carlo runs, all in MATLAB on a 3.1 GHz Core i7 laptop with 16 GB. Metrics: GOSPA (c = 10, p = 1), NLE (normalised localisation error), MT (number of missed targets), FT (number of false targets), CE = "number of cardinality errors: sum of MT and FT" — [Granström, Fatemi, Svensson, PMBM conjugate prior for multiple extended target filtering, arXiv 1605.06311](https://arxiv.org/pdf/1605.06311)
  - Scenario 1: two targets, 100 time steps, "born well separated, move close to each other, and then split"; pD = 0.98, pS = 0.99, clutter rate lambda = 30. PMBM / delta-GLMB / LMB: GOSPA 1166 / 2020 / 4411; MT 0.63 / 2.88 / 23.88; FT 3.73 / 2.67 / 17.34; CE 4.36 / 5.55 / 41.22; Time 46 / 177 / 7. "The localisation error of the PMBM filter is unaffected when the targets are close ... whereas both the delta-GLMB filter and the LMB filter show increased localisation errors when the targets are close." — [arXiv 1605.06311](https://arxiv.org/pdf/1605.06311)
  - Scenario 2: four targets, 200 steps, pD = 0.80, lambda = 30; "the targets appear at different times from the same birth location, and disappear at different times." PMBM / delta-GLMB / LMB: GOSPA 2574 / 2865 / 5274; MT 4.54 / 6.16 / 44.15; FT 23.96 / 11.88 / 13.7; CE 28.5 / 18.04 / 57.85; Time 32 / 287 / 8. PMBM "has lower NLE and lower MT, however, it is also slower at removing targets that have disappeared, which can be seen in the FT results." — [arXiv 1605.06311](https://arxiv.org/pdf/1605.06311)
  - Scenario 3: 27 random targets, pD = 0.90, lambda = 60: CE 26.72 / 42.73 / 84.16; Time 89 / 1450 / 11. delta-GLMB false targets rise once >= 10 targets are present. — [arXiv 1605.06311](https://arxiv.org/pdf/1605.06311)
  - The extracted text does not state the unit of the "Time" row or whether MT/FT are summed over time steps.
  - The same paper says an earlier comparison found "the LMB filter and the delta-GLMB filter outperform the PHD filter and the CPHD filter", so it did not re-test PHD/CPHD. — [arXiv 1605.06311](https://arxiv.org/pdf/1605.06311)
- Why PMBM is cheaper than delta-GLMB: "1) the PMBM has uncertain target existence, whereas the delta-GLMB has certain target existence, and 2) the PMBM is unlabelled which permits merging of similar MB densities." — [arXiv 1605.06311](https://arxiv.org/pdf/1605.06311)
- Narrow-FOV / occlusion mechanism: the undetected-target Poisson intensity is updated as D_u(x) = q_D(x) D_u+(x), with q_D the miss probability. In a lidar experiment with an occluded region, "the PPP intensity correctly captures that in this area we can expect there to be undetected targets. The remaining parts of the surveillance volume, which is not occluded, has very low intensity." The occlusion handling uses "a heterogeneous and time-variant probability of detection pD(x)". — [arXiv 1605.06311](https://arxiv.org/pdf/1605.06311)
- Point-target PMBM: the Poisson part "considers all targets that have never been detected" and "enables an efficient management of the number of hypotheses". A labelled Poisson birth would need infinitely many delta-GLMB global hypotheses, because each delta-GLMB global hypothesis has a deterministic cardinality. — [García-Fernández, Williams, Granström, Svensson, PMBM filter: direct derivation and implementation, arXiv 1703.04264](https://ar5iv.arxiv.org/html/1703.04264)
- Other self-reported comparisons:
  - Gaussian PMBM: best GOSPA over 100 MC runs (RMS GOSPA, p = 2, c = 10, alpha = 2). A PPP birth model gave smaller GOSPA error than multi-Bernoulli birth in one scenario. — [arXiv 1908.08819](https://arxiv.org/pdf/1908.08819)
  - With general measurement models, delta-GLMB had higher errors, "specially due to missed targets". — [arXiv 2210.12983](https://arxiv.org/html/2210.12983v2)
  - With trajectories, the PMBM target filter was best, then the PMBM trajectory filter, with delta-GLMB last. — [arXiv 1811.12281](https://arxiv.org/html/1811.12281)
- Multi-model trajectory PMBM for manoeuvring targets reports an average cardinality error of 0.45 vs 0.98 for delta-GLMB. Its own GOSPA numbers are inconsistent (table 4.2 vs text 3.021 for delta-GLMB), so treat it with caution. — [Sci. Reports 2025](https://www.nature.com/articles/s41598-025-28096-1)
- GLMB cost: the Gibbs-sampling implementation is linear in the number of measurements and quadratic in hypothesised objects, and "at least two orders of magnitude" cheaper than the original. — [Vo, Vo, Hoang, arXiv 1606.08350](https://ar5iv.labs.arxiv.org/html/1606.08350). A later tempered Gibbs sampler claims O(T(P+M)), with overall cost O(T(P+M+log T)+PM), where T = iterations, P = hypothesised objects, M = measurements. — [arXiv 2211.16041](https://arxiv.org/html/2211.16041v2)
- Bounded FOV in RFS theory (search snippets only, full texts not read):
  - Cardinality PMFs have been derived for the number of objects inside a sensor's FOV, for labelled and unlabelled RFS, in a paper on "negative information". — [arXiv 2207.11356](https://arxiv.org/pdf/2207.11356)
  - Multi-Bernoulli sensor management picks sensor actions that minimise a cardinality-variance criterion. — [arXiv 1312.6215](https://arxiv.org/html/1312.6215.pdf)
  - Non-detection inside a known FOV is treated as evidence. — [Cornell dissertation](https://ecommons.cornell.edu/entities/publication/143942a7-72fa-436a-a2e5-9b43b27fa306)
  - Sensor placement driven by the fused cardinality estimate lowers cardinality error. — [arXiv 2401.14085](https://arxiv.org/html/2401.14085)

### Inferences
- (Inference) Scenario 2 of 1605.06311 (several targets entering from one birth point at staggered times, pD = 0.8) is structurally the "crew through one fence hole" case. There PMBM's missed-target total was 26 % lower than delta-GLMB's (4.54 vs 6.16) but its false-target total was about 2x higher (23.96 vs 11.88), because departed targets lingered. In our task lingering tracks do no harm unless they trigger a second report. The count used for gating should therefore come from "born and confirmed" Bernoullis, not from the current posterior cardinality.
- (Inference) For a narrow moving FOV, set pD(x) = 0 outside the current camera footprint and pD(x) = the detector's recall inside it. Then the integral of the undetected PPP intensity is the expected number of intruders not yet seen, and it shrinks only where the camera has actually looked. That number is a natural "unseen men remaining" quantity for both patrol planning and stop/report decisions.
- (Derived, units unconfirmed) If "Time" in 1605.06311 is seconds per 100/200-step run, extended-target MATLAB PMBM cost is about 0.16-0.46 s per step with clutter of 30 per scan. Our point-detection case has maybe 0-10 detections per frame and almost no clutter, so a pruned Python/numpy PMBM with <= 5 Bernoullis per MB and <= 20-50 global hypotheses should fit far inside 500 ms on one core. Benchmark before relying on this.
- (Inference) PHD carries only the mean count (Poisson cardinality), so with 1-5 targets and pD below 1 its count is noisy. CPHD fixes the count distribution but still has no track continuity. Neither helps "has this person been reported?" decisions, which need labels or per-component bookkeeping. The candidates are labelled PMBM (track formation) or LMB/GLMB.

### Gaps
- No published cardinality-error tables were found for exactly 1-5 point targets under a narrow, moving, steerable FOV. All numbers above are for fixed surveillance regions.
- The extracted PMBM text does not state the time unit or whether MT/FT are per-run totals.
- No independent (non-author) benchmark comparing PMBM / GLMB / CPHD on small counts was found.
- PHD vs CPHD cardinality-variance numbers (Mahler; Vo, Vo, Cantoni 2007) were not retrieved this session.

## 2. "Count before identity": choke-point (door/gate) counting, overhead/oblique people counting, small-group and drone crowd counting

### Takeaway
Counting people crossing a line or entering a region is a mature task, but its published errors concentrate in exactly our failure case: people walking together or abreast merge into one blob or detection. Detection-based line counts err 3-10x more than regression counts on groups, and blob counts jump when a group passes. "Video individual counting" (counting unique people in a clip, including from moving drones) is now a benchmarked task, but its data is dense crowds, not groups of 1-5.

### Cited Findings
- Line-of-interest counting (integer programming over temporal-slice regression counts) — [Ma & Chan, TCSVT 2016](http://visal.cs.cityu.edu.hk/static/pubs/journal/tcsvt16-linecount.pdf)
  - Cumulative-count absolute error (AE, paper's Eq. 9) for the LHOG method was 0.604 (UCSD-left), 0.688 (UCSD-right) and 0.821 (LHI-right).
  - The KLT tracker baseline had AE 5.75, 3.09 and 5.50 on the same three sets.
  - Blob-based flow-mosaicking had AE 1.72, 8.24 and 3.34, with "big jumps" when a group-blob is counted.
  - People detectors applied to the line slice: DPM-S AE 1.78 / 3.29 / 2.83 and HOG-S 7.14 / 7.86 / 5.50 (UCSD-left / UCSD-right / LHI-right). "The two detectors also have difficulty on people walking together in a group, which is due to both partial occlusion between pedestrians and the distortion due to the line sampling process."
- Overhead depth (Kinect) head-based counting reports that recall "improves ... of about 5% in the crossing of groups of persons" — [thesis, LORIA](https://members.loria.fr/SATabbone/People%20Counting%20and%20height%20estimation%20from%20overhead%20depth%20images.pdf) (via search summary)
- Overhead fisheye (single camera): MAE per person < 0.07 up to about 20 ft, but it misses people in a crowded room of 80, so multiple cameras are used — [ScienceDirect 2024](https://www.sciencedirect.com/science/article/pii/S0378778824000525) (via search summary)
- An optical-flow counting study got 96.81 % global accuracy with an oblique camera vs 93.39 % with a vertical overhead camera, so overhead was not automatically better — [ResearchGate](https://www.researchgate.net/publication/224181553_Spatio-Temporal_Optical_Flow_Analysis_for_People_Counting) (via search summary)
- Vendor claims (marketing, unverified): overhead 3D stereo is "above 98 percent" at a controlled doorway; a flat overhead camera "sees merged silhouettes when people stand close" and cannot tell one blob from two without depth — [Ariadne blog](https://www.ariadne.inc/resources/blogs/people-counting-occlusion-and-tailgating/), [cloudoengine blog](https://www.cloudoengine.ai/blog/people-counting-cctv/)
- Group-size counting (Ribnick, Joshi, Papanikolopoulos; Univ. Minnesota ITS Institute report) — [CTS project page](https://www.cts.umn.edu/research/project/multi-camera-monitoring-of-human-activities-at-critical-transportation-infrastructure-sites), [TRB listing](https://trb.org/Main/Blurbs/160008.aspx). Report text read from a local copy:
  - Each group keeps a count history, and the reported count is the MODE over the group's lifetime.
  - "Neither method has an average per-frame error of more than 2, even for groups with up to 10 people."
  - Failures: "groups of 2 or 3 people were miscounted as a result of people who were not moving together being erroneously grouped together as one, since they appeared to be one blob". Groups of 4 and 7 far from the camera were overestimated about 2x, because per-pixel error grows with distance.
- Video Individual Counting (VIC) = "predict the number of unique individuals in a single video". The weakly supervised variant uses only inflow/outflow labels (people entering/leaving the FOV) rather than trajectories, and introduces the drone dataset UAVVIC — [Liu et al., Weakly Supervised VIC, arXiv 2312.05923](https://arxiv.org/abs/2312.05923)
- VIC from moving drones — [Fan et al., arXiv 2503.10701](https://arxiv.org/abs/2503.10701)
  - Method: SDNet estimates "shared density maps" between consecutive frames and derives inflow density, then sums inflow over frames to count unique people.
  - MovingDroneCrowd dataset: 89 clips, 4,940 frames, day and night.
  - On MovingDroneCrowd, SDNet scored MAE 41.00 / WRAE 19.32 %, DRNet MAE 81.14 / WRAE 33.36 %, and the tracking-based ByteTrack MAE 153.17 / WRAE 63.82 %.
  - On UAVVIC validation, SDNet MAE was 6.37 vs ByteTrack 14.19.
  - Code: [github.com/fyw1999/MovingDroneCrowd](https://github.com/fyw1999/MovingDroneCrowd)
- DroneCrowd: 112 clips, 33,600 HD frames, 20,800 trajectories and 4.8 M head points, i.e. dense crowds. A joint detection-tracking-counting baseline (STNNet) is provided — [Wen et al., CVPR 2021](https://openaccess.thecvf.com/content/CVPR2021/papers/Wen_Detection_Tracking_and_Counting_Meets_Drones_in_Crowds_A_Benchmark_CVPR_2021_paper.pdf), [repo](https://github.com/VisDrone/DroneCrowd)

### Inferences
- (Inference) Every counting family fails the same way: two or three close people form one blob or one detection, and the count drops. That is the "new man taken for a reported mate" miss. Counting at the hole only helps if the hole view resolves individuals (overhead/high-tilt, zoomed, or over several frames), and the count is then taken as a mode or MAP over a window rather than from one frame.
- (Inference) The VIC "inflow" idea transfers directly to a single drone: count people who enter the camera footprint and were not inside it in the previous frame, corrected for drone motion. This yields a per-flight estimate of distinct individuals with no identity. The published numbers are for dense crowds where tracking-based counting fails badly (ByteTrack WRAE about 64 %). For 1-5 sparse people, tracking-by-detection is likely much better and there is no density-map advantage. VIC models also exceed the budget and were trained on real crowds.
- (Inference) The "mode of a count history" rule from the group-count report is cheap and well suited to a crew. Keep, per entry event or cluster, a histogram of per-frame resolved head counts and use its mode (or a high quantile when misses are costlier) as the crew-size estimate.

### Gaps
- No dataset or paper was found that reports counting accuracy specifically for groups of 2-5 people passing one gap within seconds as seen from a drone.
- The numeric tables of the group-count report are images and could not be extracted.

## 3. Combining a count with identity: posterior "N > reported" gating, exclusion / co-visibility reasoning, set-based or batch assignment (Hungarian, k-best, MHT) instead of greedy per-sighting decisions

### Takeaway
Three bodies of work estimate "how many distinct individuals" from sightings with uncertain identity, and all of them are global/batch rather than greedy:
- Spatial capture-recapture with partial or latent identity (ecology): the population size N is the posterior quantity itself, and identities are resolved by location plus partial marks.
- MHT / PMBM global hypotheses (tracking): the cardinality distribution is a mixture over association hypotheses.
- Identity-management belief matrices (sensor networks): "mixing" events, when targets come close, blend identity columns, and evidence is renormalised with Sinkhorn iterations.

Co-occurrence "cannot-link" constraints (two detections in one frame are different people) are standard in person clustering and give a hard lower bound on the count.

### Cited Findings
- Spatial partial identity model (SPIM): uses "the spatial location where partial identity samples are captured to probabilistically resolve their complete identities", so partial-ID samples need not be discarded. Fitted by MCMC; precision increases with more known-ID individuals — [Augustine et al., AOAS 2018](https://projecteuclid.org/journals/annals-of-applied-statistics/volume-12/issue-1/Spatial-capturerecapture-with-partial-identity--An-application-to-camera/10.1214/17-AOAS1091.pdf), [arXiv 1503.06873](https://arxiv.org/abs/1503.06873). Its premise: "individual records ... in close proximity are more likely to be the same individual".
- Latent-identity SCR generalises this to detectors that cannot identify individuals at all. It reports that adding extra marks (e.g. sex, time of arrival) makes density estimation reliable — [Biometrics 2024](https://academic.oup.com/biometrics/article/80/1/ujad019/7610189). An approximate maximum-likelihood alternative uses Monte Carlo EM — [arXiv 2410.04390](https://arxiv.org/pdf/2410.04390)
- Identity management (belief matrix) — [Guibas, "The identity management problem — a short survey", FUSION 2008 (dblp)](https://dblp.uni-trier.de/rec/conf/fusion/Guibas08.html); paper text read from a local copy
  - n tracks x n identities are held in an n x n doubly stochastic belief matrix B, with b_ij = P(identity i on track j). This collapses the n! association distribution to its first-order marginals.
  - "Mixing events" (two objects come near each other) are handled by blending the two columns. "Evidence events" (some measured property favours an identity) are handled by renormalising with the Sinkhorn iteration, which converges to the doubly stochastic matrix closest in KL to the modified B.
  - Higher-order marginals can be kept with band-limited Fourier representations over the permutation group.
- Co-occurrence cannot-link: in video person clustering, "tracks that have (partial) temporal overlap cannot be grouped together, since they must represent different characters". Agglomerative merging stops when clusters are too far apart or "separated by a cannot-link constraint". — [Brown et al., Face, Body, Voice: Video Person-Clustering, arXiv 2105.09939](https://arxiv.org/pdf/2105.09939)
- Hypothesis-oriented MHT generates the M best child hypotheses per parent with Murty's algorithm: solve the 2D track-to-measurement assignment, forbid each solution in turn and re-solve. Track-oriented MHT instead seeks one best hypothesis over a window of several scans. — [Brekke & Tokle, Fusion 2022 preprint](https://folk.ntnu.no/edmundfo/fusion2022preprints/BrekkeTokleExploration.pdf). Scaling of HO-MHT data association is revisited in [Motro & Ghosh, arXiv 1905.07466](https://ar5iv.arxiv.org/html/1905.07466)
- PMBM global hypotheses: the number of ways |Z| detections can be assigned to |I_j| previously detected objects or to the background (new target or false alarm) is a Stirling-number sum. The update is "between exponential ... and factorial", so gating and clustering are needed in practice. — [arXiv 1605.06311](https://arxiv.org/pdf/1605.06311)

### Inferences
- (Inference, proposed gate) Maintain a posterior over N_distinct (people seen so far) from a batch hypothesis set (k-best assignments, MHT or PMBM over all sightings in the flight), and report a new person only when P(N_distinct > R | all sightings) > tau, with R = reports made.
  - If a miss and a false/repeat report cost the same, the Bayes threshold is tau = 0.5 on "there is at least one unreported person", applied once enough evidence has been gathered.
  - With an "each miss or FA costs the same 5-seed penalty" scoring rule, delaying can only help if more evidence will arrive before the end of the flight. That argues for re-deciding at fixed checkpoints (e.g. after each crew-passing event) rather than per sighting.
- (Inference) Treat each reported person as a "marked individual" and each later sighting as a partial-ID sample (colour/re-ID score = partial mark, position/time = spatial cue). This is the SPIM / latent-ID SCR structure, and its posterior on N is exactly "how many distinct men". Small-N MCMC (N <= 5, a few hundred sightings) or exhaustive enumeration over assignments is cheap on CPU. This replaces greedy nearest-match with a joint decision in which the presence of mate A elsewhere at the same time forbids explaining a sighting as A.
- (Inference) Exclusion rules worth encoding as hard constraints in that batch assignment:
  - (a) Two detections in one frame, more than about 0.5 m apart on the ground, are two people (co-visibility cannot-link). The maximum simultaneous count is a lower bound on N.
  - (b) A sighting whose position at time t is unreachable from reported man A's last fix at walking or running speed cannot be A.
  - (c) A sighting at the same time as A is confirmed elsewhere (by the zoom camera) cannot be A.
  - Rule (a) gives a cheap lower bound that can trigger a report even when re-ID says "looks like A".
- (Inference) The belief-matrix picture shows why look-alike crews break greedy re-ID. Every close pass is a mixing event that flattens the columns of the reported men. Afterwards no single sighting can be confidently assigned, but the count (row and column sums) is still exact. Decisions should therefore be made on the count, not on per-sighting identity.

### Gaps
- No paper was found that applies capture-recapture or cardinality gating to "report once" decisions for a single mobile sensor. The proposed gate is a synthesis, not a measured method.
- No measured numbers were found for how much cannot-link / co-visibility constraints reduce identity errors in small groups; the person-clustering papers report clustering purity on TV/film data (not retrieved).

## 4. Track coalescence and identity-switch failure modes when targets are within 1-2 m; remedies

### Takeaway
Close targets break MMSE-marginal trackers in a known way. JPDA-type filters coalesce (tracks merge), MHT shows the opposite bias (repulsion), and both lead to identity swaps on separation. Remedies are to estimate sets rather than labelled marginals (Set-JPDA, unlabelled PMBM), to prune hypotheses (JPDA*), or to use belief propagation. For counting, the unlabelled-set view is the right one, because identity can be dropped while the count stays correct.

### Cited Findings
- JPDA filters tend to merge the tracks of closely spaced targets (track coalescence), while MHT suffers the opposite problem, track repulsion. Belief-propagation (BP) based tracking shows "much less coalescence and no repulsion" — [Kropfreiter, Meyer, Crouse, Coraluppi, Hlawatsch, Willett, arXiv 2308.06326 (2023, rev. 2024)](https://arxiv.org/abs/2308.06326); an earlier version is [arXiv 2109.01523](https://arxiv.org/pdf/2109.01523). The abstract gives no separation thresholds.
- Coalescence is "a direct consequence of calculating marginal distributions for the individual target states". Set JPDA can be tuned to a performance measure that disregards identity (MOSPA) and reduces coalescence, but "relies on post-processing techniques" for track continuity. JPDA* mitigates coalescence by pruning associations. — [Svensson et al., Set JPDA filter](https://publications.lib.chalmers.se/records/fulltext/146503/local_146503.pdf); [Svensson thesis, Chalmers](https://publications.lib.chalmers.se/records/fulltext/125955.pdf) (via search summary). The thesis compares SJPDA with the GM-CPHD filter on closely spaced scenarios under MOSPA.
- In the PMBM extended-target study, PMBM's localisation error was unaffected when the two targets were close. delta-GLMB and LMB errors rose, and LMB's missed-target total was 23.88 vs PMBM's 0.63. — [arXiv 1605.06311](https://arxiv.org/pdf/1605.06311)
- Identity "mixing" when objects come near each other is the defining event of the identity-management problem; the association space grows factorially — [Guibas 2008 (dblp)](https://dblp.uni-trier.de/rec/conf/fusion/Guibas08.html)
- In line counting, people walking together cause detector failures through partial occlusion — [Ma & Chan, TCSVT 2016](http://visal.cs.cityu.edu.hk/static/pubs/journal/tcsvt16-linecount.pdf). In group counting, people not moving together but close were merged into one blob — [UMN ITS report](https://www.cts.umn.edu/research/project/multi-camera-monitoring-of-human-activities-at-critical-transportation-infrastructure-sites)
- Identity-free tracking: predicting detection heatmaps at two times plus a motion field gives state-of-the-art tracking on MOT17/WILDTRACK, "especially in crowded scenes and when using low frame-rate sequences", without identity annotations — [Engilberge, Grosche, Fua, "No Identity, no problem", arXiv 2411.16466](https://arxiv.org/abs/2411.16466)

### Inferences
- (Inference) At 1-6 m apart, with detector position noise of perhaps 1-2 m from an oblique wide view, the crew is inside the coalescence regime for a JPDA-like or greedy nearest-position tracker. A merged track then absorbs a new man's detections ("taken for mate"), and a split track spawns a duplicate ("repeat"). Both errors are symptoms of per-target marginals.
- (Inference) Practical remedy under the CPU budget: keep the crew as ONE group object with a cardinality distribution (group/extended-target style, as in the extended PMBM paper, where one target generates many detections) until it disperses. Report per member only when the group's count posterior exceeds the members reported, and use zoom views (7x) as "resolving" measurements that raise per-frame pD for individuals inside the group.
- (Inference) Repulsion (MHT) is relevant if a k-best / MHT batch assigner is adopted: two real men close together can be pushed apart in estimate space. This is harmless for counting but matters if the reported position must fall inside a box.

### Gaps
- No quantitative separation threshold (in metres or in units of sigma) at which coalescence starts was retrieved; only abstracts of the coalescence papers were available.
- No measured identity-switch rates for crews of 2-5 at 1-2 m spacing from a drone viewpoint were found.

## 5. Public code (licence) and datasets with small groups of people seen from drones

### Takeaway
Permissively licensed code exists for every component:
- PMBM / PMB / MBM / PHD / CPHD and the GOSPA metric in MATLAB (BSD-2-Clause), as a reference to port.
- Stone Soup in Python (MIT), with GM-PHD / CPHD / LCC.
- k-best assignment for MHT in C with a Python port (MIT).

Drone people datasets are dense crowds or action clips, and none of the repository pages checked states a licence, so commercial use must be assumed NOT granted until confirmed.

### Cited Findings
- [Agarciafernandez/MTT](https://github.com/Agarciafernandez/MTT): BSD-2-Clause, MATLAB.
  - PMBM, PMB, MBM, and PMBM/PMB with sequential track formation (e.g. PMBMtarget_filter.m).
  - Continuous-discrete PHD/CPHD.
  - Trajectory filters TPMBM / TMBM / TPMB / TMB.
  - Non-linear-measurement PMBM.
  - GOSPA and T-GOSPA metric code.
  - No GLMB implementation is listed and no runtime figures are given.
- [Stone Soup (dstl)](https://github.com/dstl/Stone-Soup): MIT licence, Python >= 3.10 ([PyPI](https://pypi.org/project/stonesoup/1.2)). It includes the Gaussian-mixture point-process family GM-PHD, CPHD and LCC ([Dstl slides](https://udrc.eng.ed.ac.uk/sites/udrc.eng.ed.ac.uk/files/attachments/Jordi%20Barr.pdf)). LMB/PMBM support was not confirmed.
- [danstowell/gmphd](https://github.com/danstowell/gmphd): standalone Python GM-PHD under GPL (copyleft).
- [motrom/fastmurty](https://github.com/motrom/fastmurty): MIT. C with only standard-library dependencies, plus a Python 2.7 port. k-best 2D assignment for HO-MHT, including "no match" options and a sparse variant. Reported as "slightly faster" than Miller et al. and "considerably faster" than Crouse on large problems; no timings given.
- GLMB with Gibbs sampling (Vo, Vo, Hoang): algorithm described in [arXiv 1606.08350](https://ar5iv.labs.arxiv.org/html/1606.08350); code location and licence not checked.
- Datasets:
  - DroneCrowd: 112 clips, 33,600 frames at 1920x1080 from 70 scenarios, 20,800 trajectories, 4.8 M head points, about 1.03 GB. The repository page states no licence and only asks for citation — [github.com/VisDrone/DroneCrowd](https://github.com/VisDrone/DroneCrowd)
  - VisDrone: 288 clips, 261,908 frames and 10,209 images overall; MOT downloads total about 13.9 GB (train 7.53 + val 1.48 + test-dev 2.14 + test-challenge 2.70 GB). The page states no licence and does not address commercial use — [github.com/VisDrone/VisDrone-Dataset](https://github.com/VisDrone/VisDrone-Dataset)
  - Okutama-Action: 43 minute-long fully annotated sequences, 12 action classes, 1280x720 and 4K versions, DJI Phantom 4 over a baseball field, multiple actors. The repository page states no licence — [github.com/miquelmarti/Okutama-Action](https://github.com/miquelmarti/Okutama-Action), [CVPRW 2017](https://openaccess.thecvf.com/content_cvpr_2017_workshops/w34/html/Barekatain_Okutama-Action_An_Aerial_CVPR_2017_paper.html)
  - MovingDroneCrowd: 89 clips, 4,940 frames, head boxes with IDs, day and night; licence not checked — [github.com/fyw1999/MovingDroneCrowd](https://github.com/fyw1999/MovingDroneCrowd), [arXiv 2503.10701](https://arxiv.org/abs/2503.10701)
  - UAVVIC: drone VIC dataset with inflow/outflow labels; licence not checked — [arXiv 2312.05923](https://arxiv.org/abs/2312.05923)

### Inferences
- (Inference) The simplest adoptable stack under 2 cores / 500 ms / 50 MB is model-free (0 MB): a numpy port of the point-target PMBM from the BSD-2 MATLAB code, with fastmurty (MIT) or scipy's linear_sum_assignment plus a small Murty loop for k-best hypotheses. With <= 5 targets and <= 10 detections per frame, cost should be dominated by Python overhead rather than combinatorics. This is untested; benchmark it.
- (Inference) For evaluating "count of distinct people" offline, the project's own simulator logs (ground-truth IDs) are better suited than any public set. Okutama-Action (small groups of actors, low altitude) is the closest public match in group size, but its licence is unconfirmed.

### Gaps
- The Stanford Drone Dataset page failed to load (certificate error), so its licence was not verified. (My unverified recollection is a Creative Commons non-commercial share-alike licence; confirm before use.)
- No licence text was found for DroneCrowd, VisDrone, Okutama-Action, MovingDroneCrowd or UAVVIC. Commercial use is unconfirmed for all of them.
- The licence of the reference GLMB/LMB MATLAB code from Vo and Vo was not checked.
- No public dataset was found that annotates 1-5 look-alike people entering through one gap as seen from a drone.
