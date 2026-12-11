# Decision theory for WHEN to report and WHICH candidate to zoom next (symmetric, heavy, irreversible mistake costs; targets that may leave)

(Saved by the coordinator from the researcher's returned text: the researcher's own file write was blocked. Content unchanged.)

Setting assumed throughout (from the brief, not from sources): one drone, 390 s patrol, wide camera + zoom requests (1-2 s each, max 80 per patrol). Each zoom returns a person score, box, ground position and embedding. Every mistake (miss, repeat, report on a non-person / bad box / man outside) costs the same (~5 seeds of score). Reports cannot be undone, and men may run when they hear the drone. Today: score >= 0.6, inside >= 1 m, and a box gate that holds up to 2 more zooms (cut bad-box reports 4x but lost about as many men).

Notation used in the Inferences (derived, not from sources):
- p = P(candidate is a real, inside-the-fence, not-yet-reported intruder | evidence)
- b = P(current best box is "good" | real)
- h = P(the man becomes unreportable before the next useful look)
- c = opportunity cost of one zoom, in mistakes

## 1. Sequential testing (SPRT / Bayesian) with a deadline or a target that may leave

### Takeaway
The Bayes-optimal rule for "decide now vs look again" under a random deadline is still a pair of thresholds on the posterior. The thresholds move toward each other (report earlier, at lower confidence) as the deadline hazard rises; with no deadline it reduces to Wald's fixed-threshold SPRT. The hazard enters the Bellman recursion as a simple mixing weight, so the policy can be pre-computed offline into a small lookup table.

