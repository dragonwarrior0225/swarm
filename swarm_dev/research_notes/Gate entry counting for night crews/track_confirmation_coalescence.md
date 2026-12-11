# Track initiation/confirmation and track coalescence/stealing for targets that enter one after another through a known gate: catalogue of tracking-theory methods for reporting each night intruder exactly once (state of 2026-12-08)

Scope and numbering. Items are numbered G1-G34. Items already in the earlier catalogues are **not** repeated. These are:
- `Night group tracking datasets and papers/cardinality_rfs_confirmation.md`: C1-C78, including PHD/CPHD, delta-GLMB/LMB/PMBM, PMBM-vs-adaptive-birth (C10), Coraluppi & Carthel undetected births (C18), JPDA/IPDA/JIPDA/JIPDA*, Kropfreiter et al. coalescence-vs-repulsion (C25), BP association (C26-C27), MathWorks track logic (C28), van Keuk sequential track extraction (C29), Koch-van Keuk/Svensson/Beard/Khan merged measurements (C31-C34), Wald SPRT (C39), Frazier-Yu deadlines (C40), Aoki mixed labelling (C63), Shin-Guibas-Zhao / Schumitsch / Kondor / Huang identity management (C64-C73).
- `Moonlit night crew mistake fixes/identity_new_vs_known.md`: the one-step look-ahead report threshold τ(q) = 1/(2−q), Chow's reject rule, POMDP-IR, multi-commodity flow with a "new" commodity, and negative information.

Where an item adds a new number or formula to one of these, it is flagged "(adds to Cxx)".

Status labels:
- "Read" means the full text or the stated section was read in this session.
- "Abstract" means only the abstract or a bibliographic record was seen.
- "Snippet" means the claim comes from a search-engine summary and is weaker.

Measured mistakes referred to below, per 2000 seeds, from 400 fresh nights; about 42 in total:

| Kind | Bucket | Per 2000 |
|---|---|---|
| Miss | **TAKEN**: the newcomer's detection was attached to a reported man's track | 7.9 |
| Miss | **HELD**: a reported man who was out of view could have reached that spot | 5.4 |
| Miss | **SHORT**: the track was too short | 3.4 |
| Miss | **LOST**: the man was lost while proof was still being collected | 3.4 |
| Miss | **FENCE**: inside/outside-the-fence ambiguity | 3.2 |
| Miss | **MERGE**: two men in one line of sight became one box, then the track left on the wrong man | 3.1 |
| Repeat | **REPEAT**: a broken track was taken for a new man | 9.1 |

---

## Q1. Track confirmation and report timing: M-of-N logic, SPRT / log-likelihood track score, quickest change detection, and threshold setting when a miss and a false report cost the same

### Takeaway
The standard score (SPRT) logic is fully specified in textbook form:
- **Per-hit increment:** ΔLPR = ln(P_D·N(y; ŷ, S)/β_FA).
- **Per-miss increment:** ln(1 − P_D·P_G).
- **Thresholds:** confirm at ln((1−P_TM)/P_FC) and reject at ln(P_TM/(1−P_FC)).
- **Deletion:** a fixed drop from the track's maximum score.

With low clutter, this logic confirms a real figure in 1-2 frames, where a 3-of-5 rule needs at least 3 of 5 frames (1.5-2.5 s at 2 Hz).

The decision that matters for us is a different one: "new man" versus "already-reported man", not "man" versus "clutter". The SPRT must therefore be run on the novelty likelihood ratio, and its upper threshold must fall toward posterior 0.5 as the chance of losing the man grows; the earlier notes give the deadline theory (C40, τ(q)). Quickest-change-detection theory adds one new piece: a windowed CUSUM / finite-moving-average (FMA) detector at the hole for the event "one more man came through". Tartakovsky et al. show such a detector is optimal or near-optimal under exactly our criterion: catch the arrival within a short window, at a bounded local false-alarm rate.

### Cited Findings

**G1. Score (SPRT) track logic, complete formulas.** Source: Orguner, *Target Tracking Lecture 3: Single target tracking issues* (METU EE793 lecture notes, after Blackman). Read.
- **Hypotheses:**
  - H0: all measurements are false alarms.
  - H1: all measurements come from a single new target.
- **Score:** LPR_k = log P(H1|y_0:k)/P(H0|y_0:k), so that P(H1|y) = e^LPR/(1+e^LPR).
- **Initial score:** LPR_0 = log(β_NT/β_FA) + C, where β_NT and β_FA are the new-target and false-alarm densities; "Setting LPR_0 = 0 is also a common choice".
- **On a hit:** LPR_k = LPR_{k−1} + log(P_D·p_{k|k−1}(y_k)/β_FA), with p_{k|k−1} = N(y_k; ŷ_{k|k−1}, S_{k|k−1}).
- **On a miss:** LPR_k = LPR_{k−1} + log(1 − P_D·P_G).
- **Thresholds:** γ_high = log((1−P_TM)/P_FC) and γ_low = log(P_TM/(1−P_FC)). Here P_FC is the tolerated probability of confirming a false track and P_TM the tolerated probability of deleting a true track.
- **Rule:** confirm if LPR ≥ γ_high, delete if LPR ≤ γ_low, otherwise keep testing.
- **Deletion of confirmed tracks:** the absolute score "becomes highly biased towards previous good measurements. It takes forever to delete a target that has long been tracked". Fixes:
  - a sliding window or fading memory, LPR_k = α·LPR_{k−1} + ΔLPR_k;
  - Blackman's rule: delete track j when LPR_k^j < max_{i<k} LPR_i^j + DLPR. Example: DLPR = 5·log(1 − P_G·P_D), i.e. five consecutive misses.
