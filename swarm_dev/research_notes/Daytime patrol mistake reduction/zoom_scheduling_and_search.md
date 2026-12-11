# Zoom scheduling and search for one wide + zoom patrol drone (daytime)

Scope: which figure to zoom at next, when to leave a target, how to catch brief or running intruders, how to trade coverage against dwell. One drone, wide + zoom colour cameras, about 6 min patrol, 2 CPU cores, planning well under 100 ms per decision.

Source depth: read in full text or full HTML: Neves & Proenca 2015, Ilie & Welch 2011 (related work), Agmon et al. 2008 (model + preliminaries), Merati & Castanon 2025, Alpern et al. 2020, Kadota et al. 2018 (first half), Paillet et al. 2014, Smith et al. 2009 (abstract page). Everything else is abstract or search-snippet level and is marked "(snippet)". Years marked "~" are from memory and were not re-checked against a fetched page.

---

## 1. PTZ / zoom scheduling for multi-target surveillance: which simple policies come close to optimal, and which priority features matter?

### Takeaway
For small target counts (here crews of 1-5) the best cheap scheduler in the literature is a brute-force ordering of the at most 6 most urgent targets using predicted positions and slew times, re-planned continuously; plain first-come-first-served and plain earliest-deadline-first lose because they ignore slew time, and nearest-first greedy ignores deadlines. The priority features that recur in almost every system are: predicted time before the target leaves, number of times already imaged (never-imaged first), slew cost from the current aim, and expected quality of the shot.

### Cited Findings