### Cited Findings
- Wald's SPRT accumulates log-likelihood ratios S_i = S_{i-1} + log Λ_i and continues while a < S_i < b. Approximate thresholds are a ≈ log(β/(1−α)) and b ≈ log((1−β)/α); they are approximate because the statistic can overshoot between samples. Wald and Wolfowitz proved the test optimal. — [Wikipedia: SPRT](https://en.wikipedia.org/wiki/Sequential_probability_ratio_test)
- Frazier & Yu (NIPS 2007) model:
  - i.i.d. observations, with the posterior p_t updated by Bayes' rule;
  - a per-step time cost c and a deadline D independent of the observations;
  - loss l = 1{wrong decision before D} + cτ + d·1{τ ≥ D}, with c and d normalised to the cost of an error (= 1) and d ≥ 0.5.
  — [Frazier & Yu 2007 PDF](https://papers.neurips.cc/paper_files/paper/2007/file/9c82c7143c102b71c593d98d96093fde-Paper.pdf)
- Their main theorem: the optimal continuation region C_t is empty or a closed interval of the posterior, and C_{t+1} ⊆ C_t. In their words, decide "as soon as [p_t] hits either a high or low threshold … the two thresholds decay toward each other over time and eventually meet". — [Frazier & Yu 2007](https://papers.neurips.cc/paper_files/paper/2007/file/9c82c7143c102b71c593d98d96093fde-Paper.pdf)
- The hazard enters the recursion explicitly: Q_continue(t,p) = (d + c(t+1))·P{D = t+1 | D > t} + E[V(t+1, p_{t+1}) | p_t]·P{D > t+1 | D > t}. The cost of stopping is min(p, 1−p) + ct. — [Frazier & Yu 2007](https://papers.neurips.cc/paper_files/paper/2007/file/9c82c7143c102b71c593d98d96093fde-Paper.pdf)
- The result holds whenever P{D > t+u | D > t} is non-increasing in t. That covers any log-concave deadline density (exponential, gamma, normal, uniform, fixed). It fails for multi-modal deadline distributions, and D → ∞ recovers the fixed-threshold SPRT. — [Frazier & Yu 2007](https://papers.neurips.cc/paper_files/paper/2007/file/9c82c7143c102b71c593d98d96093fde-Paper.pdf)
- Authors' caveat: if the deadline cost d < min(p, 1−p), "we may prefer to get timed out". The continuation region may then expand rather than contract over time. — [Frazier & Yu 2007](https://papers.neurips.cc/paper_files/paper/2007/file/9c82c7143c102b71c593d98d96093fde-Paper.pdf)
- Numerical results (defaults c = 0.001, d = 2, mean(D) = 40, std(D) = 1; accuracy curves from 1 million Monte Carlo runs). — [Frazier & Yu 2007](https://papers.neurips.cc/paper_files/paper/2007/file/9c82c7143c102b71c593d98d96093fde-Paper.pdf)
  - More deadline uncertainty squeezes the thresholds "toward each other and to the left".
  - A shorter mean deadline shifts the boundaries left (earlier).
  - A larger time cost c squeezes the boundaries toward the midline.
  - A larger d squeezes the thresholds left at a rate of about log(d).
  - Accuracy at stopping closely tracks the threshold.
- Dayanik & Yu (SIAM 2013) reportedly extend this to multi-hypothesis identification under a stochastic deadline. Only the citation was seen, not the paper. — [NeurIPS abstract page](https://proceedings.neurips.cc/paper/2007/hash/9c82c7143c102b71c593d98d96093fde-Abstract.html)
- Tracking practice already uses an SPRT for "is this a real target". The MHT track score is a log-likelihood; a track is confirmed when the score meets a confirmation threshold. It is deleted when the score falls below its running maximum by more than a deletion threshold (reference: Blackman & Popoli 1999). — [MathWorks trackScoreLogic](https://www.mathworks.com/help/fusion/ref/trackscorelogic.html)
- In that framing the confirm threshold is log((1 − true-track miss probability) / false-track confirmation probability). — [METU tracking lecture 3](https://users.metu.edu.tr/home405/umut/wwwhome/ee793/files/METULecture3.pdf)

### Inferences
- (Derived) The drone problem maps onto Frazier-Yu with three changes:
  - "Not reporting" costs p (a miss) only if the candidate is real, so the deadline cost is d = p rather than a constant.
  - There is a third terminal action: drop / stop looking.
  - The per-look cost c is the opportunity cost of a zoom (time plus the 80-zoom budget).

  Because the man leaving only hurts when he is real, a leaving hazard lowers the REPORT threshold but barely moves the DROP threshold.
- (Derived) For weak candidates (p < 0.5) the effective deadline cost p is below the expected error cost. That is exactly the case where Frazier-Yu say the continuation region need not shrink: waiting on a weak candidate is cheap, because if it is clutter nothing is lost when "it leaves".
- (Derived) With a memoryless (exponential) leaving time the problem is time-homogeneous. The optimal thresholds are then constant in time, but tighter than the no-deadline SPRT. With a rising hazard they should drop over time; examples are a man walking toward the fence line, or one who has just heard the drone. A per-candidate hazard h (from distance to the fence exit, speed, or a "startled" state) can index the threshold table directly.
- (Illustrative computation, not from a source) Stationary DP over p ∈ [0,1] with unit symmetric costs:
  - report costs 1−p and drop costs p;
  - look costs c + h·p + (1−h)·E[V(p')];
  - each observation is one calibrated look with Gaussian log-odds separation d' (x ~ N(±d'/2, 1)).

  Optimal REPORT threshold on the calibrated posterior (not on the raw score):

| d' (per-look separation) | c (mistakes per zoom) | h=0 | h=0.1 | h=0.2 | h=0.4 |
|---|---|---|---|---|---|
| 1 | 0.01 | 0.960 | 0.761 | 0.676 | 0.591 |
| 1 | 0.03 | 0.869 | 0.712 | 0.642 | 0.570 |
| 2 | 0.01 | 0.984 | 0.857 | 0.770 | 0.656 |
| 2 | 0.03 | 0.949 | 0.828 | 0.745 | 0.638 |
| 3 | 0.01 | 0.988 | 0.886 | 0.805 | 0.688 |
| 3 | 0.03 | 0.964 | 0.864 | 0.785 | 0.671 |

  - Drop thresholds for the same rows were 0.04-0.28 (d'=1) and 0.01-0.12 (d'=2-3). With c = 0 the policy never drops.
  - Reading: with no leaving hazard, keep looking until p ≈ 0.95 or more. A 20-40 % chance of losing the man before the next look justifies reporting at p ≈ 0.6-0.8.
  - So a single fixed threshold of 0.6 is only right for high-hazard candidates, and is too eager for low-hazard ones (if the score is calibrated).

  Script (numpy, under 1 s per table on CPU; a copy is in the session scratchpad scripts/dp.py):
  ```python
  import numpy as np
  P=np.linspace(0,1,2001); xs=np.linspace(-8,8,801); dx=xs[1]-xs[0]
  phi=lambda x,m: np.exp(-0.5*(x-m)**2)/np.sqrt(2*np.pi)
  def solve(d,h,c):
      V=np.minimum(1-P,P); f1=phi(xs,d/2)*dx; f0=phi(xs,-d/2)*dx
      for _ in range(400):
          num=P[:,None]*f1; den=num+(1-P[:,None])*f0
          EV=(np.interp(num/np.maximum(den,1e-300),P,V)*den).sum(1)
          look=c+h*P+(1-h)*EV; Vn=np.minimum(np.minimum(1-P,P),look)
          if np.max(abs(Vn-V))<1e-9: break
          V=Vn
      i=np.where(look<np.minimum(1-P,P))[0]
      return (P[i[0]],P[i[-1]]) if len(i) else (0.5,0.5)   # (drop below, report above)
  ```
- (Standard theory, recalled not fetched) Wald's average-sample-number approximation is E[N|H1] ≈ [(1−β)·b + β·a] / E[log Λ | H1]. It gives expected looks per decision once per-look log-LR statistics are measured from logs. With only 1-3 zooms available per man, the realistic regime is the truncated / deadline version above, not the classic SPRT.

### Gaps
- No paper found solves the exact three-action problem (report / drop / look) with a target-specific leaving hazard and a deadline cost equal to P(real). The table above is an illustrative derivation under an assumed Gaussian per-look model.
- arXiv 2512.19067 (cost-aware sequential hypothesis testing with random costs and action cancellation) surfaced in search but was not read.
- The exact Wald ASN formulas were not checked against a fetched source this session.

## 2. POMDP / active perception / sensor management for multi-target search-and-identify

### Takeaway
Information-driven scheduling (expected Rényi/KL gain) gives large gains over fixed scanning: 13-20x fewer looks for equal tracking error. Where a single task metric exists (here: expected mistakes), task-driven scheduling equals or beats it. Non-myopic look-ahead matters mainly when targets are about to become unobservable (track loss halved, 22 % → 11 %). Full POMDP solutions are expensive; the cheap route is per-target beliefs plus one-step or short roll-out scoring.

### Cited Findings
- Kreucher, Kastella & Hero (Signal Processing 85, 2005) combine a particle-filter joint multitarget density with sensing actions chosen by expected Rényi divergence. They report "more than a tenfold gain in sensor efficiency when compared to periodic scanning". — [Kreucher et al. 2005 PDF](https://chriskreucher.github.io/papers/2005SP.pdf)
- Measured details from the same paper. — [Kreucher et al. 2005](https://chriskreucher.github.io/papers/2005SP.pdf)
  - The periodic scheme needs ~312 looks to equal the managed algorithm's RMS error ("approximately 13 times as efficient").
  - In a second scenario, 750 periodic looks ≈ 35 managed looks ("approximately 20 times as efficient").
  - Ten targets were tracked "in about 10% longer than real-time" on a 3 GHz machine with Matlab + C.
- Non-myopic result, in a scenario where half the region is hidden every other step. — [Kreucher et al. 2005](https://chriskreucher.github.io/papers/2005SP.pdf)
  - The 2-step roll-out prefers to measure "targets that will be invisible at the next time step".
  - "Myopic sensor scheduling results in loss of track approximately 22% of the time, while non-myopic scheduling only loses track 11%."
  - The authors call non-myopia "only modestly important" overall, but especially important when the dynamics accelerate.
- Simultaneous tracking and identification with the same α-divergence metric: the ID sensor is a confusion matrix (0.6 correct ID for a single target in a cell, a random answer for empty or multiply-occupied cells). The divergence strategy beat two heuristic managers and periodic scanning on RMS error and targets correctly identified (figure only, no table). — [Kreucher, Hero, Kastella, Shapo 2005](https://chriskreucher.github.io/papers/2005ASAP.pdf)
- Kreucher, Hero & Kastella (CDC-ECC 2005), "A Comparison of Task Driven and Information Driven Sensor Management for Target Tracking": the task-driven method beat α-Rényi information gain on localisation risk. Its criterion is to maximise the probability that the target is correctly located after the next measurement. — [dblp record](https://dblp.uni-trier.de/rec/conf/cdc/KreucherHK05.html); [Scilit abstract](https://www.scilit.net/publications/52a5e8e7c8b08079810bb6400927f3ef)
- Later radar work found the task- and information-based algorithms "had similar performance but selected different actions". It argued both rest on common information-theoretic foundations. — [Bell, Kreucher, Rangaswamy 2021 (RadarCon)](https://chriskreucher.github.io/papers/2021IEEE_RadarCon.pdf) (via search summary)
- A 2021 review reports that task-driven control slightly outperforms information-seeking on tracking error, but notes task-driven controllers usually need ad hoc utilities. — [Active Sensing for Search and Tracking: A Review](https://arxiv.org/pdf/2112.02381) (via search summary)
- Hero & Cochran survey. — [Sensor management: past, present and future](https://ar5iv.arxiv.org/html/1109.2363)
  - Myopic policies' loss is "Often … significant", but "almost optimal in special cases".
  - Greedy sequential selection is guaranteed to be within a factor 1/2 of the optimal multi-stage selection (Williams et al.); the bound does not depend on the horizon.
  - Information gain "sacrifices specificity in exchange for relative simplicity and robustness, especially to model mismatch".
  - "A formidable obstacle … is the computational complexity … particularly for methods that look more than one step ahead."
  - "Gittins index policies exist when the actions are not irrevocable."
  - Castañón's 1997 policy roll-out was the earliest successful POMDP application to sensor management.
- Rényi-divergence rewards generally have no analytic solution and need Monte Carlo sampling, which motivated cheaper divergences in later work. — [Sensor management via multi-Bernoulli filtering](https://ar5iv.arxiv.org/html/1312.6215) (via search summary)
- Active search (find as many positives as possible within a budget) has a Bayesian optimal policy, and "less-myopic approximations can outperform more-myopic ones by an arbitrary margin". — [Garnett et al. ICML 2012](https://arxiv.org/pdf/1206.6406)
- Efficient nonmyopic search (ENS). — [Jiang et al. 2018](https://ar5iv.arxiv.org/html/1811.08871)
  - No polynomial-time policy approximates the optimal one within a constant factor.
  - ENS scores a query as the exact immediate gain plus the sum of the top (remaining budget − 1) posterior probabilities, so exploration shrinks automatically as the budget runs out.
  - Materials data at 500 queries: one-step 450, two-step 452, ENS 466 targets found.
  - Drug screening (budget 500): two-step 297 vs ENS 303 (p = 1.76e-3), and 261 vs 276 (p = 3.9e-13); one-step found only 189 and 134.
  - Pruning removes over 98 % of candidates per iteration with k-NN models.

### Inferences
- (Derived) For this agent the natural task-driven reward is expected mistakes avoided. It can be computed exactly per candidate from (p, b, h) and a calibrated per-look model. The CDC-2005 and review results suggest it should match or beat entropy/Rényi gain, and it needs no particle filter.
- (Derived) Kreucher's non-myopic win came from measuring targets about to become unobservable first. The drone analogue is to zoom first the candidate most likely to leave the fence or run before the next chance (high h·p). That is a direct argument for a hazard term in the zoom priority.
- (Derived) ENS's budget-aware term is the right shape for the 80-zoom cap. Compare the value of the next zoom with the shadow price of the marginal zoom later in the patrol (c in Section 1). Estimate c from logs as mistakes saved per extra zoom near the end of the budget; if the cap is rarely hit, c reduces to the 1-2 s of time cost.
- (Derived) A full joint POMDP over all men is unnecessary. Beliefs factor per candidate, plus a re-ID coupling term for repeats. Per-candidate 1-D/2-D DP tables plus a one-step index across candidates is the CPU-feasible design (microseconds per decision).

### Gaps
- No measured numbers were found for UAV zoom-camera person verification comparing information-driven and task-driven look selection.
- The 2021 RadarCon and 2021 review statements were read only through search summaries, not the full texts.

## 3. Decision rules for irreversible reports with symmetric costs: calibration, combining looks, "report now vs look again"

### Takeaway
With symmetric costs the terminal rule reduces to a threshold near 0.5 on a CALIBRATED probability (exact form in the Inferences). Thresholds like 0.6 on a raw score only mean something after calibration. Temperature/Platt scaling is cheap and robust with small data. Detection confidence is miscalibrated in a way that depends on box position and size. Summing per-look log-odds assumes independent looks and becomes over-confident when looks are correlated.

### Cited Findings
- Temperature scaling: q̂ = max_k softmax(z/T)_k, with one scalar T fitted by NLL on a validation set. "Temperature scaling does not affect the model's accuracy." It is "by far the fastest method" (about 10 conjugate-gradient iterations, a fraction of a second). — [Guo et al. 2017](https://ar5iv.labs.arxiv.org/html/1706.04599)
- ECE (%, 15 bins) from Guo et al. 2017. — [Guo et al. 2017](https://ar5iv.labs.arxiv.org/html/1706.04599)

| Model | Uncal. | Hist. binning | Isotonic | BBQ | Temperature | Vector | Matrix |
|---|---|---|---|---|---|---|---|
| CIFAR-100 ResNet-110 | 16.53 | 2.66 | 4.99 | 5.46 | 1.26 | 1.32 | 25.49 |
| CIFAR-100 DenseNet-40 | 10.37 | 2.68 | 4.51 | 3.59 | 1.18 | 1.09 | 21.87 |
| ImageNet ResNet-152 | 5.48 | 4.36 | 4.77 | 3.56 | 1.86 | 2.23 | – |

  - Histogram binning "typically outperforms isotonic regression and BBQ".
  - Calibration models with tens of thousands of parameters "will overfit to a small validation set".
  - Validation sets ranged from 5,000 (CIFAR) to 25,000 (ImageNet) images; the smallest was 872 (SST binary).
- Isotonic regression works better than Platt scaling when enough data is available. — [Wikipedia: Platt scaling](https://en.wikipedia.org/wiki/Platt_scaling)
- scikit-learn: sigmoid calibration is preferable "when there is few calibration data"; isotonic when the curve is non-sigmoid and "many additional data" exist. — [scikit-learn calibration docs](https://scikit-learn.org/0.22/modules/calibration.html). The original Platt vs isotonic comparison is [Niculescu-Mizil & Caruana ICML 2005](https://mlanthology.org/icml/2005/niculescumizil2005icml-predicting).
- Küppers et al. 2020, box-aware detector calibration. — [Küppers et al. 2020](https://ar5iv.labs.arxiv.org/html/2004.13546)
  - Object-detector confidence is miscalibrated depending on box position and size.
  - Box-aware calibration on (cx, cy, w, h) is applied as a black-box post-process.
  - D-ECE at IoU 0.6 on COCO val 2017 (70/30 split, 20 repeats), confidence only: Faster R-CNN R50 19.235 → 0.890 with histogram binning; R-FCN 11.675 → 1.178; SSD 6.648 → 1.278.
  - Faster R-CNN with full box info: 15.255 → 4.935 (logistic, dependent).
  - Histogram binning suits low-dimensional or large data; logistic or beta calibration suits higher-dimensional mappings, "particularly with limited data".
  - The number of bins grows exponentially with dimensions, which "makes the histogram binning prone to overfitting".
- Naive Bayes (summing per-feature log-odds under an independence assumption) gives posteriors that go to 0 or 1 exponentially with the number of features. They come out bimodal and over-confident, which motivates a learned calibration on top of the summed score. — [Bennett 2000, CMU-CS-00-155](https://www.microsoft.com/en-us/research/?p=354140)
- A face-capture camera patent estimates, per target, the probability that a usable frontal face image already exists. It then predicts the viewing condition and the success probability of a new capture before steering the camera, i.e. "probability already done" × "probability the next look helps". — [US patent 10110801](https://patents.justia.com/patent/10110801) (via search snippet)

### Inferences
- (Derived) Terminal rule with symmetric unit costs. Reporting costs (1−p) + p(1−b)k; not reporting costs p.
  - k = 1 means a bad-box report on a real man costs one mistake and he can still be reported later at no extra cost. Report iff p(1 + b) > 1, i.e. p > 1/(1+b) (b = 1 → 0.5; b = 0.8 → 0.556; b = 0.5 → 0.667).
  - k = 2 means the bad-box report also burns him (he is then effectively missed). Report iff p·b > 0.5, i.e. P(valid report) > 0.5.

  The benchmark rule ("reported exactly once with a good box") suggests k = 2 is closer. That makes the terminal rule "report iff P(person ∧ inside ∧ new ∧ good box) > 0.5", before counting the option to look again (Section 1 table).
- (Derived) Validity factorises approximately: P(valid) ≈ P(person | looks) · P(inside | position estimate) · P(not already reported | embedding + position) · P(good box | box features).
  - Each factor can be calibrated separately on logged flights with Platt/logistic. That is 2 parameters each, robust with a few hundred labelled looks.
  - P(inside) can be Φ(signed distance to fence / σ_pos), with σ_pos measured from logs, replacing the hard "≥ 1 m" rule.
- (Derived) The box gate as a decision: holding for a better box is worth it iff p·k·[(1−b) − (1−h)(1−E[b_best])] > c + p·h (one-step look-ahead, p fixed).
  - Example with b = 0.6, E[b_best] = 0.8, k = 1, c ≈ 0: hold if h = 0.1 (0.22 > 0.10), but report now if h = 0.3 (0.26 < 0.30).
  - So a gate that ignores the leaving risk and always holds trades bad boxes for misses on exactly the high-hazard men. That fits the observed "4x fewer bad boxes, as many men lost".
- (Derived) Combining looks: logit(p_t) = logit(p_0) + w·Σ_i [logit(s_i) − logit(π_train)].
  - s_i is the calibrated per-look score and π_train the training prior.
  - w ≤ 1 is a fitted discount for correlation between looks of the same man (same pose and light, 1-2 s apart).
  - Fit w (and an n-looks term) by logistic regression of ground truth on [Σ logit, n_looks, max logit] over logged tracks. A w well below 1 means looks are strongly dependent and the naive sum is over-confident (Bennett's effect).
- (Derived) Calibrate on hold-out flights in the deployment regime (day vs night, range bins), because Küppers shows miscalibration varies with box position and size. A 2-D table (score bin × range bin), or a logistic with range as a feature, fits easily within 50 MB / 500 ms.

### Gaps
- No source measures how correlated repeated zoom looks of the same person are, or gives a published discount factor for dependent looks in detection. This must be measured on our own logs.
- No published "report vs look again" threshold table was found for person verification with a fleeing-target hazard; the Section 1 table is illustrative.
- The isotonic-vs-Platt sample-size break-even was found only as qualitative guidance (scikit-learn docs), not as a measured number.

## 4. Zoom scheduling among several candidates: index policies, greedy VOI, deadline-aware scheduling, PTZ results

### Takeaway
Restless-bandit (Whittle / marginal-productivity) indices beat one-step greedy by only about 1-5 % in tracking cost. Deadline-aware scheduling (weighting by residual time to exit) and look-ahead matter much more in PTZ "look at who" problems, where naive "leaves first" or current-position greedy schedulers lose many targets. All the successful PTZ schedulers are cheap (linear in targets, under 30 ms for 15 targets).

### Cited Findings
- Krishnamurthy & Evans (IEEE TSP 49(12), 2001) formulate multitarget beam scheduling as a multi-armed bandit whose arms are hidden Markov models (a POMDP). They give a finite-dimensional algorithm for the Gittins index and suboptimal approximations. — [dblp](https://dblp.org/rec/journals/tsp/KrishnamurthyE01); [Univ. Melbourne record](https://findanexpert.unimelb.edu.au/scholarlywork/247908-hidden-markov-model-multiarm-bandits--a-methodology-for-beam-scheduling-in-multitarget-tracking)
- Niño-Mora & Villar model Kalman-filter multitarget tracking as a restless bandit and use a marginal-productivity (Whittle) index policy. It is reported nearly optimal as the number of targets grows with radars per target fixed. — [Niño-Mora & Villar working paper](https://e-archivo.uc3m.es/bitstream/handle/10016/8013/ws101506.pdf?sequence=1) (via search summary)
- Whittle/MP index vs greedy (N = 8 targets, 100 Monte Carlo runs, discount 0.9), total discounted cost. — [Non-myopic beam scheduling, arXiv 2312.07858](https://arxiv.org/html/2312.07858v1)

| Case | Whittle / MP | Myopic | Variance or trace greedy |
|---|---|---|---|
| K=1 radar | 823.19 | 868.71 | 871.19 |
| K=2 | 400.53 | 405.85 | 406.17 |
| K=3 | 284.65 | 293.80 | 293.72 |
| 4-D states, K=1 | 4364.18 | 4480.28 | 4436.27 |

  - Gap to a Lagrangian lower bound: "about 3.0%" for Whittle, vs 7.8 % (myopic) and 8.0 % (variance greedy).
  - Indices are recomputed each slot by value iteration over a 100-step truncated horizon, linear in the number of targets for scalar states.
  - Targets never leave in this model, and indexability is unproven for multi-dimensional states.
- Decision-theoretic PTZ control (Natarajan, Hoang, Low, Kankanhalli, AAMAS 2012). — [Natarajan et al. 2012](https://www.comp.nus.edu.sg/~lowkh/pubs/aamas2012p.pdf)
  - An MDP that trades the number of observed targets against resolution.
  - Exploiting conditional independence of targets cuts policy computation from exponential to linear in targets: offline O(|T|²|C|ⁿ), online O(|A|m).
  - "High-quality surveillance of up to 50 targets in real time."
  - It outperformed Krahnstoever's current-location scheduler, round robin ("Systematic") and static cameras "in all cases". The margin was largest when targets were fast and clustered and the zoom field of view was narrow, and it stayed better with a mis-specified motion model.
  - Real test with 3 AXIS 214 PTZ cameras and up to 6 robots; numbers are in figures only.
- Single PTZ camera capturing faces of several pedestrians (multi-strand graph). — [Multi-strand graph PTZ tracker](https://ar5iv.labs.arxiv.org/html/1506.08485)
  - One-step argmax of a labelling score S_L(v) = E_s(v)(αS_F + βS_P); the camera zooms in only if S_L exceeds a constant zoom-out score.
  - Already-labelled targets score zero.
  - 414 Matlab simulations: labelled-tracklet ratio M > 0.85 at 15 expected join/split ambiguities, vs 0.55 for a naive scheduler that picks the unlabelled target predicted to leave first.
- PTZ scheduling, per the related-work section of Neves & Proença (AVSS 2015). — [Neves & Proença 2015](https://www.di.ubi.pt/~hugomcp/doc/AVSS15.pdf)
  - Costello et al. weighted targets by residual time to exit and minimised the expected weighted loss (sum of the weights of unobserved targets).
  - Bimbo & Pernici solved a kinetic TSP exhaustively, only for the six targets with the shortest deadlines.
  - Qureshi & Terzopoulos used weighted round robin with multi-class FCFS, where the class is the number of times a person has been imaged.
  - Their own MRF scheduler plans "in less than 30 ms for 15 targets", 108x faster than exhaustive search at N = 15, against ~600 ms per PTZ move and shot.
  - Observation rate improved vs FCFS, EDF, random and prior methods (plots only, y-axis 0.8-1.0).
- Costello & Wang (CDC-ECC 2005) pose camera tasking for identification as machine scheduling, with each person a job with a predicted deadline. Over 200 traffic sequences they compare earliest-deadline-first with distributed load balancing. Load balancing wins on average under congestion but "does not dominate EDF". — [Costello & Wang 2005](https://skoge.folk.ntnu.no/prost/proceedings/cdc-ecc05/pdffiles/papers/2339.pdf)
- Costello, Diehl, Banerjee, Fisher (VSSN 2004), "Scheduling an active camera to observe people", evaluate candidate scheduling policies in a simulation built from real active-camera data. — [Scilit record](https://scilit.net/publications/280ab37908877e5ab23634eb075dfb3b) (abstract only)
- 2025 PTZ work combines Kalman motion prediction with a dynamic network-flow scheduler (later a set-cover scheduler) for crowded scenes. — [arXiv 2505.04596](https://arxiv.org/html/2505.04596v1) (snippet only)

### Inferences
- (Derived) Proposed priority index for the next zoom, per candidate i: I_i = V_i(defer one slot) − V_i(zoom now), where V_i is the per-candidate DP value from Section 1 (expected mistakes).
  - Deferring costs h_i·p_i (he may leave) plus the lost information; zooming now costs one slot.
  - This is a one-step "regret of waiting" index: restless-bandit in spirit (unwatched men still move and leave) and cheap (two table lookups per candidate).
  - Candidates with I_i below the zoom shadow price c are not zoomed.
- (Derived) The evidence suggests the bigger gains come from the deadline/hazard term, not from exact index optimality.
  - Hazard/prediction gains: Kreucher 22 % → 11 % track loss; multi-strand M 0.85 vs 0.55; Natarajan's predictive MDP beating the current-position greedy scheduler.
  - Exact-index gains: Whittle vs myopic only 1-5 %.
  - So the first change worth testing is adding an h·p urgency term and an "already resolved → zero value" term, not a full restless-bandit solver.
- (Derived) "Leaves first" alone is a poor rule (0.55 vs 0.85 in the multi-strand study). Urgency must be multiplied by how much a look would change the decision (VOI); otherwise zooms are spent on near-certain or hopeless candidates.
- (Derived) Repeat-report risk enters as P(already reported) per candidate, analogous to the patent's "probability a usable image already exists". A candidate likely to be an already-reported man has low p and so a low index, unless one look would resolve identity, which the VOI term captures.
- (Derived) Gittins optimality does not carry over to the report decision itself: reports are irrevocable, and the survey notes Gittins policies need actions that are not irrevocable. Keep the structure "index for where to look + per-candidate optimal-stopping table for when to report".

### Gaps
- No published UAV-specific "which person to zoom" scheduler with measured detection or identification accuracy was found. The PTZ results come from fixed cameras and simulations, mostly reported in plots.
- The Qureshi & Terzopoulos and Bimbo & Pernici numbers were seen only second-hand, through the AVSS 2015 related-work section.
- No study was found that measures how much a hazard of fleeing on hearing the drone changes optimal camera scheduling.

## 5. Small open-source implementations usable on CPU

### Takeaway
The needed pieces are small. Calibration (Platt, temperature, histogram, including box-aware detection calibration) is available under permissive licences. General POMDP solvers exist but are overkill, and the best-known offline solver (SARSOP/APPL) is GPL. A 1-D/2-D backward-induction table (numpy, seconds offline, microseconds online) is simpler than any library.

### Cited Findings
- netcal offers histogram binning, isotonic, ENIR, BBQ, Platt/logistic, temperature and beta calibration. It has an object-detection mode via `detection=True` that uses box information in a multidimensional histogram. Its licence switched from MPL-2.0 to Apache-2.0 at v1.2.0; the latest release found is 1.3.6 (Aug 2024). — [netcal on PyPI](https://pypi.org/project/netcal/)
- Küppers et al. publish their multivariate detection calibration code (calibration-framework repository). — [Küppers et al. 2020](https://ar5iv.labs.arxiv.org/html/2004.13546)
- scikit-learn provides sigmoid (Platt) and isotonic calibration, with guidance on when to use each. — [scikit-learn calibration docs](https://scikit-learn.org/0.22/modules/calibration.html)
- pomdp-py is "MIT license", a Python + Cython framework for building and solving POMDPs. — [pomdp-py GitHub](https://github.com/h2r/pomdp-py)
- SARSOP.jl wraps the APPL library, which is GNU GPL v2.0. — [SARSOP.jl](https://github.com/JuliaPOMDP/SARSOP.jl). POMDPs.jl is the Julia framework around such solvers. — [POMDPs.jl](https://github.com/sisl/POMDPs.jl)

### Inferences
- (Derived) For the 2-core / 500 ms / 50 MB budget:
  - Offline, fit Platt/logistic calibrators (a few parameters each).
  - Offline, solve the per-candidate stopping DP over a grid, e.g. 200 p-bins × 10 b-bins × 10 h-bins × a few c values ≈ 20k cells, kilobytes in size. Use the numpy snippet in Section 1, extended to the box dimension.
  - Online, decisions are table lookups plus one index per candidate; no POMDP library is needed at decision time.
- (Derived) If a library is wanted for experiments, prefer MIT/Apache tools (pomdp-py, netcal, scikit-learn) and avoid shipping GPL APPL/SARSOP code inside a submission.

### Gaps
- The licences of POMDPs.jl and NativeSARSOP were not verified, and scikit-learn's BSD licence was not checked on a fetched page this session.
- No open-source implementation was found for either:
  - a Frazier-Yu-style deadline SPRT;
  - a PTZ "look at who" scheduler (multi-strand graph, AVSS MRF) with a stated licence.