- **M/N logic:** example "2/2 & 2/3". The notes say: "These two tracks are equivalent according to M/N logic". M/N ignores track quality as long as the gate is satisfied.
- **Track-stealing mechanism, as standard practice.** The higher-level initiation logic resolves conflicts with "give a measurement in conflict to the oldest initiator" or "assign a tentative track to the closest measurement in its gate". The notes add that "with the tentative tracks, the association problem is not as critical as it is with confirmed tracks".
- Source: [METU Lecture 3](https://users.metu.edu.tr/home405/umut/wwwhome/ee793/files/METULecture3.pdf). The same confirm-at-threshold, delete-on-drop-from-maximum logic is in MathWorks `trackScoreLogic` (snippet): [MathWorks trackScoreLogic](https://www.mathworks.com/help/fusion/ref/trackscorelogic.html). (Adds to C28: the thresholds that C28 could not confirm.)

**G2. Truncated SPRT versus M-of-N in radar track confirmation.** Snippet; title and authors not seen.
- "Newer radars often use a truncated SPRT for track confirmation instead of M-of-N".
- Because the number of observations is not fixed, SPRT can "render a faster decision".
- Source: [ProQuest record](https://www.proquest.com/docview/1637583057).

**G3. M-of-N confirmation probability and the tracker operating characteristic (TOC).** MathWorks documentation; snippet.
- For a target with no false alarms, the probability of confirmation under M/N is a binomial tail sum.
- A 2-of-3 rule needs P_D ≈ 0.7 to reach a track probability of 0.9.
- With false alarms, the analysis uses a Markov chain whose state is (time since last detection, time since last target detection, number of detections). Tracks with the same gate history are lumped together ("Common Gate History") so the chain does not explode; Monte Carlo is the alternative.
- Source: [MathWorks TOC](https://www.mathworks.com/help/radar/ug/assessing-performance-with-the-tracker-operating-characteristic.html).

**G4. Bar-Shalom, Campo & Luh, "From receiver operating characteristic to system operating characteristic: evaluation of a track formation system".** IEEE Trans. Automatic Control 35(2):172-179, 1990, DOI 10.1109/9.45173. Abstract.
- **Key idea:** a Markov-chain model of a composite track-formation logic gives the system operating characteristic (SOC): track detection probability against false-track probability.
- **Finding:** false alarms reduce the track detection probability because they "mislead" the logic into using smaller association gates than it should.
- **Also:** a procedure for system "capacity", defined as the minimum target spacing that keeps tracking reliable.
- Source: [abstract mirror](https://manuscript.isc.ac/Inventory/49/1215820.htm).

**G5. "Track acquisition performance analysis"** (SPIE vol. 1954, 1993; authors not seen). Snippet.
- Expected time to a firm track is a first-passage time of a Markov chain.
- False-track generation is modelled as a multi-type branching process.
- Source: [SPIE](https://remotesensing.spiedigitallibrary.org/conference-proceedings-of-spie/1954/0000/Track-acquisition-performance-analysis/10.1117/12.157784.full).

**G6. NATO RTO-MP-SET-079 paper 37.** Snippet.
- Models the M-of-N logic state as a Markov chain (3-of-4 example), with the false alarm assumed to occur in the first scan.
- Source: [NATO STO](https://www.sto.nato.int/publications/STO%20Meeting%20Proceedings/RTO-MP-SET-079/MP-SET-079-37.pdf).

**G7. Tartakovsky, Berenkov, Kolessa & Nikiforov, "Optimal sequential detection of signals with unknown appearance and disappearance points in time".** arXiv 2102.01310, 2021; the DOI prefix suggests IEEE TSP. Abstract read.
- **Criterion:** maximin, not minimum mean delay. It maximises the minimum probability of detection within a given time (or space) window, subject to a bound on the local false-alarm probability in that window.
- **Result:** a modified CUSUM is optimal. Plain CUSUM and FMA "have almost the same operating characteristics as the optimal procedure" in Monte Carlo runs.
- FMA does not need the signal intensity, which is usually unknown.
- Applied to faint satellite streaks.
- Source: [arXiv 2102.01310](https://arxiv.org/abs/2102.01310).

**G8. Intermittent / transient change detection (arXiv 2210.17342).** Snippet; authors not seen.
- Argues that minimising expected delay is the wrong criterion for transient changes.
- With a maximum-likelihood treatment of change duration, CUSUM, window-limited CUSUM and FMA are equivalent to ML-based stopping times.
- Cites target track initiation, "which should be performed in a very short interval", to Spivak & Tartakovsky (2020); that paper was not found.
- Source: [arXiv 2210.17342](https://arxiv.org/abs/2210.17342).

**G9. Mallick & La Scala, "Comparison of single-point and two-point difference track initiation algorithms using position measurements".** Acta Automatica Sinica 34(3):258-265, 2008. Cited and summarised in G1's lecture.
- **Single-point initiation:**
  - position = first measurement;
  - velocity = 0;
  - velocity covariance = diag((v_max/κ)², (v_max/κ)²).
- **Two-point difference initiation:** velocity from two positions, after gating ‖y1 − y0‖ ≤ T·v_max.
- **Result:** single-point "performs consistently better" in MSE. It reduces to the two-point method when process noise → 0 and v_max → ∞.
- Sources: [METU Lecture 3](https://users.metu.edu.tr/home405/umut/wwwhome/ee793/files/METULecture3.pdf); [McMaster record](https://experts.mcmaster.ca/scholarly-works/143974).

Already catalogued and not repeated: Wald-Wolfowitz SPRT optimality (C39); van Keuk SPRT track extraction (C29); Frazier-Yu falling threshold under a stochastic deadline (C40); the one-step look-ahead τ(q) = 1/(2−q) (identity_new_vs_known §4).

### Inferences

- **Two separate tests, not one.**
  - **Existence test** ("is this a real man?"): G1's score with β_FA = the density of false warm blobs per m² per frame at night.
    - Example with assumed numbers: P_D = 0.9, innovation σ = 1.5 m per axis (peak N ≈ 0.071 m⁻²), β_FA = 1e-4 m⁻². One good hit then adds ln(0.9·0.071/1e-4) ≈ 6.5 − d²/2.
    - With P_FC = 0.01 and P_TM = 0.1, γ_high = ln 90 ≈ 4.5, so a single clean hit near the predicted position confirms existence.
    - A 3-of-5 rule at 2 Hz needs at least 1.5 s and usually 2.5 s. With newcomers arriving every 1.5-4 s, the newcomer is still tentative when the next man arrives, and tentative tracks lose conflicts to confirmed ones (G1).
  - **Novelty test** ("is this man not yet reported?"): an SPRT on L_k = ln P(track history | new man) − ln P(track history | reported man j, best j or summed).
    - Each frame adds ln[λ_new(z,t)] − ln[Σ_j p_D·π_j(z,t)], plus kinematic-continuity terms.
    - Its increments are large only when the evidence is decisive: simultaneous visibility of the candidate and every reachable reported man, or a crossing through the hole.
    - Otherwise they are small, which is why held candidates stall.
- **Threshold setting with equal costs.**
  - For a forced, final decision the Bayes rule is P(new) ≥ 0.5, i.e. novelty-LLR + prior log-odds ≥ 0.
  - Wald's γ_high = ln((1−β)/α) presupposes a cost per observation. Here the "cost" of another frame is the hazard h of losing the man, which turns a pending candidate into a certain miss.
  - So γ_high should be a function of h: high while the man is clean, centred and far from occluders, and falling to 0 (P = 0.5) when h is large. Examples of large h: near the FOV edge, about to merge, a planned yaw away, or end of patrol.
  - This is the C40 / τ(q) result restated in score units: γ_high = ln(τ/(1−τ)) with τ = 1/(2−q) and q = P(another decisive look before loss) = exp(−∫h dt) over the look horizon.
  - **SHORT (3.4) and LOST (3.4) are by definition men whose test was still running at loss.** A hazard-indexed threshold converts each such man whose P(new) was > 0.5 at the last frame into an expected saving of 2p−1. The ceiling for these two buckets is 6.8 per 2000.
- **Gate-arrival detector (G7/G8 applied).**
  - Run a window-limited CUSUM or FMA over the last m ≈ 6 frames (3 s) in a small region around the hole.
  - Per-frame statistic: s_t = ln p(detections in the hole region | one more arrival) − ln p(... | only known tracks), where "known tracks" means tracks whose predicted positions explain the detections.
  - An alarm records a **birth event** (time, hole, +1 to the entered count) that is independent of later association.
  - The maximin criterion fits well. We need to catch the arrival inside the ±3 s window in which 49 of 75 missed crew men were clearly visible, with a bounded probability of a false birth.
  - FMA's independence from signal strength suits thermal contrast that varies between nights.
- **Directional single-point initiation (G9 applied).**
  - A track born at the hole gets position = hole and a velocity prior pointing *inward* (mean v_walk along the hole normal, small cross variance), not zero-mean isotropic.
  - The newborn then predicts away from the hole at once. The next detection *at* the hole (the next man) falls outside its gate instead of being absorbed by it.

### Gaps
- Blackman & Popoli's own pages were not opened. The formulas above are from a lecture that follows Blackman, and they agree with the MathWorks implementation.
- No paper was found that applies CUSUM/FMA to "count arrivals at a gate" inside a tracker. G7's criterion matches, but the combination is an inference.
- Spivak & Tartakovsky (2020) on fast track initiation was cited by G8 but not located.
- No published SOC/TOC for a *novelty* test (new vs known), as opposed to an existence test, was found.

---

## Q2. Track coalescence, stealing and swaps between targets that pass the same point a few seconds apart: JPDA coalescence and its fixes, exact nearest-neighbour JPDA, MHT with N-scan, labelled RFS, BP

### Takeaway
Coalescence is a property of soft (averaging) association. The best-documented fix keeps only the most likely track-to-measurement permutation per hypothesis before merging (Fitzgerald 1990; Blom & Bloem JPDA* 2000). Blom & Bloem's 2007 simulations give the strongest numbers found.
- With formation separation ≤ 100 m (σ_m = 20 m), plain IMM-JPDA kept both tracks correct in about 1 % of runs.
- Adding only a resolution (merge) model made coalescence much *worse*: 74-83 % of runs.
- Adding resolution modelling *and* coalescence-avoiding pruning gave 72-82 % "both correct or both swapped" and about 0 % coalescence.

The lesson: never add a merge model to a soft tracker without coalescence-avoiding pruning.

For our "stealing" the cause is different. A *confirmed* track with a large or coasting gate wins a detection that belongs to a *newborn*. That is a priority problem (oldest track wins, G1) and a missing-birth-hypothesis problem, not averaging. The literature's fixes are:
- joint assignment that includes a birth hypothesis per detection (MHT/PMBM/JIPDA);
- deferring the decision over N scans.

No paper using the terms "track stealing" or "track seduction" in the multi-target sense was found.

### Cited Findings

**G10. Blom & Bloem, "Probabilistic data association avoiding track coalescence" (JPDA\*).** IEEE TAC 45(2):247-259, 2000, DOI 10.1109/9.839947. Abstract and NLR summaries read.
- **Content:** exact Bayesian and Gaussian-approximated filter equations, plus "a hypothesis pruning strategy to avoid track coalescence while preserving insensitivity to clutter and missed detections".
- **Mechanism:** JPDA\* "avoids coalescence by pruning specific permutation hypotheses prior to hypothesis merging". The motivation was Fitzgerald's (1990) observation that "JPDA performance significantly improves when all permutation hypotheses are being pruned except the most probable one" (no clutter, no misses).
- **Results:** "CPDA\* and JPDA\* outperform the other filters, whereas CPDA performs comparable to JPDA".
- **Follow-ups:** IMMJPDA\*, JIMMCPDA\*, JIPDA\* (the last is C23).
- Sources: [NLR TP-2001-625](https://reports.nlr.nl/bitstream/handle/10921/799/TP-2001-625.pdf?sequence=1); [scilit record](https://scilit.net/publications/e92a84c54aaee6b69a5f55fe3e2afc7d); [NLR-TP-2006-693 introduction](https://reports.nlr.nl/bitstreams/69d74486-b3cd-42fb-be35-659839dc689f/download). (Adds to C24.)

**G11. Blom & Bloem, "Bayesian tracking of two possibly unresolved maneuvering targets".** IEEE TAES 2007; NLR-TP-2006-693. Read: introduction, Section VII and Section VIII tables.
- **Setting:**
  - two targets maneuvering in and out of formation, 500 Monte Carlo runs per scenario;
  - σ_m = 20 m, T = 1 s, P_D = 0.997, clutter 1 per km², gate threshold 25;
  - formation separations of 0 m (R1), 100 m (R2', R3', R4') and 200 m (R2, R3, R4).
- **Metrics:**
  - "O.K.": track within 9σ_m of its own target;
  - "swapped": within 9σ_m of the other target;
  - "coalescing": both tracks within 9σ_m of the same target for ≥ 3 consecutive scans.
- **Coalescence-avoiding step (JIMMCPDAR\*):** for each (association, mode) hypothesis, prune "all except the most likely permutation hypothesis prior to measurement updating".
- **Table 1: both tracks O.K. (%)**, columns JIMMCPDA / JIMMCPDA\* / JIMMCPDAR (resolution only) / JIMMCPDAR\* (resolution + coalescence avoidance):

  | Scenario | JIMMCPDA | JIMMCPDA\* | JIMMCPDAR | JIMMCPDAR\* |
  |---|---|---|---|---|
  | R1 | 0.0 | 0.0 | 1.6 | 11.8 |
  | R2' | 0.6 | 0.2 | 1.8 | 31.6 |
  | R3' | 1.6 | 2.4 | 3.0 | 40.4 |
  | R4' | 0.8 | 1.6 | 1.6 | 42.0 |
  | R4 | 51.8 | 72.4 | 63.4 | 89.4 |

- **Table 2: both O.K. or both swapped (%):**
  - R2': 0.8 / 0.4 / 3.4 / **72.2**;
  - R3': 3.0 / 4.8 / 9.4 / 81.6;
  - R4': 1.4 / 3.2 / 3.2 / 79.8;
  - R2: 53.8 / 69.0 / 64.8 / 96.8.
- **Table 3: coalescing (%):**
  - R2': 1.0 / 0.0 / **76.0** / 0.0;
  - R3': 3.8 / 0.0 / 73.8 / 0.0;
  - R4': 1.4 / 0.0 / 82.6 / 0.0;
  - R2: 17.8 / 0.2 / 38.0 / 0.6.
- **Perfect-resolution control runs** (all four filters run on data without merges):
  - PR1 coalescing: JIMMCPDA 99.8 % versus JIMMCPDA\* 0 %;
  - PR1 "O.K. or swapped": 1.0 % versus 99.2 %.
- **Robustness:** the resolution-aware filters "are far less sensitive to a difference between resolution model and reality" than the perfect-resolution filters.
- **CPU (Table 4):** 226-638 ms per scan for all four filters (2006 hardware; language not stated in the extracted text), with JIMMCPDAR\* lowest on average.
- Source: [NLR-TP-2006-693](https://reports.nlr.nl/bitstreams/69d74486-b3cd-42fb-be35-659839dc689f/download); [NLR record](https://reports.nlr.nl/handle/10921/382).

**G12. Roecker & Phillis, "Suboptimal joint probabilistic data association".** IEEE TAES 29(2):510-517, 1993; US patent 5,400,264. Abstract and patent text summary.
- **Cheap JPDA (Fitzgerald):** its association probabilities for a track "may not add up to 1", which can pull a track toward a nearby target or false track.
- **Suboptimal JPDA:** uses partial joint events, each considering at most two track-measurement pairings. It costs more than cheap JPDA and less than optimal JPDA, and assumes P_D near 1.
- **Nearest-neighbour JPDAF** (described in later patents): instead of the JPDA-weighted mixture update, take for each track the measurement with the largest marginal association probability β_tj and do a single Kalman update. This removes the averaging that causes coalescence. Who originated NNJPDA is not confirmed.
- Sources: [patent US5400264](https://patents.google.com/patent/US5400264); [abstract mirror](https://manuscript.isc.ac/Inventory/49/882490.htm).

**G13. Kropfreiter et al., "Track coalescence and repulsion in multitarget tracking: an analysis of MHT, JPDA, and belief propagation methods".** IEEE Open Journal of Signal Processing, 2024 (published version of arXiv 2308.06326, C25).
- **New relative to C25:** the paper states that "track coalescence can be mitigated by using a specific hypothesis pruning strategy" (i.e. G10).
- **Mechanism:** BP's coalescence reduction comes from "certain properties of the BP messages related to data association" that "encourage separation of target state estimates".
- Sources: [TU Wien PDF](https://repositum.tuwien.at/bitstream/20.500.12708/208739/1/Kropfreiter-2024-IEEE%20Open%20Journal%20of%20Signal%20Processing-vor.pdf); [DOAJ](https://doaj.org/article/46a8f96f09ac49b2a7be99a59ea86939). (Adds to C25.)

**G14. MHT N-scan pruning and deferred decisions.** Snippets.
- N-scan pruning assumes that ambiguity at scan k−N is resolved by scan k. A lecture note gives N ≥ 5 as a rule of thumb; the search summary did not say whether it was the Linköping lecture or METU Lecture 6.
- A NATO lecture reports an "equivalence-class MHT" that "appears to suffer neither track coalescence nor track repulsion"; the document could not be opened (404).
- Multi-scan trajectory PMBM can "correct past data association decisions".
- Sources: [Linköping le5](https://www.control.isy.liu.se/student/graduate/targettracking/file/le5.pdf); [METU Lecture 6](https://users.metu.edu.tr/home405/umut/wwwhome/ee793/files/METULecture6.pdf); [NATO EN-SET-157 (404 on fetch)](https://www.sto.nato.int/publications/STO%20Educational%20Notes/RTO-EN-SET-157-2012/EN-SET-157-2012-04.pdf); [Xia et al. multi-scan PMBM](https://livrepository.liverpool.ac.uk/3063031/1/Xia19_accepted.pdf).

**G15. Convoy (single-file) tracking**, the closest radar analogue to men walking in file from the hole. Abstracts and snippets.
- **Feldmann & Koch (2008):** road-map-assisted convoy tracking with a random-matrix extent, where "kinematical constraints such as road maps are considered to improve tracking results". Ulmke & Koch apply the same idea to cluster tracking.
- **Travers, Murphey & Pao:** track one car in a convoy when each step gives one measurement that may come from the car of interest "or simply one of the other vehicles".
- **Pollard, Pannetier & Rombaut:** a convoy particle filter with "PDF truncation of the target states" to handle unresolved measurements for more than two road targets.
- Sources: [ACC 2008 PDF](https://skoge.folk.ntnu.no/prost/proceedings/acc08/data/papers/1069.pdf); [Ulmke-Koch record](https://www.bohrium.com/paper-details/cluster-tracking-under-kinematical-constraints-using-random-matrices/811895290758955008-2579); [HAL](https://hal.archives-ouvertes.fr/hal-00267744/file/DTIM0822.1216111787.pdf).

Already catalogued:
- C25: JPDA/JPDA\*/SJPDA "initially produce only one track" when two targets start close together; MHT and BP start both.
- C10: labelled-RFS adaptive birth under-counts when several targets are born in one area.
- C26-C27: BP association.

### Inferences
- **What "TAKEN" (7.9) is, in tracking terms.** It is not JPDA coalescence; the tracker is in ground coordinates with hard assignment. Three standard practices combine:
  1. **Priority to the older/confirmed track in conflicts.** This is G1's "oldest initiator" rule, or sequential assignment with confirmed tracks first.
  2. **A coasting reported track whose covariance has grown.** When man k is not detected in a frame (merged, occluded, at a frame edge), his gate grows along the line of sight. The only detection near the hole is then the newcomer, 1.5-6 m behind him.
  3. **No explicit birth hypothesis competing in the same assignment.** The newcomer's detection has only "track k" or "unassigned" as options, and unassigned is penalised.
- **Fix 1: joint assignment with a birth column.** Build one cost matrix per frame: rows = detections; columns = existing tracks + one "new man at the hole" column per detection + one "clutter" column per detection.
  - Track cost: −ln(P_D·N(z; ẑ_k, S_k)).
  - Birth cost: −ln λ_b(z,t), using the hole-and-time birth intensity of Q3.
  - Clutter cost: −ln β_FA.
  - Solve with a Hungarian solver.
  - There is no priority for old tracks; the likelihoods decide. This is the per-scan core of MHT/PMBM/JIPDA initiation and does not need a full RFS filter.
- **Fix 2: velocity-aware likelihood for the old track.** A detection 1.5-6 m *behind* man k toward the hole requires him to reverse. Under a CV model with an inward velocity estimate it is unlikely, *if* his velocity covariance stays small while coasting.
  - Cap the process noise of coasting tracks near the hole during entry windows.
  - Equivalently, use an IMM with a "walking in" mode and a low-probability "turning back" mode.
- **Fix 3: N-scan deferral around the hole (G14).**
  - A typical TAKEN sequence:
    - frame t: one detection at the hole (the newcomer) and man k missed;
    - frame t+1 or t+2: man k re-detected 3-6 m inward *and* the newcomer near the hole.
  - The hypothesis {k continues inward, birth at the hole} explains both frames well. The greedy choice made at frame t (k took the hole detection) explains frame t+2 badly.
  - A track-oriented MHT with N = 3-5 frames (1.5-2.5 s), restricted to the cluster of tracks within about 10 m of the hole during an entry window, keeps the birth branch alive until frame t+2 decides.
  - Size: at most 3 tracks and 3 detections per frame in that cluster, and at most a few hundred leaves after Murty top-K pruning.
- **Do not add a merge model to a soft tracker without permutation pruning (G11).** G11 Table 3 shows that resolution modelling alone raised coalescence from 1 % to 76 % (R2'). Any MERGE fix (Q5) must use hard or MAP permutation outputs (JPDA\*-style pruning, NNJPDA, or MHT), not JPDA averaging.
- **Order preservation (from G15 and the convoy analogy).** In the first 5-10 s after the hole, men walk in single file and rarely overtake. Along the path coordinate s (distance from the hole), the man who entered first has the larger s.
  - This gives a cheap, appearance-free identity rule for a merge-then-separate event near the hole: assign identities by rank of s.
  - Its error rate is P(overtake), which can be measured in the simulator logs.
  - No paper formalising an order constraint for walking crews was found (see Gaps).
- **Ceiling.** Perfect frame-to-frame association removes about 25 % of mistakes (≈ 10.5 per 2000), which is close to TAKEN + MERGE = 11.0. All association-side methods in this section (JPDA\*, NNJPDA, BP, MHT) are therefore capped at about 10 per 2000. A real gain from them needs the birth-hypothesis change (Fix 1), not only better association between existing tracks.

### Gaps
- No source found that uses "track stealing" or "track seduction" for multi-target association. In radar the terms are usually electronic-countermeasure terms (gate pull-off), but no source was opened to confirm this.
- No study was found that varies N in N-scan MHT and reports swap or missed-birth rates for targets entering one after another through the same point.
- The CPU language of G11's Table 4 was not stated in the extracted text.
- No literature on order-preserving (no-overtaking) association for pedestrians in single file was found. The convoy papers (G15) were read only at abstract level.

---

## Q3. Birth at a known location: how trackers model births at a known gate so that a new detection there after a confirmed target has left becomes a new track; sequential-entry models; entry/exit regions in MOT

### Takeaway
Three families model known entry points:
- **Network-flow trackers.** The source/sink connects only to entry nodes, so a track can begin only there (Berclaz et al. KSP). Wang et al.'s intertwined flows let objects appear *only where a container object is*: people from cars.
- **Scene models.** Stauffer's sources and sinks, Makris-Ellis entry/exit zones: these learn where tracks start and end, and use that knowledge to initialise, repair and terminate tracks.
- **Birth densities in RFS filters.** Poisson or Bernoulli birth placed at the entry region (C10/C11).

Two related engineering fields count people passing one opening one after another:
- **Line-of-interest crowd counting** (Ma & Chan);
- **Access-control tailgating detection.** The product write-ups found work by comparing the number of line crossings at the door with the number of authorised entries.

No tracking paper was found that models a *sequential* or renewal birth process: man k+1 arriving at the same gate 1.5-8 s after man k. That model has to be built from our simulator's crew statistics. Standard PPP birth accepts any time-varying intensity, so it fits into PMBM/MHT without new theory.

### Cited Findings

**G16. Berclaz, Fleuret, Türetken & Fua, "Multiple object tracking using K-shortest paths optimization".** IEEE TPAMI 33(9), 2011, DOI 10.1109/TPAMI.2011.21. Abstract and patent record.
- **Method:** linking is a constrained flow optimisation, which is convex and solved with k-shortest paths, which is "very fast"; earlier methods used sampling or greedy dynamic programming.
- **Source and sink:** the patent (US 8,615,107) defines a virtual source "where objects can be created" and a virtual sink "where they can be removed".
- Sources: [EPFL Infoscience](https://infoscience.epfl.ch/handle/20.500.14299/65062); [patent record](https://infoscience.epfl.ch/record/211605).

**G17. Wang, Türetken, Fleuret & Fua, "Tracking interacting objects using intertwined flows".** IEEE TPAMI 38(11), 2016, DOI 10.1109/TPAMI.2015.2513406; ECCV 2014 version "Tracking interacting objects optimally using integer programming". Abstract.
- **Method:** a network-flow mixed integer program in which "the appearance or disappearance of one object at a location where another is present is expressed as linear flow constraints". Examples: people from cars, bags from people.
- **Invisible objects:** it infers objects the detector misses when "the presence of the object that contains them is the only evidence".
- **Speed:** a tracklet-based version runs in real time.
- Source: [EPFL record](https://infoscience.epfl.ch/handle/20.500.14299/116370).

**G18. Stauffer, "Estimating tracking sources and sinks".** CVPR Workshops 2003, DOI 10.1109/CVPRW.2003.10036. Abstract.
- Objects "appear and disappear at certain locations" (doors, garages, tunnel entrances, view edges).
- The method jointly infers the source/sink model and repairs broken tracks, with a model-selection criterion for the number of sources.
- A tracker that knows them can "initialize tracking sequences better, reconstitute broken tracking sequences, and determine when a tracking sequence terminates".
- Source: [ML anthology](https://mlanthology.org/cvprw/2003/stauffer2003cvprw-estimating).

**G19. Makris & Ellis, "Learning semantic scene models from observing activity in visual surveillance".** IEEE Trans. SMC-B 35(3):397-408, 2005. Abstract.
- Unsupervised learning of entry/exit zones, paths, junctions and stop zones from noisy automatic trajectories.
- Source: [Kingston eprints](https://eprints.kingston.ac.uk/782); [thesis](https://bmva-archive.org.uk/theses/2004/2004-makris.html).

**G20. Ma & Chan, "Crossing the line: crowd counting by integer programming with local features".** CVPR 2013; extended as "Counting people crossing a line using integer programming and local features", IEEE TCSVT 26(10):1955-1969, 2016. Abstract.
- The video is sampled along the line into a temporal slice image.
- Regression on local features estimates counts in sliding windows.
- An integer program recovers the per-frame number of crossings, and summing gives the cumulative count.
- Reported as state of the art on several crowd videos.
- Source: [CVF open access](https://openaccess.thecvf.com/content_cvpr_2013/html/Ma_Crossing_the_Line_2013_CVPR_paper.html); [dblp](https://dblp.uni-trier.de/rec/journals/tcsv/MaC16.html). (Adds to the earlier note's Gaps, where the line-crossing paper had not been verified.)

**G21. Tailgating detection (access control): counting people through one opening, one after another.** Vendor pages, patents and one arXiv paper; snippets.
- **Kisi:** monitoring starts when the door unlocks. A camera with line-crossing analytics counts crossings and "if the number of crossings doesn't match the number of unlocks", the event is flagged.
- **Verkada:** raises an event when more than one person passes per access grant. It recommends mounting the camera above the door frame on the inside at a 10°-55° angle.
- **Patents:**
  - a stereo pair of tracking cameras plus an event camera (US 7382895);
  - comparison of the number of people detected with the number authorised (US 11798340).
- **arXiv 2203.00789:** matches people detected near the door by existing cameras to door access events, and calls detection and tracking "essential parts" of tailgating detection.
- Sources: [Kisi](https://getkisi.com/features/tailgating-detection); [Verkada](https://help.verkada.com/en/articles/5482223-access-control-tailgating); [US 7382895](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/7382895); [US 11798340](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/11798340); [arXiv 2203.00789](https://arxiv.org/pdf/2203.00789).

**G22. Birth models in RFS trackers.** Snippets and abstracts.
- The two standard birth models are a Poisson point process with intensity λ_B,k(·) and a multi-Bernoulli birth. Source: [García-Fernández et al., sets of trajectories](https://arxiv.org/pdf/1605.08163).
- Measurement-driven birth for GLMB (Lin, Vo & Nordholm) builds the birth from measurements, removing the need for an a-priori birth density. Source: [search record](https://arxiv.org/pdf/1701.02273v3.pdf).
- C10/C11 (already catalogued) show that adaptive or measurement-driven births under-count when several targets are born in the same area.

**G23. Krejčí, Kost, Xia, Svensson & Straka, "Model-based multi-object visual tracking: identification and standard model limitations".** FUSION 2025, arXiv 2508.13647. Abstract.
- PMBM with the standard point-object model on pedestrian bounding boxes (MOT-17).
- Birth and survival probabilities are partly derived and partly identified from data.
- "a mismatch between the SPO model and the data is revealed".
- Source: [arXiv 2508.13647](https://arxiv.org/abs/2508.13647).

Already catalogued: C18 (Coraluppi & Carthel MHT with undetected births); "multi-commodity flow with a 'new' commodity" (identity_new_vs_known §2).

### Inferences
- **Sequential-entry birth intensity: a renewal birth process at the hole.**
  - Let t_1 < … < t_k be the recorded entry times (birth events from Q1's gate detector, or the first sightings at the hole).
  - Birth intensity for the next frame:

    λ_b(z, t) = P(N ≥ k+1 | N ≥ k, data) · f_gap(t − t_k) · Δt · g_hole(z)

  - **f_gap:** the simulator's inter-arrival mixture: tight 1.5-4 s; loose 3-8 s with 2-5 m lateral offset; split 30-120 s.
  - **P(N ≥ k+1 | N ≥ k):** the crew-size hazard. The crew-mix memory note gives about 45 % lone thieves in the simulator and 66 % in test seeds, so after the first man, P(N ≥ 2 | N ≥ 1) ≈ 0.55 in the simulator and 0.34 in test seeds.
  - **g_hole(z):** a 2-D Gaussian at the hole with the measurement covariance, elongated along the line of sight.
  - **Before the first entry:** λ_b is a flat hazard over time at all candidate gaps.
  - **After a "split" interval with no arrival:** λ_b decays to the split-group hazard.
  - This drops directly into Fix 1 of Q2 (the birth-column cost −ln λ_b) and into a PMBM undetected intensity. No new theory is needed (G22).
- **"Births only at the hole" makes P(new) small away from the hole.**
  - Births happen only at the hole (plus the FOV edges for men who entered unseen). So the intensity of not-yet-seen men at a point z far from the hole at time t is the undetected-birth intensity propagated from the hole with a walking-speed kernel.
  - That intensity is large only if some entrant went unseen, i.e. if the hole was not watched in a window after the last entry.
  - If the gate detector saw k crossings and the crew-size posterior puts little mass on N > k, a figure first seen far from the hole is most likely a reported man whose track broke. This acts directly on **REPEAT (9.1)**.
  - It differs from the failed global head-count rule in two ways. It counts *sequential* crossing events at the hole, which do not need simultaneous visibility. And it keeps an explicit unseen-entrant mass, P(N > k_seen), from the crew prior and the fraction of the entry window the hole was in view.
  - That unseen mass is what should prevent the "blocked 8 real men" failure: when the hole was not watched, P(N > k) stays high and nothing is blocked.
- **Network flow with the hole as the only "new-man source" (G16/G17).** In a sliding window (10-20 frames), build a min-cost-flow graph:
  - a "new man" source connected only to detections inside the hole region;
  - a "known man" source connected to detections at FOV edges or after gaps;
  - sinks at FOV edges.
  - Flow from the new-man source equals the number of births in the window. G17's container constraint is the formal version: "a new object may appear only where the hole is".
  - The graph is tiny (at most 10 detections × 20 frames), so successive-shortest-path or scipy min-cost flow runs in milliseconds.
- **Tailgating lesson (G21) for TAKEN and MERGE.** Count crossings at the opening independently of identity tracking, then reconcile.
  - The counterpart of the access-control "authorised count" is the number of reported men whose tracks crossed the hole.
  - A mismatch (crossings > reported crossers) means at least one man near the hole is unreported, even if the tracker has attached his detections to a reported track.
  - This is the trigger for the "exactly one unreported among these figures" decision in Q5.
- **FENCE (3.2): an inside/outside test with a line-of-sight-aware error.**
  - Project the measurement covariance onto the fence normal: σ_n² = σ_LOS²·cos²θ + σ_⊥²·sin²θ, where θ is the angle between the line of sight and the fence normal.
  - P(inside) = Φ(n̂/σ_n), and an SPRT over frames uses the constraint "once through the hole, inside".
  - The equation implies a geometric remedy: a station whose line of sight at the hole runs *along* the fence (θ ≈ 90°) makes σ_n ≈ σ_⊥ (small) during entry windows.

### Gaps
- No tracking paper with a renewal, Hawkes or "next arrival at the same gate" birth model was found; this was searched explicitly.
- Stauffer (G18) and Makris-Ellis (G19) were read only at abstract level. Whether they model births with time dependence is not known.
- The tailgating sources are vendor pages and patents. No peer-reviewed accuracy number for camera tailgating detection was found.
- The claim that a multi-Bernoulli birth is preferable to Poisson birth when entry locations are known appeared only in a search summary and was not confirmed in G23's abstract.

---

## Q4. Identity under out-of-view gaps: reachability-gated association, identity-mixing matrices, bounding double counting

### Takeaway
The identity-mixing literature (Shin-Guibas-Zhao, Schumitsch-Thrun, Hwang-Tomlin; C64-C73) is already catalogued. The new material here is:
- **Track segment association (TSA):** Yeom, Kirubarajan & Bar-Shalom. It predicts old segments and retrodicts young segments to a common time, then solves a 2-D assignment. A later critique notes that TSA repairs broken tracks but not swaps.
- **The latent-multinomial model from capture-recapture statistics:** Link et al. It is the statistical form of "counts observed through misidentification", and the right tool for bounding double counting in expectation.

No paper on "reachability-gated" association with a hard v·t disc was found. The well-founded alternative is the predicted density of each out-of-view reported man under a realistic motion model, weighed against the not-yet-seen-entrant intensity (Q3). This replaces the binary HELD rule with a likelihood ratio.

### Cited Findings

**G24. Yeom, Kirubarajan & Bar-Shalom, "Track segment association, fine-step IMM and initialization with Doppler for improved track performance".** IEEE TAES 40(1):293-309, 2004; conference version 2003. Abstract.
- TSA improves track continuity where track breaks are common. It gave "significant improvement of the mean track life and position, speed and course RMS errors".
- Multiframe ("deep") association gave "significant benefit in reducing the number of false tracks".
- Method: predict old segments and retrodict young ones to a common time, then 2-D assignment.
- **Raghu et al. (IEEE TAES, 2018):** TSA can fail when the termination was caused by wrong association. TSA "considers only the broken tracks but not the continuous ones that might have swaps", which motivated a multiframe-assignment version.
- Sources: [McMaster record](https://experts.mcmaster.ca/scholarly-works/144032); [abstract mirror](https://manuscript.isc.ac/Inventory/49/971999.htm); [Raghu et al. via unpaywall](https://unpaywall.org/10.1109%2FTAES.2018.2820364).

**G25. Link, Yoshizaki, Bailey & Pollock, "Uncovering a latent multinomial: analysis of mark-recapture data with misidentification".** Biometrics 66(1):178-185, 2010, DOI 10.1111/j.1541-0420.2009.01244.x. Abstract.
- Observed capture-history counts are a known linear transform of a latent multinomial vector of true histories.
- Gibbs sampling is possible because the null space of the transform is known.
- Applied to salamanders identified by natural marks.
- **Extension:** McClintock, Bailey, Dreher & Link, Annals of Applied Statistics 8(4), 2014, add probit models, individual heterogeneity and misidentification.
- Sources: [USGS](https://pubs.usgs.gov/publication/70037051); [AOAS](https://projecteuclid.org/journals/annals-of-applied-statistics/volume-8/issue-4/Probit-models-for-capturerecapture-data-subject-to-imperfect-detection-individual/10.1214/14-AOAS783.full).

Already catalogued: identity-mass flow and doubly stochastic identity matrices (C64), information-form identity (C66-C67), MTIM (C68), Fourier permutations (C69-C72), negative information (Koch 2007), and the st-ReID spatio-temporal gap prior.

### Inferences
- **HELD (5.4): replace the reachability disc with a likelihood ratio.**
  - For a candidate first seen at (z, t), with reported men j last seen at (x_j, t_j):

    P(new | z, t) = Λ_new(z,t) / [Λ_new(z,t) + Σ_j p_D(z)·π_j(z, t) + β_FA]

  - **π_j(z, t):** the predicted density of man j after t − t_j seconds out of view. Use a motion model fitted on simulator logs, e.g. a mixture of "continues to his table / works at his table" and "wanders" with a walking-speed distribution. Do not use the uniform disc of radius v_max·(t − t_j).
  - **Λ_new:** the not-yet-reported intensity. This is the Q3 renewal birth propagated from the hole, plus any seen-but-unreported men.
  - A uniform disc spreads man j's mass over π(v_max·Δt)². Its density is lower than the true density near his likely spot and higher far from it, so it holds candidates that a fitted π_j would release. Its hard version (hold if inside the disc) ignores Λ_new entirely.
- **Mutual exclusion and negative evidence.**
  - Simultaneous visibility of the candidate and reported man j sets π_j's contribution for that candidate to 0 (C64-C68 rule (ii)).
  - Looking at j's likely spot and finding it empty lowers π_j (negative information).
  - Both are decisive or near-decisive. They are the "decisive looks" that make waiting worthwhile in τ(q).
- **REPEAT (9.1): TSA (G24) as the first line.**
  - When a new track starts while a reported track ended recently, compute the TSA cost between the reported track's prediction and the new track's retrodiction to a common time.
  - Combine it with Q3's far-from-hole argument (a low Λ_new away from the hole after the entry window).
  - A new track whose start lies far from the hole after the last entry event and matches an ended reported track should be merged into that track, not reported.
  - Raghu's caveat (G24) means TSA will not fix REPEATs caused by a swap. Those need the identity belief of C64.
- **Bounding double counting in expectation (G25 adapted).**
  - The reported set R and the gate count K (crossings) are both noisy views of the true crew size N.
  - A latent-multinomial treatment gives a posterior on N − |R_unique|, the number still unreported, which is the quantity the "exactly one unreported" rule of Q5 needs.
  - For crews of 5 or fewer this posterior can be enumerated exactly; no Gibbs sampling is needed.

### Gaps
- No tracking paper compares a hard v_max·t reachability gate with a probabilistic motion-model gate for re-identification after an out-of-view gap. The advantage claimed above is an inference.
- No published calibration of walking-motion models for out-of-view people at night was found. π_j must be fitted on the simulator logs.
- G25 has not been applied to tracking in any source found; the mapping is an inference.

---

## Q5. Merged measurements (two men in one line of sight) and deciding which branch is which after separation without appearance

### Takeaway
The Koch-van Keuk resolution model gives the probability that two targets are unresolved as a Gaussian in their measurement-space separation. Daum's point, as quoted by Blom & Bloem: for close targets, resolution is a worse problem than association.

After separation, without appearance cues, Blom & Bloem 2011 show the following:
- MMSE track output ends in 100 % coalescence.
- A track output that minimises *track switching* (continuity of each output track) is clearly better than one that minimises the swap probability.
- The track-swap probability itself can be estimated.

For reporting, the swap probability matters only between a *reported* and an *unreported* man. If two figures are seen at once after the merge, exactly one of them is unreported, so the better-scoring figure always has P(unreported) ≥ 0.5. Under equal costs, the current outcome (a reported track plus a held candidate, i.e. a certain miss) is never optimal.

### Cited Findings

**G26. Koch-van Keuk resolution model, as written in Blom & Bloem 2007.** Read, equations (7)-(8) of NLR-TP-2006-693.
- Probability that two targets are merged:

  P(κ=1 | x) = exp{−½ (H_1x_1 − H_2x_2)ᵀ R⁻¹ (H_1x_1 − H_2x_2)}

- R is a resolution capability matrix, R = G·Diag{r_1, …, r_m}·Gᵀ, with one scaling parameter per independent measurement-error direction. It equals 1 at zero separation and tends to 0 as separation grows.
- **Earlier resolution models:**
  - Chang & Bar-Shalom: a hard distance threshold within JPDA for two targets.
  - Mori et al.: an error-function model in MHT.
  - Koch's IMM plus resolution-MHT "performs significantly better than the standard IMM/PDA kind of hypothesis merging".
- **Daum:** "for closely spaced targets, the probability of resolution typically is worse than the probability of correct measurement association".
- Source: [NLR-TP-2006-693](https://reports.nlr.nl/bitstreams/69d74486-b3cd-42fb-be35-659839dc689f/download). (Adds the formula to C31.)

**G27. Blom & Bloem, "Optimal decomposed particle filtering of two closely spaced Gaussian targets".** IEEE CDC-ECC 2011, Orlando, pp. 7895ff. Read.
- **Decomposition:** the joint density is split uniquely into a permutation-invariant part and a strictly permutation-variant part.
- **Filter:** a "decomposed particle filter" that estimates the conditional track-swap probability.
- **Two output rules:**
  - minimum track swap (MTS);
  - track continuity assignment (TCA): per particle, choose the permutation that minimises the jump from the previous output, χ̂ = argmin_χ ‖H x_χ − A x̂_{t−1}‖.
- **Statements:**
  - "minimizing track switching has a significant advantage over minimizing track swapping";
  - MMSE output from the decomposed filter "ends with 100 % track coalescence";
  - for a standard SIR particle filter, coalescence "partially dissolves";
  - MAP and MMOSPA outputs avoid coalescence but "the track output typically switches in an uncontrolled way between permutation options", and none of them estimates the swap probability.
- **Setting:** 100 Monte Carlo runs with 100 joint particles. Two targets at 75 m/s decelerate to a stop at a minimum distance of 100 m, then accelerate apart; σ_m = 30 m, σ_a = 50 m/s², T = 1 s.
- **Results:** given as figures. TCA position output "stays remarkably close to the true targets", with a peak in estimated swap probability while the targets are close.
- Source: [CDC-ECC 2011 PDF](https://skoge.folk.ntnu.no/prost/proceedings/cdc-ecc-2011/data/papers/1421.pdf).

**G28. Mahler, "PHD filters for nonstandard targets, II: unresolved targets".** FUSION 2009, pp. 922-929. Abstract.
- Measurement-update equations for a PHD filter with unresolved targets, treating the target count as continuous.
- Source: [abstract mirror](https://search.isc.ac/inventory/49/497541.htm). (The earlier note listed this as not opened; the full text is still not read.)

**G29. Moreno León, Driessen & Yarovoy, labelling uncertainty for closely spaced objects in track-before-detect, characterised without data association.** Snippet.
- Source: [TU Delft](https://pure.tudelft.nl/ws/portalfiles/portal/119838336/022021_0003R1.pdf).

Already catalogued: Svensson-Ulmke JPDA with resolution, Beard GLMB with merged measurements, Khan MCMC (C31-C34), Aoki mixed labelling (C63), and the identity matrices (C64-C73).

### Inferences
- **Resolution model in image coordinates for MERGE (3.1).**
  - Use G26 with H mapping each man's ground state to his image box centre and R ≈ diag(w², h²), where w and h are about one person-width (8-12 px) and one person-height (20-35 px).
  - Two men on nearly the same line of sight at different ranges have a small image separation and P(merged) ≈ 1, even though they are metres apart on the ground.
  - When merged, the single tall box is a joint measurement of both, and both tracks stay alive with no miss penalty.
  - The merged box's height (about 1.3-2× a single man) is extra evidence for the merge hypothesis.
  - G11's warning applies: combine this with hard or MAP permutation outputs, never with averaging.
- **Identity after separation.**
  - Use G27's TCA (continuity of velocity and heading across the merge), plus the order constraint of Q2 when near the hole.
  - Keep p_swap explicitly: from Murty's top-2 joint-assignment costs (p_swap ≈ e^{−Δc}/(1 + e^{−Δc})) or from a 2×2 identity matrix mixed at the merge (C64).
- **The "exactly one unreported" rule (equal costs).**
  - After a merge between a reported track R and a track U that is unreported (or a gate count that says one more man is present), the visible pair contains exactly one unreported man once both figures are seen at once.
  - Box the figure with higher P(unreported) = max(p_swap, 1 − p_swap) ≥ 0.5. Expected cost = min(p_swap, 1 − p_swap) ≤ 0.5, compared with 1.0 for holding both, which is the current certain miss.
  - With TCA or order-based p_swap around 0.1-0.3 (to be measured), the expected saving is 0.7-0.9 of a mistake per event.
  - **Ceiling on MERGE (3.1):** about 2.2-2.8 per 2000.
  - **TAKEN (7.9) cases** where the gate counter (Q1/Q3) logged a second crossing reduce to the same pair decision. The ceiling there is about 5.5-7 per 2000, *if* the gate counter fired in most TAKEN cases. Of the missed crew men, 49 of 75 were clearly visible within ±3 s of the hole, which suggests it would.
  - **Caveat:** this rule reports *one* of the pair. It is not the failed GBM "unlock", because it fires only when simultaneous visibility or the gate count *proves* a second man exists.
- **Timing.** The pair rule does not need to fire at once.
  - Keep both figures in view while p_swap improves (velocity divergence makes TCA decisive within a few frames).
  - Fire when τ(q) of the earlier note is reached, or when the pair is about to separate beyond the frame.

### Gaps
- G27's numeric results are only in figures. No table of swap rates against separation or noise could be extracted.
- No paper applies a resolution model to oblique thermal person detections, where merges come from line-of-sight overlap rather than radar range or angle cells.
- How often men overtake in single file in the first 10 s after the hole must be measured in the simulator logs; no source was found.

---

## Q6. Lightweight (numpy) implementations and runtime for ≤ 10 targets on 2 CPU cores, about 100 ms per frame

### Takeaway
Every method above fits easily in about 100 ms per frame when it is restricted to the cluster around the hole or around a merge:
- score/SPRT bookkeeping;
- per-frame Hungarian assignment with birth and clutter columns;
- an N-scan (3-5 frames) track-oriented MHT on at most 3-5 tracks;
- JPDA\*-style permutation pruning;
- a 2×2 to 5×5 identity matrix;
- a window-limited CUSUM at the hole;
- a sliding-window min-cost flow with about 200 nodes.

The only published CPU numbers are dated:
- G11: 226-638 ms per scan for two-target IMM-JPDA variants in heavy clutter (2006);
- C25: MATLAB times that explode for exact JPDA above about 8 targets.

Neither applies to a small hole cluster.

### Cited Findings
- **G11 Table 4:** average CPU time per scan 226-638 ms for JIMMCPDA, JIMMCPDA\*, JIMMCPDAR and JIMMCPDAR\*. Two targets, three IMM modes, clutter density 1 per km², 2006-era implementation. JIMMCPDAR\* had "the best average values". — [NLR-TP-2006-693](https://reports.nlr.nl/bitstreams/69d74486-b3cd-42fb-be35-659839dc689f/download)
- **G27:** 100 joint particles were enough for the two-target decomposed filter in that study. — [CDC-ECC 2011](https://skoge.folk.ntnu.no/prost/proceedings/cdc-ecc-2011/data/papers/1421.pdf)
- **G16:** the k-shortest-paths formulation is described as "very fast" and avoids greedy dynamic programming. **G17:** a tracklet-based version reaches real time. — [EPFL KSP](https://infoscience.epfl.ch/handle/20.500.14299/65062); [EPFL intertwined flows](https://infoscience.epfl.ch/handle/20.500.14299/116370)
- **G12:** suboptimal JPDA's cost sits between cheap and optimal JPDA, because each partial joint event has at most two pairings. — [US5400264](https://patents.google.com/patent/US5400264)
- **G1:** score/SPRT logic is one addition per track per frame. — [METU Lecture 3](https://users.metu.edu.tr/home405/umut/wwwhome/ee793/files/METULecture3.pdf)
- Already catalogued: Stone Soup, pyMHT, pytcl MHT, fastmurty, labeledRFS and PMBM ports (C53-C59); BP association costs microseconds for 5 × 5 (C26).

### Inferences
The costs below are my estimates for numpy on one core, not measured:

| Component | Size | Estimated cost per frame |
|---|---|---|
| Score/SPRT update (existence + novelty) | ≤ 10 tracks | < 0.1 ms |
| Hungarian with birth + clutter columns (`scipy.optimize.linear_sum_assignment`) | ≤ 10 det × (10 tracks + 20 dummies) | ≈ 0.05-0.2 ms |
| Murty top-K (K = 50) for p_swap and MHT leaves | hole cluster ≤ 3×3 | ≈ 1-5 ms in Python |
| Track-oriented MHT, N = 4 scans, top-100 leaves | hole cluster, entry window only | ≈ 2-10 ms |
| JPDA\*-style permutation pruning (exact enumeration) | ≤ 5 tracks in a merge cluster (≤ 120 perms) | ≈ 1 ms |
| Identity matrix (Sinkhorn, 5×5 + unreported columns) | per interacting group | < 0.5 ms |
| Window-limited CUSUM/FMA at the hole | 6-frame window | < 0.1 ms |
| Sliding-window min-cost flow (scipy/networkx) | ≈ 200 nodes, ≈ 2000 edges | ≈ 5-20 ms (networkx), less with a custom SSP |
| Renewal birth intensity λ_b(t) | table lookup | negligible |

The total stays below about 40 ms even in the worst entry window, leaving the detector most of the 100 ms budget. Restricting MHT and flow to the hole cluster during entry windows (about 10-20 s per crew) keeps the average far lower.

### Gaps
- No benchmark of these components on a 2-core CPU in Python was found. The table is an estimate to be confirmed by timing on the replay tool.

---

## Q7. Synthesis: which measured mistakes each method could reduce, and the ceilings

### Takeaway
Association-side fixes (JPDA\*, NNJPDA, BP, N-scan MHT, resolution models) act on TAKEN + MERGE (11.0 per 2000). This matches the about 10.5 that the perfect-association oracle removed, so it is their ceiling.

The larger share needs *decision-side* changes enabled by the known birth location:
- a gate-arrival detector with a renewal birth intensity at the hole;
- a novelty SPRT whose threshold falls with the hazard of losing the man;
- probabilistic reachability with an explicit unseen-entrant mass in place of the HELD disc;
- the "exactly one unreported" pair rule after merges and double crossings;
- TSA plus a far-from-hole prior for REPEATs.

### Cited Findings
- The ceiling argument rests on the problem statement's oracle result (about 25 % of mistakes removed by perfect frame-to-frame association) and on the bucket sizes listed at the top; these are internal measurements, not literature.
- Mechanism sources: G1 (score logic, oldest-initiator conflict rule); G7-G8 (windowed CUSUM/FMA); G10-G12 (coalescence-avoiding pruning, NNJPDA); G14 (N-scan deferral); G16-G18 (known sources and sinks); G21 (crossing-count reconciliation); G24 (TSA); G26-G27 (resolution model, swap-aware output). URLs are given at each item above.

### Inferences
Mapping. All ceilings assume a perfect implementation, and side effects are not included.

| Method (items) | Buckets acted on | Mechanism | Ceiling (per 2000) | Main risk |
|---|---|---|---|---|
| Joint assignment with birth column + renewal λ_b at the hole (Q2 Fix 1, Q3; G1, G22, C18) | TAKEN 7.9 | Newcomer at the hole competes as a birth instead of losing to the old track's priority | ≈ 4-7 | False births when a reported man lingers at the hole, giving REPEATs; λ_b must use measured crew hazards |
| N-scan (3-5 frame) MHT restricted to the hole cluster (G14, C25) | TAKEN 7.9, MERGE 3.1 | Defers the "who took the hole detection" decision until man k is re-seen inward | Overlaps the row above; association total ≤ ≈ 10.5 (oracle) | Leaf explosion if not restricted; needs a birth hypothesis to help |
| Velocity-aware coasting near the hole, directional single-point initiation (G9) | TAKEN 7.9 | Coasting reported track stops covering the hole; newborn predicts inward | Part of TAKEN | Men who turn back at the hole |
| Gate-arrival CUSUM/FMA + crossing count (G7, G8, G20, G21) | TAKEN, MERGE, HELD at hole, REPEAT | Births anchored to crossing events; count reconciles reported versus entered | Enables the two rows above and the pair rule | Hole out of view (26 of 75 missed men were not clearly visible near the hole) |
| Exactly-one-unreported pair rule with TCA/order p_swap (G26, G27, C64) | MERGE 3.1, TAKEN pairs | Report max(p_swap, 1−p_swap) ≥ 0.5 instead of a certain miss | MERGE ≈ 2.2-2.8; TAKEN pairs ≈ 5.5-7 (shared with row 1) | Wrong pair proof (2 figures actually one man + clutter) |
| Hazard-indexed novelty threshold (G1 + C40 + τ(q)) | SHORT 3.4, LOST 3.4 | Report at P ≥ 0.5 when loss is imminent; score logic confirms existence in 1-2 frames | ≤ 6.8 × share with P(new) > 0.5 at loss | Miscalibrated P(new) gives REPEATs |
| Probabilistic reachability π_j + unseen-entrant mass Λ_new (Q4) | HELD 5.4 | Graded P(new) instead of a disc veto | Part of 5.4 | GBM already reached AUC 0.71 on HELD; the physics model may not beat it |
| TSA + far-from-hole low Λ_new after the entry window (G24, Q3) | REPEAT 9.1 | A new track far from the hole after the counted entries is a broken old track | Part of 9.1 | Men who entered unseen; must keep P(N > k_seen) |
| Fence-normal error projection + station geometry (Q3) | FENCE 3.2 | σ_n small when the line of sight runs along the fence at the hole | Part of 3.2 | Conflicts with other station constraints |
| Resolution model + JPDA\*/NNJPDA pruning (G10-G12, G26) | MERGE 3.1 | Keeps both tracks through a merge without coalescence | ≤ 3.1 (association) | Resolution model without pruning made coalescence worse in G11 (76 % in R2') |

- **Order of testing on the existing replay tool (882 logged flights), cheapest first:**
  1. Birth column + renewal λ_b + velocity-aware coasting (TAKEN).
  2. Hazard-indexed threshold (SHORT/LOST).
  3. Pair rule after merges (MERGE).
  4. Far-from-hole prior + TSA (REPEAT).
  5. Probabilistic HELD.
- Each must pass a hold-out check with REPEATs counted, because every row trades misses against repeats.

### Gaps
- The ceilings combine bucket sizes with assumed p_swap and fire rates. None was measured. In particular, the fraction of TAKEN cases in which the hole was in view at the second crossing needs to be pulled from the logs.
- No literature result directly predicts the REPEAT cost of a renewal birth model at a known gate.