**Problem statement and baselines (wide "master" + zoom "slave")**
- Standard set-up: a wide camera detects and tracks everyone and tells the zoom camera where to point; there are usually more targets than zoom cameras, so a schedule is needed "to maximize the number of targets imaged and the number of shots taken from each one" (Neves & Proenca, AVSS 2015). — [Neves & Proenca 2015](https://www.di.ubi.pt/~hugomcp/doc/AVSS15.pdf)
- Exhaustive ordering costs O(N!); the same paper states the real-time limit for exhaustive search is about six targets, citing Del Bimbo & Pernici. — [Neves & Proenca 2015](https://www.di.ubi.pt/~hugomcp/doc/AVSS15.pdf)
- Costello et al. (2004) were the first to define the single-zoom-camera saccade problem. They borrowed a packet-routing policy ("Current Minloss Throughput Optimal"): each target is weighted by its residual time before leaving the scene and the sequence is built to minimise the expected weighted loss, i.e. the summed weight of targets never observed. — [Neves & Proenca 2015, related work](https://www.di.ubi.pt/~hugomcp/doc/AVSS15.pdf); original listing: [Costello et al. 2004](https://scilit.com/publications/280ab37908877e5ab23634eb075dfb3b)
- Costello et al. cast the problem as multi-class scheduling in which the class of a target is set mainly by the number of times it has already been observed. — [Ilie & Welch 2011, related work](https://www.cs.unc.edu/~adyilie/Papers/Ilie2011aa.pdf)
- Costello & Wang (2005) pose it as machine scheduling: each person is a job that must be scheduled before a deadline; policies are earliest-deadline-first and a load-balancing variant (snippet). — [Costello & Wang 2005](https://skoge.folk.ntnu.no/prost/proceedings/cdc-ecc05/pdffiles/papers/2339.pdf)
- Qureshi & Terzopoulos (2005-2006) used greedy rules in a virtual pedestrian testbed: shortest-elapsed-time-first and weighted round robin across cameras; within one camera the waiting list is multi-class first-come-first-served where the class is the number of times the person has been imaged. Ilie & Welch describe the same work as demonstrating FCFS and EDF. — [Neves & Proenca 2015](https://www.di.ubi.pt/~hugomcp/doc/AVSS15.pdf); [Ilie & Welch 2011](https://www.cs.unc.edu/~adyilie/Papers/Ilie2011aa.pdf); [Qureshi & Terzopoulos 2006](https://link.springer.com/doi/10.1007/s00530-006-0059-4)
- Del Bimbo & Pernici (2006) model saccade planning as a kinetic travelling-salesman problem (cities move). Since no polynomial solution is known, they solve it exactly by exhaustive search for only the six targets with the shortest deadlines. — [Neves & Proenca 2015](https://www.di.ubi.pt/~hugomcp/doc/AVSS15.pdf); original: [Del Bimbo & Pernici 2006](https://www.micc.unifi.it/pernici/index_files/PRL2006.pdf)
- Krahnstoever et al. (~2008): best-first heuristic; targets are graph nodes, transition costs depend on distance to the camera and expected time to exit; candidate schedules are scored by a probabilistic objective, the success probability of the biometric (close-up) task. — [Neves & Proenca 2015](https://www.di.ubi.pt/~hugomcp/doc/AVSS15.pdf); [Ilie & Welch 2011](https://www.cs.unc.edu/~adyilie/Papers/Ilie2011aa.pdf)
- Lim et al. (~2007): predict "task visibility intervals" (the time window in which a task on a target is feasible), build a directed acyclic graph ordered by interval start, solve as max-flow with dynamic programming, plus greedy heuristics. — [Neves & Proenca 2015](https://www.di.ubi.pt/~hugomcp/doc/AVSS15.pdf); [Lim et al.](https://www.academia.edu/19507821/Task_Scheduling_in_Large_Camera_Networks)

**Head-to-head evidence (Neves & Proenca 2015; 20 x 40 m scene, camera at 5 m, 100 simulated runs, up to 15 targets, walks generated from real tracks)**
- Their scheduler (a graph model over "position in the sequence", solved by loopy belief propagation) uses two cost terms only: slew time between predicted target positions (constant-velocity prediction at the time each target would be reached) and a deadline term that forbids putting a nearly-expired target late in the sequence and puts it first at zero cost. — [Neves & Proenca 2015](https://www.di.ubi.pt/~hugomcp/doc/AVSS15.pdf)
- Against the "naive" FCFS and EDF baselines it completes a tour of N people faster, "allowing the camera to repeat the acquisition sooner and thus collect more pictures". — [Neves & Proenca 2015](https://www.di.ubi.pt/~hugomcp/doc/AVSS15.pdf)
- It could NOT improve on Del Bimbo & Pernici's exhaustive-over-six method for N <= 6 targets; the gain appears only above six. — [Neves & Proenca 2015](https://www.di.ubi.pt/~hugomcp/doc/AVSS15.pdf)
- Nearest-first ("the best target is the one with the lowest transition cost", Krahnstoever) "can provide good approximations" but is beaten once the positions of the remaining targets are taken into account. — [Neves & Proenca 2015](https://www.di.ubi.pt/~hugomcp/doc/AVSS15.pdf)
- Observation rate (fraction of targets caught before their deadline) is higher than both Krahnstoever and the exhaustive-over-six method for larger N, because those two "are mainly concerned with the minimization of tour cost" (plot range 0.8-1.0; exact values not tabulated). — [Neves & Proenca 2015](https://www.di.ubi.pt/~hugomcp/doc/AVSS15.pdf)
- Compute: under 30 ms for 15 targets on a 3.5 GHz desktop core, 108 times faster than exhaustive search at N = 15; for comparison the camera needs on average 600 ms to move and take one shot. — [Neves & Proenca 2015](https://www.di.ubi.pt/~hugomcp/doc/AVSS15.pdf)

**Recent flow formulation with group shots (Merati & Castanon 2025)**
- Kalman prediction per track; integer network-flow schedule over a horizon; fixed regions must be re-seen at least once every T periods; track arcs are valued by predicted exit time, cluster size and viewing direction, and "departing tracks get exponentially larger values the sooner they leave". A greedy set-cover step groups tracks that fit in one zoomed view. — [Merati & Castanon 2025](https://arxiv.org/html/2505.04596v1)
- Timing assumptions: 1 s to re-aim regardless of angle, about 2 s capture, so about 3 s per interrogation. — [Merati & Castanon 2025](https://arxiv.org/html/2505.04596v1)
- Results (simulation, 300 x 160 ft area, 400-450 pedestrians in 450 s, three zoom cameras): master-slave baseline covers 0.766 / 0.738 of pedestrians (two load levels); flexible scheduling 0.992 / 0.953; adding group shots 0.9975 / 0.9978, and average wait drops 35.7 -> 28.1 s and 45.2 -> 29.9 s. So the group shot matters most under high load (missed 4.7 % -> 0.2 %). No comparison against greedy or EDF, no repeated trials. — [Merati & Castanon 2025](https://arxiv.org/html/2505.04596v1)
- Compute: peak planning time 51 ms with a generic LP solver on a laptop-class CPU; largest graph 367 vertices, 1326 arcs. — [Merati & Castanon 2025](https://arxiv.org/html/2505.04596v1)

**Information-gain target selection and look-ahead**
- Denzler et al. select camera parameters (including focal length) by minimising expected conditional entropy of the state estimate; Deutsch et al. extend this to several steps of look-ahead. — [Ilie & Welch 2011](https://www.cs.unc.edu/~adyilie/Papers/Ilie2011aa.pdf)
- Sommerlade & Reid (2008, 2010): zoom gives resolution or field of view "but not simultaneously"; they treat it as exploration versus exploitation. Uncertainty of tracked targets comes from a Kalman filter; the unobserved rest of the scene is a background Poisson process of possible new targets; the pan/tilt/zoom setting is chosen to maximise expected information gain, and the 2010 paper claims the desired behaviours arise "without the need for hand crafted rules" (snippet). — [Sommerlade & Reid 2008](https://mlanthology.org/cvpr/2008/sommerlade2008cvpr-information); [PDF](https://facerec.ece.wisc.edu/cameranet/sommerlade08.pdf); [Ilie & Welch 2011](https://www.cs.unc.edu/~adyilie/Papers/Ilie2011aa.pdf)
- Salvagnini et al. (2015), single PTZ camera, several pedestrians: next pose (pan, tilt, focal length) chosen for maximum information gain, either myopically (current step) or non-myopically (multi-step look-ahead over plausible target displacements). Reported conclusion on synthetic data, realistic simulation and real trials: "non-myopic strategies are particularly suited for PTZ camera management" (snippet; no numbers extracted). — [Salvagnini et al. 2015](https://iris.univr.it/handle/11562/932909)

**Restless-bandit / index policies**
- Radar beam scheduling is commonly modelled as a restless bandit: one arm per target, the arm's state (track error) evolves differently when looked at or not. Exact solution is intractable; index policies give each target a scalar priority and serve the highest. Proving indexability for Kalman-filter dynamics is hard (2023, snippet). — [arXiv 2312.07858](https://arxiv.org/html/2312.07858v1)
- Nino-Mora & Villar (~2009): a marginal-productivity index for multi-target tracking with scalar Kalman dynamics; reported to perform close to optimal as the number of targets grows (snippet). — [Nino-Mora & Villar](https://e-archivo.uc3m.es/bitstream/handle/10016/8013/ws101506.pdf?sequence=1)
- A 2024 review-style statement: the Whittle index had not yet been studied in practical multi-target tracking, and for multi-dimensional covariance states it is "at present elusive" (snippet). — [Sensors 2024, 24(23) 7755](https://www.mdpi.com/1424-8220/24/23/7755)
- Learned index policies (Sarsa / Q-learning, 2024) exist for heterogeneous targets and use Whittle's policy as the benchmark (snippet; offline tool only). — [arXiv 2402.12015](https://arxiv.org/html/2402.12015v1)
- Closed-form index for a closely related problem (Kadota et al. 2018: serve one of M sources per slot, service succeeds with probability p_i, source weight a_i, h_i = time since last successful service):
  - Greedy "serve the largest age" is optimal when all sources are symmetric.
  - Max-Weight rule: serve argmax p_i * a_i * h_i * (h_i + 2).
  - Whittle index (one slot per frame): C_i = p_i * a_i * h_i * (h_i + (2 - p_i)/p_i).
  - Best stationary random policy: serve i with probability proportional to sqrt(a_i / p_i); it is within a factor 2 of optimal.
  - Simulations: Max-Weight and Whittle index are comparable to the dynamic-programming optimum on small networks and beat greedy and random on large ones. — [Kadota et al. 2018](https://ar5iv.labs.arxiv.org/html/1801.01803)
  - The journal abstract states guarantees of 2 (randomised), 4 (Max-Weight) and 8 (Whittle) times the minimum, and that Max-Weight "achieve[s] near optimal performance" in every simulated configuration (snippet). The arXiv text read here gives ratio formulas rather than the constant 8, so treat "8" as abstract-level. — [Kadota et al., ToN 2018](https://par.nsf.gov//servlets/purl/10066502)

### Inferences
- With at most 5-6 unconfirmed figures in view, exhaustive ordering is both the method that was not beaten in the only head-to-head test found (N <= 6) and trivially cheap: 5! = 120 orders, 6! = 720, each scored with a handful of slew-time look-ups on constant-velocity predicted positions. That is far below 1 ms in compiled code and a few ms in plain Python. Execute only the first saccade, then re-plan next frame (receding horizon). Score an order by (number of figures reached before their predicted deadline, then total time).
- A two-level priority copies what Costello and Qureshi found necessary: class 0 = never zoomed, class 1 = zoomed but close-up not yet good enough, class 2 = confirmed. Strictly serve lower classes first. This is the direct fix for "time spent re-zooming at men already confirmed while a new man goes unvisited": a confirmed man is never selected while any class-0/1 figure is feasible.
- Feasibility filter before ordering: slack_i = (time before figure i is predicted lost) - (re-aim time + capture time). If slack_i < 0 the figure cannot be confirmed by zoom any more; drop it from the zoom queue (and hand it to the wide-camera fallback, section 5) instead of burning a saccade.
- If a single scalar index is preferred to enumeration, the forms above suggest: priority_i = need_i * q_i * urgency_i - k * slew_i, with need_i = 1 for unconfirmed (0 for confirmed), q_i = expected probability the close-up will be good (pixel size, speed), urgency rising steeply as slack_i falls (Merati uses an exponential in time-to-exit), and slew_i in seconds. The Kadota form p * a * h * (h + c) is the right shape for "time since last look" terms: quadratic in age, linear in success probability.
- Group shots: when two or more unconfirmed figures fit inside one zoom frame at an acceptable pixel size, treat them as one job (set-cover step). In the one study that isolates this, it removed most remaining misses under load. Crews entering through one hole are the natural case.
- Look-ahead helps (Salvagnini; Neves versus nearest-first), but the cheap version of look-ahead is exactly the exhaustive ordering above; full information-theoretic or POMDP planning is unnecessary at N <= 6 and is best used offline to tune the weights of the index.
- Literature timing for one saccade (0.4-0.6 s latency plus motion; 0.6 s move-and-shoot; 1 s re-aim + 2 s capture) matches the "about a second or more to re-aim" here, so the published trade-offs transfer without rescaling.

### Gaps
- Costello et al. 2004 and Qureshi & Terzopoulos full results (how much EDF or the weighted-loss policy beat FCFS, effect of pre-emption) were not readable here; only third-party summaries were.
- No paper found that reports an optimality gap for an index rule specifically on zoom scheduling with slew costs; the near-optimality evidence for index policies comes from radar and wireless scheduling, where switching is free.
- Classic scheduling facts often quoted with this problem (EDF is optimal on one machine when a feasible schedule exists and switching is free; EDF degrades badly under overload) are textbook results that I did not re-verify against a fetched source.
- Krahnstoever (~2008) and Lim (~2007) years are from memory.

---

## 2. Scheduling with deadlines and switching costs: what translates into a cheap "visit the target about to disappear first" rule?

### Takeaway
Theory says the general moving-target tour problem is hard to approximate, so nobody solves it at scale online; what works is (a) exact enumeration on a short urgency-sorted list, and (b) in the routing literature, "longest feasible path" policies: among all orders, pick the one that reaches the most targets before their deadlines, which is not the same as always taking the most urgent one. Pure "most urgent first" wastes saccades on targets that cannot be reached in time.

### Cited Findings
- Moving-target (kinetic) TSP, Helvig, Robins & Zelikovsky (2003): targets move at constant velocity; a (1 + alpha)-approximation exists when only few targets move, alpha being the ratio of the best static-TSP heuristic (snippet). — [Helvig et al. 2003](https://www.cs.virginia.edu/~robins/papers/The_Moving_Target_Traveling_Salesman_Problem.pdf)
- Hammar & Nilsson (1999): kinetic TSP cannot be approximated better than a factor 2 even with two moving points, and not better than 2^Omega(sqrt n) in general in polynomial time unless P = NP, even with bounded velocity; a polynomial-time approximation scheme exists when all points share the same velocity (snippet). — [Hammar & Nilsson 1999](https://link.springer.com/doi/10.1007/3-540-48523-6_36)
- Recent exact / bounding solvers treat each moving target as having a time window in which it must be visited (2023-2024); these are offline-grade solvers (snippet). — [Philip et al. 2023](https://arxiv.org/pdf/2312.05499); [Philip et al. 2024](https://arxiv.org/pdf/2403.04917)
- Deadline TSP (static nodes with deadlines, visit as many as possible) has approximation schemes in doubling metrics (2024, snippet); background only. — [arXiv 2405.00818](https://arxiv.org/pdf/2405.00818)
- Practical compromise used in PTZ work: solve the kinetic TSP exactly, by exhaustive search, only for the six targets with the shortest deadlines (Del Bimbo & Pernici 2006). — [Neves & Proenca 2015](https://www.di.ubi.pt/~hugomcp/doc/AVSS15.pdf)
- Boundary guarding with translating targets, Smith, Bopardikar & Bullo (2009): targets arrive continuously and move at constant speed toward a line they must not reach; one vehicle maximises the fraction captured. The "Longest Path" policy computes the longest path in a directed acyclic reachability graph (edge i -> j if j can still be caught after i); it has a proven lower bound on capture fraction, is optimal when targets start far from the line, and is numerically near-optimal elsewhere. For slow targets and high arrival rate, a policy that serves fractions of the translating minimum Hamiltonian path is within a small constant factor of optimal. — [Smith, Bopardikar & Bullo 2009](https://arxiv.org/abs/0908.3929)
- Dynamic vehicle routing with exact service times, Bopardikar, Smith & Bullo (2014): again a longest-path policy, with two analytic lower bounds on the fraction served and a comparison against a non-causal optimal policy that knows future arrivals (snippet). — [Bopardikar, Smith & Bullo 2014](https://ece.uwaterloo.ca/~sl2smith/papers/2014TRO_DVRtimewindows.pdf)
- Dynamic vehicle routing with time windows and customer impatience, Pavone, Bisnik, Frazzoli & Isler (2009): requests appear at random and expire after a random patience known only through prior statistics; the objective is the fraction of requests missed (snippet). — [Pavone et al. 2009](https://dspace.mit.edu/handle/1721.1/58729)
- Pavone & Frazzoli (2010): with random deadlines, the question becomes how much service capacity is needed for a target steady-state success probability, i.e. below some capacity no policy reaches the target (snippet). — [Pavone & Frazzoli 2010](https://stanfordasl.github.io/wp-content/papercite-data/pdf/Pavone.Frazzoli.ICRA10.pdf)
- Costello's weighted-loss policy weights targets by residual time to exit and minimises the summed weight of targets never observed, rather than serving strictly in deadline order. — [Neves & Proenca 2015](https://www.di.ubi.pt/~hugomcp/doc/AVSS15.pdf)
- A patent-level description of the common baseline: rank targets by estimated deadline (when they leave the area) and solve the single-camera version as a travelling-salesman-type problem (snippet). — [US 10110801](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/10110801)

### Inferences
- Cheap rule that follows from the longest-path results: build the reachability relation on the unconfirmed figures (j is reachable after i if arrival time at j, using predicted positions and re-aim + capture times, is before j's deadline) and choose the order that confirms the most figures; break ties by serving the smallest-slack figure first. For N <= 6 this is the same enumeration as in section 1; for larger N use dynamic programming over figures sorted by deadline, O(N^2).
- "Most urgent first" should be read as "most urgent among those still reachable". A figure whose slack is already negative must not be chosen: the routing papers measure success as fraction served, and a wasted saccade (about 1-3 s) costs one other figure.
- When load exceeds capacity (more figures than can be visited before they leave), no ordering rule fixes it (Pavone & Frazzoli); the remedies are to shorten service (accept a shorter dwell or a group shot) or lengthen deadlines (stand-off so the figure does not bolt, section 7).
- Deadline estimate for a figure, computed from the wide-camera track: min(time to reach the fence hole or site edge at current velocity, time to leave the wide camera's footprint given the drone's own motion, time to reach cover). A constant-velocity estimate is what every cited system uses.

### Gaps
- No source found that gives a competitive ratio for a simple online rule (EDF, nearest-first, smallest-slack) with slew costs and moving targets; the hardness results explain why.
- Details of the Pavone policies (which rule is used in light versus heavy load) were not readable here.

---

## 3. Search for briefly present or newly arriving targets: revisit time versus probability of catching an intruder who stays T seconds; fence line versus interior

### Takeaway
The cleanest closed form is from continuous patrolling games: on a closed loop of length mu (in seconds of travel) an intruder who needs alpha seconds at any point is intercepted with probability alpha / mu, and never more; an out-and-back line gives alpha / (mu + alpha). Catch probability is therefore simply (time present) / (revisit period), so a 15 s visitor is only caught reliably if every candidate entry point is re-seen about every 15-20 s; that is only achievable if the set to be watched is kept short (the fence line, not the interior) or the sensor reach is long (zoom or wide view from height).

### Cited Findings
- Continuous patrolling game, Alpern, Bui, Lidbetter & Papadaki (2020): network of total length mu, patroller at unit speed, attacker picks a point and a time interval of length alpha; payoff = probability the patroller is at that point at some time during the interval.
  - General upper bound: V <= alpha / mu (attacker picks a uniformly random point).
  - If a closed tour of length L visits every point k times at least alpha apart, V >= k * alpha / L.
  - Circle and any Eulerian network: V = alpha / mu (for alpha <= mu); optimal patrol is the Eulerian tour repeated with a uniformly random starting phase.
  - Line segment: V = alpha / (mu + alpha).
  - Networks with l leaves (dead ends), short attacks: V = alpha / (mu + l * alpha / 2); the optimal tour waits alpha at each dead end.
  - The game is trivially won by the patroller only when alpha is at least the length of the shortest closed covering tour (at most 2 * mu). — [Alpern et al. 2020](https://ar5iv.arxiv.org/html/2008.07369)
- The earlier discrete patrolling games (Alpern, Morton & Papadaki 2011) gave bounds but exact values only in limited cases; the line graph was solved in 2016 and "the solution is very complicated even for that simple graph". — [Alpern et al. 2020](https://ar5iv.arxiv.org/html/2008.07369); [Papadaki et al. 2016](https://strathprints.strath.ac.uk/55777/8/Papadaki_etal_OR2016_patrolling_the_border.pdf)
- Persistent monitoring, Alamdari, Fata & Smith (2012): find a closed walk minimising the maximum weighted latency (longest gap between visits to a point, times its importance). NP-hard; O(log n) and O(log rho) approximations, rho = ratio of largest to smallest weight; constant-factor approximation when there are finitely many importance levels (snippet). — [Alamdari, Fata & Smith 2012](https://arxiv.org/abs/1202.5619)
- Multi-robot version with latency constraints (2019): each point has a maximum allowed time between visits; the problem is how many robots are needed (snippet). — [Asghar et al. 2019](https://arxiv.org/pdf/1903.06105)
- In a camera scheduler, the same idea appears as a hard constraint: fixed regions "must be revisited at least once every T periods", with target interrogations fitted around it. — [Merati & Castanon 2025](https://arxiv.org/html/2505.04596v1)
- Age-based scheduling result (Kadota et al. 2018): with unequal weights a_i and unequal success probabilities p_i, the best fixed-frequency policy visits item i with frequency proportional to sqrt(a_i / p_i), and the adaptive Max-Weight rule picks argmax p_i * a_i * h_i * (h_i + 2) where h_i is time since last successful look. — [Kadota et al. 2018](https://ar5iv.labs.arxiv.org/html/1801.01803)
- New-arrival model for active cameras: Sommerlade & Reid add a background Poisson process for targets that may appear in parts of the scene not currently observed, so that the value of looking away from current targets grows with time since that area was last seen (snippet). — [Sommerlade & Reid 2008](https://mlanthology.org/cvpr/2008/sommerlade2008cvpr-information); [Ilie & Welch 2011](https://www.cs.unc.edu/~adyilie/Papers/Ilie2011aa.pdf)

### Inferences
- Rule of thumb for non-adversarial random arrivals: if a point is re-seen with period R and an intruder is visible there for T, P(caught) = min(1, T / R); if the sensor footprint keeps the point in view for f seconds on each pass, P = min(1, (T + f) / R). Examples for T = 15 s: R = 30 s gives 0.5, R = 60 s gives 0.25, R = 120 s gives 0.125; 0.9 needs R of about 17 s. This is the alpha / mu formula read as time fractions.
- Prefer closed loops to out-and-back sweeps over the same ground: alpha / mu versus alpha / (mu + alpha) for a line of the same length that must be traversed both ways (e.g. mu = 60 s, alpha = 15 s: 0.25 on a loop of length 60 versus 0.20 on a line of length 60).
- Because every intruder enters through the fence, the arrival set is one-dimensional (about 1200 m of fence for a 300 x 300 m site) while the interior is two-dimensional. The alpha / mu law says catch probability is inversely proportional to the length of what must be watched, so arrival detection should be organised around the fence line and the interior should be covered for the coverage score and for men already inside. A drone at speed v whose wide camera sees the fence at stand-off needs a loop time of 1200 / v; if the wide view (or the zoom camera used as a long-range scanner) can see both the near and the far fence at once, the effective loop length halves.
- Arrivals stop at about 200 s of a roughly 360 s patrol. Before 200 s, fence revisit period is the quantity to minimise; after 200 s no new holes appear, so the remaining time is better spent on confirming known figures and filling coverage.
- Square-root rule for unequal fence segments: if a segment is k times more likely to be an entry point (or k times harder to detect on), look at it sqrt(k) times as often, not k times.
- Cheap implementation: keep an "age" per fence segment and per coverage cell (time since last seen by the wide camera at adequate pixel size); steer the sweep toward argmax weight * age * (age + c) discounted by travel time; force a sweep step whenever any fence segment's age exceeds a hard limit. This is a table update per frame, negligible compute.
- The short-stay intruders in this problem ("inside 15 s or less and bolt") are short-stay because they hear the drone, so T is not fixed: approaching shortens it. The patrol-game formula still applies to the time between entry and the first good look, which argues for looking at long range (section 7).

### Gaps
- No empirical study was found that measures catch probability of short-stay intruders against revisit period for an airborne camera; the relation above is theoretical.
- The classical random-search formula from search theory (detection probability 1 - exp(-sweep width * speed * time / area)) would give the interior-sweep analogue; it is not cited because no source for it was fetched.
- No source found that directly compares "watch the perimeter" with "sweep the interior" for intrusion detection by a single mobile camera.

---

## 4. Adversarial patrolling / security games: how often must each perimeter segment be seen to catch an intrusion of given duration?

### Takeaway
Two usable rules: (1) with penetration time t and a gap of d time units between successive patrol visits to a fence point, detection is certain only if t is about d or more, and some fence point is completely unprotected if t < d / 2 for a back-and-forth patroller; (2) if the intruder can observe the patrol, a deterministic loop is beaten whenever t < d, so the patrol must be randomised. In this problem intruders arrive at times unrelated to the drone's position, so the randomisation result matters less than the coverage-gap result.

### Cited Findings
- Perimeter patrol model, Agmon, Kraus & Kaminka (2008): closed fence divided into N segments, k robots spaced d = N / k apart, intruder needs t time units to get through and knows the patrol scheme. Robots continue with probability p and turn around with probability 1 - p. — [Agmon et al. 2008](https://u.cs.biu.ac.il/~agmon/AgmonICRA08.pdf)
- Worked example in the paper: 100 m fence, 4 robots at 1 m/s give a visit every 25 s at best; an intruder needing 20 s always succeeds against a deterministic patrol by entering just after a robot passes. — [Agmon et al. 2008](https://u.cs.biu.ac.il/~agmon/AgmonICRA08.pdf)
- Bounds stated in the paper: if t < floor(d / 2) there is at least one segment with zero detection probability whatever the robots do; if t > d - 2 a deterministic patrol detects with probability 1 everywhere; in between, the randomised patrol with an optimal p (found in polynomial time, O((N/k)^3)-type cost, recomputed per instance) maximises the minimum detection probability. — [Agmon et al. 2008](https://u.cs.biu.ac.il/~agmon/AgmonICRA08.pdf)
- Robots should be spread uniformly and move in a coordinated way; reducing the distance between consecutive robots raises detection probability in every segment (Lemmas 2-3). — [Agmon et al. 2008](https://u.cs.biu.ac.il/~agmon/AgmonICRA08.pdf)
- The journal version computes the detection probability at each perimeter point from a Markov-chain model of the patrol (snippet). — [Agmon et al., JAIR](https://jair.org/index.php/jair/article/download/10742/25658)
- Patrolling-game values (section 3): circle alpha / mu, line alpha / (mu + alpha); these are values against a worst-case intruder and are achieved by a fixed tour started at a random phase. — [Alpern et al. 2020](https://ar5iv.arxiv.org/html/2008.07369)
- Periodic patrolling on a line with attack duration 2 has a complete (but intricate) solution; for even periods any graph is solved through its fractional covering and independence numbers (snippet). — [Alpern, Lidbetter & Papadaki 2017](https://arxiv.org/pdf/1705.10399.pdf)
- Extensions exist for a patrol team that loses a member: a fixed, predictable reorganisation time can be exploited, so it is randomised (2019, snippet). — [Sless et al. 2019](https://u.cs.biu.ac.il/~agmon/SlessAIJ19.pdf)

### Inferences
- Translating Agmon's bounds to one drone: with one "robot", d is the full revisit period of the fence. An intrusion that is visible for t seconds is always caught only if the revisit period is no longer than about t; if the period is more than 2t, some stretch of fence is effectively never protected against a short visit when sweeping back and forth.
- Randomising the patrol only pays if intruders time their entry by watching the drone. If arrival times are independent of the drone (as with scripted arrivals in the first 200 s), a deterministic shortest loop is as good as a randomised one and has the smallest revisit period; randomisation would only lengthen it.
- These results make the capacity problem explicit: a 1200 m fence and a 15 s visit cannot be covered by a point-like sensor moving at drone speeds. The only levers are sensor reach along the fence (seeing a long stretch at once from height or with the zoom camera scanning the far fence) and making visits longer (not scaring the intruder into leaving).

### Gaps
- No closed form was found for a moving sensor with a finite footprint and imperfect detection per look; the papers assume certain detection on visit.
- Stackelberg security-game solvers (Basilico, Gatti, Amigoni and others) were not read; they need per-instance optimisation and are offline tools here.

---

## 5. Fast or fleeing targets: pursuit / track-while-scan, predictive aiming, wide-camera-only confirmation

### Takeaway
Aim where the figure will be after the camera delay, not where he is; use a small bank of motion hypotheses (straight plus turns) and widen the zoom when the motion model is uncertain, narrowing only when it is confident. For a runner the order of actions matters more than the dwell: zoom-out-and-catch first, then tighten.

### Cited Findings
- Measured delays on an off-the-shelf network PTZ camera, Paillet et al. (2014): about 300 ms pure latency that does not depend on the size of the move, plus motion time that does; total 400-550 ms for a 20 degree move; zoom is slower than pan/tilt. The authors note this delay makes plain feedback control unreliable. — [Paillet et al. 2014](https://scitepress.org/Papers/2014/46741/pdf/index.html)
- Their predictor is an interacting-multiple-model Kalman filter with one constant-velocity model and four turn models (quarter and half turns each way), stay-in-model probability 0.5; the most probable model's prediction is used to aim. — [Paillet et al. 2014](https://scitepress.org/Papers/2014/46741/pdf/index.html)
- Results (tracking precision / failures in 5 runs): quarter-turn scenario 77 % / 0 with multiple models versus 59 % / 2 with a single Kalman filter; half-turn 87 % / 0 versus 58 % / 4; long mixed sequence 93 % / 0 versus 85 % / 1; an appearance-triggered method with speed averaging got 61 % / 2. — [Paillet et al. 2014](https://scitepress.org/Papers/2014/46741/pdf/index.html)
- Zoom rule in the same paper: target height in the image is set to 20, 30 or 40 %; if confidence (linear-model probability combined with tracker confidence) falls below 50 % the zoom is reduced, above 85 % it is increased; zooming out is executed immediately, zooming in only together with a pan/tilt move. — [Paillet et al. 2014](https://scitepress.org/Papers/2014/46741/pdf/index.html)
- Failure modes reported: a single Kalman filter overshoots when the target turns back and the camera loses him; half-turns are the hardest; confidence can stay high while the target is at the image edge, so zoom corrects too late; with several people, the camera switches to bystanders who stay put. — [Paillet et al. 2014](https://scitepress.org/Papers/2014/46741/pdf/index.html)
- Schedulers plan with predicted positions: constant-velocity prediction at the time each target will be reached (Neves & Proenca 2015); Kalman prediction per track, with value rising exponentially for tracks about to leave (Merati & Castanon 2025). — [Neves & Proenca 2015](https://www.di.ubi.pt/~hugomcp/doc/AVSS15.pdf); [Merati & Castanon 2025](https://arxiv.org/html/2505.04596v1)
- In target-following drones, a common switching rule is to change from search to tracking only once detection confidence passes a threshold, and to fly a re-acquisition manoeuvre when the target is lost (2025, snippet). — [HUNT 2025](https://arxiv.org/pdf/2509.19452)
- Radar track-while-scan practice: the sensor must revisit each track often enough to notice when a manoeuvre starts and ends; adaptive revisit uses the estimated manoeuvre status instead of a fixed rate; and every beam spent on tracks is taken from search (snippet). — [MathWorks adaptive tracking example](https://uk.mathworks.com/help/radar/ug/adaptive-tracking-of-manuevering-targets-with-managed-radar.html); [MathWorks search-and-track example](https://de.mathworks.com/help/radar/ug/multibeam-radar-for-adaptive-search-and-track.html)

### Inferences
- Lead rule: aim the zoom at p + v * (t_latency + t_slew + half the capture time), with v from the wide-camera track. With about 1 s total delay a runner at 5-7 m/s moves 5-7 m, far more than a tight zoom frame, so un-led aiming will miss runners systematically; this alone can explain "runners who were never zoomed at".
- Field-of-view margin rule: choose the zoom so that the frame half-width is at least (speed uncertainty) * (total delay) plus the position error of the wide track. If the track is young (few frames) or the figure just changed speed, take the first shot at a wider zoom and tighten on the second; this is Paillet's "zoom out immediately, zoom in only when confident".
- A constant-velocity model plus two to four turn hypotheses costs a few dozen multiplications per figure per frame; it fits the limits easily and gave +18 to +29 points of tracking precision on turning targets in the cited test.
- Deadline for a runner: time to reach the fence at current velocity. A figure whose speed jumps (bolting) should jump to the head of the zoom queue if it is still reachable (slack >= 0) and unconfirmed, because its slack is collapsing; if it is not reachable, do not chase with the zoom but hand over to the wide camera.
- Wide-camera-only fallback (no source, engineering judgement): when slack < 0, accumulate evidence over several wide frames along the track (track length, consistent motion, repeated detections) and report from the best wide crop if the rules allow a lower-quality report; otherwise at least log the figure so later zoom time is not spent searching for him.
- Avoid the reported multi-person failure: after re-aiming, verify the figure in the zoom frame is the intended track (position and velocity consistent with the wide track) before counting the dwell.

### Gaps
- No paper found on confirming a person from the wide view alone when the zoom cannot get there (multi-frame aggregation of small figures as a substitute for a close-up); this is a real gap for 15-60 px figures.
- The classical radar rule for choosing the revisit interval from predicted track error relative to beamwidth (van Keuk & Blackman, 1993) could not be retrieved; I recall the threshold being a fraction of a beamwidth but did not verify it.
- No quantitative evidence found on lead-aiming for people running from a drone specifically.

---

## 6. Balancing coverage against dwell on targets: when to abandon a target and resume the sweep

### Takeaway
No source gives a universal leave rule. Three workable patterns recur: (1) a hard revisit constraint on areas with target work fitted around it; (2) a single value function in which unseen area gains value with time since last seen (arrival-rate model) and a target loses value once it is confirmed; (3) a fixed time budget for search with adaptive revisit of tracks. All three reduce to cheap comparisons of "gain per second here" against "gain per second elsewhere after paying the switch".

### Cited Findings
- Constraint pattern: regions must be revisited at least every T periods; target interrogations are scheduled in the remaining capacity (network-flow planner, 51 ms peak planning time). — [Merati & Castanon 2025](https://arxiv.org/html/2505.04596v1)
- Value pattern for a zoom camera: tracked targets' uncertainty (Kalman) versus a Poisson process of possible new targets in unobserved parts of the scene; the camera setting maximising expected information gain is chosen, which produces zoom-in on targets and periodic zoom-out / look-away without hand-written rules (snippet). — [Sommerlade & Reid 2008](https://mlanthology.org/cvpr/2008/sommerlade2008cvpr-information); [Ilie & Welch 2011](https://www.cs.unc.edu/~adyilie/Papers/Ilie2011aa.pdf)
- Sommerlade & Reid also evaluated random and first-come-first-served policies inside this framework. — [Ilie & Welch 2011](https://www.cs.unc.edu/~adyilie/Papers/Ilie2011aa.pdf)
- Task-success pattern: score candidate schedules by the probability that the close-up task succeeds for each target, so a target whose task is already done contributes nothing more. — [Ilie & Welch 2011 on Krahnstoever et al.](https://www.cs.unc.edu/~adyilie/Papers/Ilie2011aa.pdf)
- Joint search-and-track route planning for an aircraft, Pitre, Li & DelBalzo (2012): one metric quantifies the value of target information (not the raw information) so that detecting new targets and monitoring known ones are optimised jointly; solved with a modified particle-swarm optimiser, i.e. an offline-grade planner (snippet). — [Pitre dissertation / TAES 2012](https://scholarworks.uno.edu/td/1403)
- Multi-aircraft search with "controllable revisit" (2018): revisit effort is concentrated on sub-areas with large target probability or high uncertainty (snippet). — [Liu, Gao & Fu 2018](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC5982467/)
- A 2024 planner deliberately rewards revisiting target-rich areas, guided by model uncertainty, instead of always preferring unexplored ground (snippet). — [Drones 2024, 8(11) 606](https://mdpi.com/2504-446X/8/11/606)
- Search stops and tracking starts once the target state estimate is accurate enough (2025, snippet). — [Occlusion-aware search 2025](https://arxiv.org/pdf/2511.07822)
- Radar time-budget pattern: the sensor "must balance between providing enough beams centered on the tracked targets and leaving enough time to search for new targets"; ideally each target is updated as often and dwelt on as long as possible, but time is shared across functions (snippet). — [MathWorks search-and-track example](https://de.mathworks.com/help/radar/ug/multibeam-radar-for-adaptive-search-and-track.html); [DTIC ADA445310](https://apps.dtic.mil/sti/pdfs/ADA445310.pdf)
- Non-myopic planning over a few steps beat myopic choice for a single PTZ camera that must both detect and track (snippet). — [Salvagnini et al. 2015](https://iris.univr.it/handle/11562/932909)

### Inferences
- Leave rule for the zoom camera (cheap, from the task-success pattern): leave figure i as soon as its close-up passes the quality test (value of further dwell drops to zero), or when dwell has exceeded a cap without the quality score improving for k frames, or immediately when another unconfirmed figure's slack falls below (re-aim + capture) + margin. Never return to a confirmed figure while unconfirmed ones or stale fence segments exist.
- Leave rule for the drone path: holding near a target costs coverage and fence revisit. Use the constraint pattern: allow a hold only while every fence segment's age stays under its limit and the remaining time still suffices to finish the coverage sweep (time-to-go check: remaining sweep length / speed <= remaining patrol time - reserve). When the check fails, resume the sweep and let the zoom camera keep working on the figure from the moving drone.
- Since wide and zoom cameras are separate, most of the "search versus track" conflict disappears if the zoom can confirm from the sweep path: the wide camera keeps searching while the zoom confirms. The conflict returns only when the drone must deviate to bring a figure inside zoom range or keep it in the wide footprint; so plan sweep lanes so that every point passes within zoom confirmation range.
- Value-per-second comparison (form used by the information-gain papers, simplified): switch from the current activity to another when (expected gain of the other) / (switch time + its service time) exceeds the current marginal gain per second. With gains set to 1 per unconfirmed figure times success probability, and a small constant per unit of newly covered area, this is a handful of arithmetic operations.
- After the last possible arrival time (about 200 s), the arrival-rate term goes to zero: unseen area keeps only its coverage value, so the balance should shift toward confirming every remaining figure and then completing coverage.

### Gaps
- No quantitative rule (e.g. optimal dwell time versus number of waiting targets) was found for airborne wide + zoom systems; the papers give frameworks, not thresholds.
- The well-known foraging "marginal value" leave rule is the natural theory for when to abandon a patch; no source was fetched for it.
- Pitre et al.'s actual weighting of revisit against new-area search was not readable (abstract only).

---

## 7. Stand-off observation when targets react to drone noise: distance / altitude versus detection by people, and zoom use to keep distance

### Takeaway
Hard numbers for when people notice a small multirotor are scarce; what is solid is the physics (about 6 dB less per doubling of distance, strong dependence on background noise and on height) and that small drones can be audible at hundreds of metres in quiet surroundings. So in a quiet rural site "a few tens of metres" is an optimistic hearing radius, and the practical policy is to take the confirming close-up from as far as the zoom allows before closing in.

### Cited Findings
- Sound from a small multirotor decays at roughly 6 dB(A) per doubling of distance (snippet). — [Facta Universitatis study](https://casopisi.junis.ni.ac.rs/index.php/FUWorkLivEnvProt/article/download/13129/5611)
- A study cited in a UK aviation-regulator review reports a specific drone audible at 650 m in a rural setting (conditions not verified here; snippet). — [UK CAA review](https://www.caa.co.uk/publication/download/20247)
- Listening tests with a delivery drone at 60, 90 and 120 m height: annoyance fell as listener-to-drone distance increased and was higher in quieter surroundings (snippet). — [Frontiers in Acoustics 2025](https://www.frontiersin.org/journals/acoustics/articles/10.3389/facou.2025.1624669/full); [UK CAA publication](https://www.caa.co.uk/publication/download/25099)
- Responses to drone sound were highly sensitive to the drone's height above ground (snippet). — [Salford listening study, IJERPH 2022](https://mdpi.com/1660-4601/19/6/3152)
- Scobie & Hugenholtz (2016) measured the sound levels of two small unmanned aircraft (one a quadcopter) to derive minimum flight altitudes at which animals of different hearing sensitivity can no longer hear them; the most sensitive listener modelled (domestic cat) hears them from furthest away (snippet; numbers not retrievable, page blocked). — [Scobie & Hugenholtz 2016](https://doaj.org/article/576bd3caa56b4f83aba7a0cc47770501)
- A 2025 paper estimates the distance at which drone noise stays audible to people with a psychoacoustic model and finds that even basic automated acoustic detectors out-range human hearing (snippet). — [Forum Acusticum 2025](https://dael.euracoustics.org/confs/fa2025/data/articles/000072.pdf)
- On the sensing side, intermediate zoom that still resolves several targets in one view is an established mode ("coverage" approaches), as opposed to one-target saccades. — [Neves & Proenca 2015](https://www.di.ubi.pt/~hugomcp/doc/AVSS15.pdf)

### Inferences
- If intruders in the simulation react within a fixed hearing radius, the scheduling consequence is that a figure's deadline is created by the drone: outside the radius the figure does not bolt, so slack is large; inside it the clock starts. Therefore (a) take the first confirming close-up from outside the hearing radius whenever zoom reach allows, (b) plan lanes and holds so that the slant range to any unconfirmed figure stays above the radius plus a margin until he is confirmed, (c) only then let the path pass close for coverage.
- Zoom requirement scales linearly with distance: doubling stand-off needs double the focal length for the same pixels on target and halves the angular error budget, so lead-aiming (section 5) becomes more important at stand-off, not less.
- Height is the cheapest stand-off: slant range sqrt(h^2 + r^2) grows with altitude without lengthening the route, and a higher wide camera sees more fence per frame (shorter effective revisit period, section 3) at the price of smaller figures; the trade should be tuned against the wide detector's minimum reliable pixel size.
- First-look priority: a newly detected figure should pre-empt everything except a figure whose slack is about to expire, because his first close-up is cheapest before he has heard the drone.
- 6 dB per doubling means moving from 30 m to 60 m slant range is the same reduction as halving the acoustic power twice over; small increases in range near the hearing threshold matter, large ones far beyond it do not.

### Gaps
- No study was found that gives the distance at which a person on the ground notices a small quadcopter as a function of altitude and background noise in metres; available figures are annoyance ratings, a single 650 m audibility report, and wildlife hearing models.
- No operational guidance on covert observation distance for security drones was found in open sources.
- No source was found on combining stand-off distance with zoom scheduling (i.e. choosing where to fly so targets do not react while being confirmed); the inferences above are engineering reasoning.
