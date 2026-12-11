# Search and patrol planning against targets who react to the searcher's noise

Scope: one drone, 17-24 m AGL, at most 5 m/s, 390 s patrol. Intruders (1-5) come in through one fence hole, all are inside by about 240 s, and none leave before 300 s unless alarmed. Each hears the drone within a 3-D distance of 20-50 m, then freezes 40 %, hides 25 %, keeps working 20 % or runs 15 %. The wide camera works to about 40-55 m. The 7x zoom confirms to about 100 m when pointed. Pictures never alarm. Every mistake costs the same.

Labels used throughout:
- **[derived]**: my own arithmetic or reasoning from the cited material.
- **[snippet]**: the fact comes only from a search-engine summary because the full page was blocked or unreadable. Treat it with lower confidence.

## 1. Classical search theory with reactive or evading targets (Koopman, Stone, Washburn; targets that move when they detect the searcher; "noisy searcher")

### Takeaway
Classical search theory has few closed-form results for a target that is *triggered* by hearing the searcher. The relevant pieces are:
- **Search-evasion games**: the evader knows where the searcher has been.
- **Active/passive sensing**: the target counter-detects the searcher's emissions before it is detected. The best searcher policy lies between always-on and never-on.
- **Sweep-confinement bounds**: these give the minimum sweep speed for an evader that runs at speed V_T.

Applied to this setting, the bounds show that once a man is alarmed, a 5 m/s drone cannot reliably re-find a 3 m/s runner unless his position is known to within roughly 20 m. Detection therefore has to come *before* alarm. The only sensor here that out-ranges the hearing distance is the zoom (about 98 m horizontal against a hearing radius of at most about 46 m).

### Cited Findings
- **Washburn, "Search-Evasion Game in a Fixed Region" (Operations Research 28(6), 1980, pp. 1290-1298).** A Searcher tries to trap an Evader. The Evader knows where all past traps were placed and must stay inside a fixed region. The payoff is the mean time to capture. Only the abstract was available; the value of the game and the strategies were not retrieved. — [IDEAS/RePEc abstract](https://ideas.repec.org/a/inm/oropre/v28y1980i6p1290-1298.html)
- **Intermittent active sensing against an evasive target (arXiv 1312.5224).**
  - The searcher has an active sensor (sonar, radar or lidar). The target has only a passive sensor and can detect the searcher's emissions before the searcher detects it.
  - The searcher therefore alternates passive and active periods to surprise the target. The passive period is chosen to minimise missed detection opportunities; the active period to maximise the sensor's average detection width over time.
  - The best strategy lies between always-on and never-on.
  - In this model the target sprints radially away faster than the searcher [snippet].
  - Only the abstract was read; no closed-form periods were retrieved.
  - — [arXiv abstract](https://arxiv.org/abs/1312.5224); [search snippet on target speed](https://arxiv.org/pdf/1312.5224)
- **Francos & Bruckstein, "Search for Smart Evaders with Sweeping Agents".** I read the full text.
  - A smart evader "detects and responds to the motions of searchers by performing optimal evasive maneuvers".
  - Setting: a line sensor of total length 2r sweeps a circular evader region of radius R0. Evaders move at speeds up to V_T.
  - **Theorem 1:** no sweep can even confine the evaders if the sweeper speed is below V_LB = π·R0·V_T / r. The reason is that the best "cleaning rate" is 2·r·V_s, while the uncertain region grows at least as fast as a circle does.
  - For a circular sweep pattern the required speed is V_c ≥ (2π + arcsin(r/R0))·R0·V_T / r. For example, R0 = 100, r = 10, V_T = 1 gives V_c = 63.8. This is more than twice the process-independent lower bound.
  - A single circular traversal cannot achieve confinement.
  - — [arXiv 1905.04006](https://arxiv.org/pdf/1905.04006)
- **Two-cell search for an evading target.** If the two cells differ at all in detectability, the optimal plan puts "a rather large concentration of search effort in the more favourable cell" [snippet]. The snippet dates the paper to 1978, but the ScienceDirect identifier suggests EJOR 1981. — [ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/0377221781900072)
- **Search games in general.** Blackwell's result: the hider's optimal mixed strategy hides in every location with nonzero probability, and the searcher can build an optimal mixed strategy from a set of search sequences. For mobile hiders, optimal searcher plans are often cyclic or randomized sweeps [snippet]. — [Wikipedia: Search game](https://en.wikipedia.org/wiki/Search_game)
- **Hohzaki's search allocation games.**
  - These are two-person zero-sum games: the searcher distributes search resources over space and time, and the target moves to evade.
  - Variants cover:
    - false contacts from signal-processing noise and look-alike objects (Kekka & Hohzaki 2014);
    - an evader under an energy constraint;
    - a searcher with private information about its own sensor capability.
  - I found no Hohzaki model in which the target detects the searcher's signal and only then reacts.
  - — [Scientiae Mathematicae Japonicae (J-STAGE)](https://www.jstage.jst.go.jp/article/isms/76/3/76_497/_article/-char/en); [SPBU game theory paper](https://gametheory.spbu.ru/article/download/13256/9115/43282)
- **Speed-gated detection.** One search model has a searcher that switches between a fast speed V, at which it cannot find the target, and a slower speed v_l, at which it can [snippet]. A 2025 robotics paper gives guaranteed detection at slow speed and only probabilistic detection at fast speed, and derives competitive bounds [snippet]. — [arXiv 2505.09429](https://arxiv.org/html/2505.09429v1); [intermittent search strategies, arXiv 1104.0639](https://arxiv.org/pdf/1104.0639)
- **The objective changes the plan.** Minimising expected search time and maximising the probability of detection by a fixed time lead to different optimal plans (Washburn, NPS) [snippet]. — [NPS: Dynamic.pdf](https://faculty.nps.edu/awashburn/docs/Dynamic.pdf)

### Inferences
- **[derived] Sensor range against counter-detection range is the whole game.**
  - The hearing distance is 3-D, 20-50 m. At 20 m AGL the horizontal hearing radius is sqrt(H² − h²):

| 3-D hearing distance H | Horizontal radius at h = 17 m | at h = 20 m | at h = 24 m |
|---|---|---|---|
| 20 m | 10.5 m | 0 m | 0 m |
| 27 m | 21.0 m | 18.1 m | 12.4 m |
| 30 m | 24.7 m | 22.4 m | 18.0 m |
| 35 m | 30.6 m | 28.7 m | 25.5 m |
| 40 m | 36.2 m | 34.6 m | 32.0 m |
| 48 m | 44.9 m | 43.6 m | 41.6 m |
| 50 m | 47.0 m | 45.8 m | 43.9 m |

  - The wide camera's horizontal reach at 20 m AGL is about 34.6 m (40 m slant) to 51.2 m (55 m slant). The zoom's is about 98 m (100 m slant).
  - So for men with H ≳ 40 m, the wide camera does not out-range hearing at all, even pointed straight at them. Being heard first is structural for wide-camera search. This matches the observed failure mode: runners who hear the drone at 27-48 m before any picture.
  - Only the zoom out-ranges hearing, by about 2x. This is the same situation as an active/passive searcher whose quiet sensor out-ranges the target's counter-detection range: do the quiet search first and the loud action last.
- **[derived] Confinement-speed bound applied to an alarmed runner.**
  - Assumptions: sensor half-width r = 35-45 m (wide camera) and runner speed V_T = 3 m/s. The runner speed is my assumption; check the simulator.
  - V_LB = π·R0·V_T / r gives:
    - R0 = 10 m: 2.1-2.7 m/s;
    - R0 = 20 m: 4.2-5.4 m/s;
    - R0 = 30 m: 6.3-8.1 m/s;
    - R0 = 50 m: 10.5-13.5 m/s.
  - So a 5 m/s drone can only hope to contain a runner whose position is known to within about 20 m when he bolts. Hearing at 27-48 m with no picture means the uncertainty radius is already at least the hearing radius, which is above the bound.
  - For a 1.5 m/s walker the limit rises to about R0 = 37-48 m (R0 ≤ 5·r/(1.5π), derived from the same formula). For a 3 m/s runner it is R0 ≤ 5·r/(3π), about 19-24 m.
  - Conclusion: after an unseen alarm, search effort is better spent elsewhere than chasing. The fix has to be to see first.
- **[derived] Two-cell result.** Concentrate effort where detectability is higher. In this setting that means the hole (every man passes it) and the zone that the zoom can view from outside hearing range.

### Gaps
- I could not open a source for Koopman's random-search law, P = 1 − exp(−W·v·t/A), or for Stone's uniformly optimal effort allocation. They are standard textbook results (Koopman, *Search and Screening*; Stone, *Theory of Optimal Search*) but were not verified in this session. The Koopman book appears as reference [1] in [Francos & Bruckstein](https://arxiv.org/pdf/1905.04006).
- The Washburn NPS report NPS55-78-3 is a scanned PDF that could not be read. No result on a "noisy searcher" game (searcher detectable by the hider) was found under that name.
- No closed-form "search for a target that freezes or hides on detecting the searcher" result was found. The freeze and hide reactions here change detectability rather than position, which is closer to the two-cell detectability model than to pursuit-evasion.

## 2. Pursuit-evasion and visibility-based search with a limited-range sensor and a detection-triggered evader; graph-search formulations

### Takeaway
The robotics literature on guaranteed search ("clearing" with possible recontamination) assumes evaders that are arbitrarily fast or have bounded speed and see everything. Its useful transfers to this setting are three:
1. Reason about a **cleared region** that grows outward from a safe boundary.
2. Guard the **only recontamination point** (the fence hole).
3. Accept that no sweep can clear a region against evaders that are alerted at a range greater than the sensor footprint and run faster than the critical speed.

### Cited Findings
- **Chung, Hollinger & Isler, "Search and Pursuit-Evasion in Mobile Robotics: A Survey" (Autonomous Robots 31:299-316, 2011).** The standard entry point. It gives a taxonomy of search problems by assumptions on searchers, targets and environment. Earlier pursuit-evasion surveys focused on graph search (Alspach 2004; Fomin & Thilikos 2008). — [Springer](https://link.springer.com/article/10.1007/s10514-011-9241-4); [open copy, HAL](https://hal.archives-ouvertes.fr/hal-01183372/file/Survey_Autonomous_Robots-authorFormat.pdf)
- **Sweeping against smart evaders (Francos & Bruckstein).**
  - The sweep keeps half of the sensor footprint outside the current evader region, to catch evaders moving outward.
  - The search ends when the evader region has shrunk below the sensor half-length r. If V_s / V_T exceeds the derived threshold, a final linear sweep clears it.
  - Most of the cleaning time is spent in the circular sweeping motions; inward advancement adds little.
  - Search patterns in this line of work combine spiral and linear sections, with disc or line sensors.
  - — [arXiv 1905.04006](https://arxiv.org/pdf/1905.04006); [related swarm version, arXiv 2005.01011](https://arxiv.org/pdf/2005.01011)
- **Adjacent work found but not read** (titles only):
  - pincer trajectories for guaranteed detection of evaders in multi-agent search;
  - deterministic against probabilistic methods for evasive targets (AAAI);
  - mobile target search with imperfect perception as a partially observable stochastic game (arXiv 2606.20232).
  - — [arXiv 2305.00533](https://arxiv.org/pdf/2305.00533); [AAAI](https://ojs.aaai.org/index.php/AAAI/article/download/11054/10913); [arXiv 2606.20232](https://arxiv.org/pdf/2606.20232)

### Inferences
- **[derived] Graph formulation that fits this field.**
  - Cut the field into cells, for example 25 m x 25 m.
  - Each cell is "unknown", "verified (men in it confirmed, or verified empty at time t)" or "contaminated".
  - Recontamination comes only through the hole (arrivals) and from men walking from the hole to their work spots.
  - The drone may only fly where its 3-D distance to every *unknown or contaminated* cell stays at or above about 50 m (worst-case hearing). Inside that limit it verifies cells with the zoom at up to about 98 m horizontal.
  - This is a "clearing with a safety buffer" problem. The safe zone is the band 50-98 m from the unknown frontier, plus everything already verified.
  - It is a cheap discrete planner (BFS or greedy over about 50-100 cells), well within 2 cores at 500 ms per frame.
- **[derived] Once every man is confirmed, alarming him costs nothing.** No further report is needed for him, and the rules count repeats as mistakes. So the loud, close, wide-camera pass belongs last, over only the cells the zoom could not verify (beyond 98 m, occluded, or ambiguous crews).
- **[derived] Men here work at fixed spots.** Before alarm they are almost static, so the hard pursuit-evasion assumptions (fast, omniscient evaders) do not apply until the moment of alarm. This is the strongest argument that the problem is a covert *static-target* search plus *arrival monitoring*, not a pursuit game.

### Gaps
- I did not find published capture or detection probabilities for a limited-range searcher against an evader triggered by its own detection range (counter-detection radius above sensor radius) in a bounded field.
- I did not read the full survey text, so the specific detection-probability theorems it contains were not extracted.

## 3. Stackelberg and game-theoretic patrolling (security games, randomized patrols, alarm-based patrolling); relevance when intruder timing is random

### Takeaway
Security-game randomization only pays against intruders who observe and exploit the patrol schedule. Here, arrival timing and the hearing reaction are fixed stochastic processes. Against a fixed distribution the best deterministic (Bayesian-optimal) plan is at least as good as any randomized mix [derived].

The most transferable game-theoretic result is from alarm-based patrolling. When a sensor reliably signals intruder presence, the optimal patroller strategy is to **stay in place, wait for the signal and respond**. This stays optimal even with non-negligible missed-detection rates. That is a formal backing for "park far off and watch the hole and field with the zoom".

### Cited Findings
- **Basilico, De Nittis & Gatti, "Adversarial patrolling with spatially uncertain alarm signals" (Artificial Intelligence 246, 2017).**
  - Targets have a value and a penetration time d: the intruder needs d turns to finish, and the defender must arrive within d.
  - The game splits into one signal-response game per start vertex plus a patrolling game.
  - Without false positives or missed detections, the optimal defender strategy is to stay at a fixed location, wait for a signal and respond as well as possible. This remains optimal with non-negligible missed-detection rates.
  - In the realistic Expo 2015 instance, static placement stayed optimal with false-positive rates up to 30 %.
  - Finding the optimal response is APX-hard on general graphs and NP-hard on trees, but polynomial on line and cycle graphs.
  - — [ar5iv full text](https://ar5iv.arxiv.org/html/1506.02850); [arXiv](https://arxiv.org/abs/1506.02850v1); multi-resource extension [arXiv 1606.02221](https://www.arxiv.org/abs/1606.02221)
- **Green security games (PAWS / CAPTURE).**
  - Patrol planning is modelled as a Stackelberg game.
  - From real poaching data: more patrolling in one region deters poaching there in the next time step, but displaces it to neighbouring regions.
  - Poachers mostly observe patrol effort only when rangers confiscate a snare. This argues against models in which poachers react to the rangers' *current* action.
  - — [arXiv 2006.12411](https://arxiv.org/html/2006.12411); [Harvard CRCS](https://crcs.seas.harvard.edu/publications/game-theory-ground-effect-increased-patrols-deterring-poachers)
- **Drone signalling in green security games.** Drone-assisted radio signalling outperformed earlier sound and light signalling. Flying below full speed to save energy did not degrade performance proportionally [snippet]. — [ScienceDirect 2022](https://www.sciencedirect.com/science/article/pii/S2667305322000230)
- **Randomized PTZ and robot patrols.** A successful patrol strategy mixes randomized schedules over deterministic ones, because predictable revisit intervals give strategic intruders a timing window [snippet]. — [patrol-infocom16](https://www2.cs.uh.edu/%7egnawali/papers/patrol-infocom16.pdf)
- **Finding a hider by an unknown deadline (Lin & Singham).** Against a worst-case Nature that knows the deadline, there is a randomized search strategy that simultaneously maximises the probability of detection by every deadline [snippet]. — [NPS Calhoun](https://calhoun.nps.edu/entities/publication/634d5f4b-515e-479d-aced-6f0c2c4f0b25)

### Inferences
- **[derived] Randomization buys nothing against a known arrival distribution.** Expected mistakes are linear in the mixing weights, so the best single pure plan is optimal. Randomize only if simulator intruders condition on the patrol, which the brief says they do not: timing is random and the reaction is a fixed hearing rule.
- **[derived] The "wait for alarm" result maps directly onto the fence hole.**
  - The hole is a spatially *certain* alarm location: every entrant must pass it.
  - A zoom aimed at the hole from 60-100 m (outside the 50 m hearing limit) is the "alarm sensor". The response is then a covert zoom look at the entrant's work spot, not a close approach.
  - Penetration time d corresponds to the 300 s rule (no one leaves before 300 s unless alarmed), so there is no deadline pressure to rush in.
- **[derived] Deterrence is the wrong objective.** Unlike poaching deterrence, here alarm is purely harmful: it causes runners, hiders and misses. The game-theory literature's emphasis on visible, deterrent patrols does not transfer.

### Gaps
- I found no security-game paper in which the intruder's response is triggered by hearing the patroller at a range (as opposed to observing the schedule). Alarm-patrolling models assume the intruder sees the patroller's position, which is closest but not the same.

## 4. Covert / stealthy UAV surveillance: staying out of the target's acoustic or visual detection range while observing

### Takeaway
Covert UAV trajectory planning is an active area. Most of it handles *visual* concealment (line-of-sight occlusion, appearing to be a routine transit flight) with distance-keeping. I found no paper that plans against an explicit *acoustic* detection radius.

The field evidence that exists:
- Drone noise behaves as a point source, losing about 6 dB per doubling of distance.
- People hear drones further away in quiet backgrounds.
- In wildlife work, target-oriented approaches disturb more than lawn-mower passes, and noise is attenuated above about 100 m AGL.
- A Namibian mock-poacher field trial logged when poachers first heard or saw the UAV, but its numbers could not be retrieved.

### Cited Findings
- **Covert urban surveillance (Chinese Journal of Aeronautics, 2026).** Sequential convex optimisation of online trajectories to minimise the probability of being detected. The distinctive idea is making the drone look like a routine transit flight rather than a surveillance run [snippet]. — [ScienceDirect](https://www.sciencedirect.com/science/article/pii/S1000936126002761)
- **Covert UAV-on-UAV video tracking.**
  - The monitoring UAV must keep the target in visual range while keeping its distance for covertness.
  - Covertness is scored as a weighted sum of "distance keeping" and "altitude changing", optimised by successive convex approximation and able to run online.
  - Only the abstract was read; no detection-probability model or numbers were available.
  - — [arXiv 2012.11887](https://arxiv.org/abs/2012.11887)
- **Multi-UAV covert video sensing of a ground target.** Plans line-of-sight-occlusion-free trajectories, and in a decentralised version trades off visual concealment, energy and path conflicts [snippet]. — [Remote Sensing 16(22):4273](https://dx.doi.org/10.3390/rs16224273); [ResearchGate](https://www.researchgate.net/publication/381895809_Decentralized_Trajectory_Planning_for_Covert_Video_Surveillance_of_a_Ground-Moving_Target_Using_Multiple_UAVs)
- **Survey of surveillance UAVs.** Defines covert trajectory planning as finding a path that minimises the UAV's visibility and detection by adversaries [snippet]. — [ACM Computing Surveys](https://dl.acm.org/doi/full/10.1145/3760389)
- **Drone acoustics.**
  - A drone behaves approximately as a point source, so its sound level drops about 6 dB per doubling of distance. Annoyance falls with distance and is higher in quieter soundscapes. — [Frontiers in Acoustics 2025](https://www.frontiersin.org/journals/acoustics/articles/10.3389/facou.2025.1624669/full)
  - A microphone device detected drones at 70-300 m. Audibility depends heavily on background noise; in quieter conditions the UAV is heard from further away [snippet]. — [Sensors 2019, 19, 1517](https://pdfs.semanticscholar.org/c11d/16e67c06af9bae4707d314ca9115cb2b734f.pdf)
  - Systematic data on the maximum distance at which people can still hear a drone are lacking [snippet]. — [Forum Acusticum 2025](https://dael.euracoustics.org/confs/fa2025/data/articles/000072.pdf)
  - In a signal-detection-theory field study, hearing the drone gave people only partial cues to its presence [snippet]. — [ResearchGate](https://www.researchgate.net/publication/327514162_Human_detection_of_drone_invasion_in_a_low-altitude_airspace_An_application_of_signal_detection_theory)
- **Anti-poaching field trial, Namibian arid savanna (bioRxiv 10.1101/660126).**
  - 118 mock-poacher trials (236 UAV-poacher interdiction scenarios) with two quadcopters and one fixed-wing.
  - Before each test they recorded wind speed and direction, flight altitude and speed, and camera angle. Mock poachers logged when they first heard the UAV, first saw it, and when it was overhead.
  - The authors concluded UAVs are useful for patrol and interdiction partly because they can spot poachers.
  - The distances and figures were not retrievable (HTTP 403) [snippet].
  - — [bioRxiv PDF](https://www.biorxiv.org/content/10.1101/660126.full.pdf); [sciencegate record](https://www.sciencegate.app/document/10.1101/660126)
- **Detecting "poachers" from drones in miombo woodland.**
  - RGB detection depended on subject-background contrast, drone altitude and canopy density.
  - Thermal (TIR) detection depended on canopy density, the subject's distance from the flight centreline, and the analyst.
  - TIR improved human detection, especially at cooler times of day.
  - — [LJMU repository](https://researchonline.ljmu.ac.uk/id/eprint/10327/7/Detecting%20poachers%20with%20drones.pdf)
- **Wildlife disturbance review (PLOS ONE 2017).**
  - Animal reactions to small UAS (mostly fleeing) usually begin below 500 m, against 105 m-15 km for manned aircraft.
  - Target-oriented flights (direct or stepwise approaches) caused more reactions than lawn-mower flights. This was near-significant: the 90 % credible interval excluded zero, the 95 % did not.
  - Fuel engines caused more reactions than electric ones (near-significant).
  - Above about 100 m AGL, noise is attenuated.
  - Other studies found larger reaction distances for faster and more directional approaches.
  - Recommendations: fly as high as possible, avoid manoeuvres above animals, "avoid close-distance direct approaches and favor indirect ones", and place the ground station 100-300 m away.
  - — [PMC5479521](https://pmc.ncbi.nlm.nih.gov/articles/PMC5479521)

### Inferences
- **[derived] The covert-planning recipe that fits this setting** is "distance keeping plus disguise". Distance is the only lever available, consistent with the brief's earlier conclusion that distance is the only quiet tactic.
  - The drone's hearing envelope is a 3-D sphere of radius at most about 50 m.
  - The zoom confirms out to about 100 m slant.
  - The covert observation shell is therefore about 50-100 m slant from each candidate man position: about 46-98 m horizontal at 20 m AGL.
- **[derived] Wind.** The hearing radius varies 20-50 m, a factor of 2.5 or about 8 dB at 6 dB per doubling. The stand-off shell can sit about 2x closer on the side where the men are *upwind* of the drone (the drone is downwind, so sound carries away from them) than on the side where they are downwind.
  - This is a placement rule for a parked observer, not a sweep rule.
  - The parent's own earlier tests of wind-aware sweeps are not covered by these sources.
- **[derived] Lawn-mower against target-oriented approaches.** The wildlife evidence suggests lawn-mower passes alarm less than direct approaches. In this simulator, though, hearing is a pure 3-D distance threshold, so only the distance at the moment of closest approach matters. Approach style matters only if the simulator models directionality or speed.

### Gaps
- No published numbers were retrieved on how far people hear a 1-2 kg multirotor at 20 m AGL in fields with wind. The Namibian trial has this data but was blocked.
- No covert-UAV paper was found that uses an acoustic detection-probability model (versus visual LoS) in its trajectory optimisation.

## 5. "Wait then sweep" timing; persistent surveillance from a fixed stand-off point with a narrow zoom (pan-tilt scanning, revisit-rate optimisation); stationary versus moving targets

### Takeaway
The persistent-monitoring and PTZ-patrolling literature has cheap, precomputable solutions:
- Fixed closed paths with LP-optimised speed profiles keep a growing "uncertainty field" bounded.
- PTZ trajectories are scored by worst-case and average detection time; for *static* intruders the optimum reduces to a partition problem.

For this setting, the structure the evidence supports is covert-first, loud-last:
1. **0 to about 240 s:** park or slowly orbit outside hearing range (at least 50 m), watch the hole with the zoom and scan the field with the zoom. Men are near-static and unalarmed, which is the easy, static case.
2. **About 240-390 s:** after all arrivals, a close wide-camera pass only over the areas the zoom could not verify. Alarming already-confirmed men costs nothing, and no new arrivals can be pushed out.

### Cited Findings
- **Smith, Schwager & Rus, "Persistent Robotic Tasks: Monitoring and Sweeping in Changing Environments" (IEEE T-RO 28(2):410-426, 2012).**
  - The environment is an accumulation function that grows where it is unobserved.
  - Robots follow fixed closed paths and control only their speed.
  - A linear program over speed basis functions finds a controller that keeps the field bounded. A second LP minimises the maximum field value. If the LP is infeasible, no controller in that basis can keep the field bounded.
  - The controllers are robust to modelling errors and stochastic disturbances, and extend to several robots without communication.
  - — [arXiv 1102.0603](https://arxiv.org/abs/1102.0603); [ICRA 2011 version](https://ece.uwaterloo.ca/~sl2smith/papers/2011ICRA_Persistent_Tasks.pdf)
- **PTZ and camera patrolling.**
  - Camera trajectories are scored by worst-case detection time (WDT) and average detection time (ADT).
  - For static intruders, optimal trajectories reduce to a continuous graph-partitioning problem. Dynamic intruders need the partition combined with a schedule.
  - An asynchronous distributed algorithm converges to an optimal solution [snippet].
  - — [DTIC ADA564527](https://apps.dtic.mil/sti/pdfs/ADA564527.pdf); [Padua paper](https://automatica.dei.unipd.it/wp-content/uploads/2022/03/main_definitivo_noBlu.pdf); [IEEE 6675813](https://ieeexplore.ieee.org/document/6675813/keywords)
- **PTZ scheduling under minimum dwell time.** Schedules rotation and dwell to maximise priority-weighted monitoring, subject to a minimum monitoring time per object [snippet]. — [NYCU ICATI19](https://people.cs.nycu.edu.tw/~wangyc/publications/conferences/c036-icati19-camera.pdf)
- **Kalman prediction plus dynamic network-flow scheduling for PTZ tasks in real time (arXiv 2505.04596).** [snippet] — [arXiv](https://arxiv.org/html/2505.04596v1)
- **Random arrival time.**
  - "Raid recognition": a target arrives at a random time, with a cost for declaring arrival too early and a cost proportional to the lag between arrival and detection. The optimal sequential strategy comes from a functional equation [snippet].
  - Search with an unknown deadline has a randomized strategy that is optimal for every deadline at once [snippet].
  - — [DTIC AD0601641](https://apps.dtic.mil/sti/pdfs/AD0601641.pdf); [NPS Calhoun](https://calhoun.nps.edu/entities/publication/634d5f4b-515e-479d-aced-6f0c2c4f0b25)
- **Alarm patrolling.** Stay in place and respond to signals, which is optimal even with missed detections; see Q3. — [ar5iv 1506.02850](https://ar5iv.arxiv.org/html/1506.02850)

### Inferences
- **[derived] Zoom budget.** The real camera field of view must be checked in the simulator.
  - With a 70-90° wide field of view, 7x zoom gives about 11-16° horizontal: tan(θz/2) = tan(θw/2)/7.
  - That covers about 16-23 m of width at 80 m range and 12-17 m at 60 m.
  - A 360° ring takes about 23-32 frames, or 12-16 s at 500 ms per frame, ignoring gimbal slew and any multi-frame confirmation.
  - A 90° sector on the field takes about 6-8 frames, roughly 3-4 s.
  - At 20 m AGL and about 80 m range, the depression angle is about 14°, so even a narrow vertical field of view covers a deep ground band. The ground depth per row has to come from the simulator's actual vertical field of view.
  - So a parked zoom can revisit an entire field-side sector every few seconds. That is far faster than the arrival process (1-5 men over about 240 s) and the 60 s or more that men keep working at fixed spots.
- **[derived] Static against moving targets.** Unalarmed men walk from the hole to a work spot, then stay there. The hole-to-spot walk is the only moving phase.
  - Watching the hole catches every entrant at a known point. This is the alarm signal of Q3.
  - A follow-up zoom look along the walk direction, or at the work spot once he stops, confirms him while he is static. That makes it the "static intruder" partition case, where deterministic coverage is optimal.
- **[derived] Timing rule implied by the rules.** All men are inside by about 240 s and nobody leaves before 300 s unless alarmed.
  - Any loud action before 240 s risks scaring a later arrival as he steps through the hole. The brief lists this as one of the two main sources of unreported runners.
  - Any loud action after confirmation is free.
  - So the expected-cost-minimising schedule is: covert until about 240 s, then loud over unverified areas only. Loud actions before 240 s are justified only for zones the zoom cannot see.
- **[derived] Cheap at run time.** A fixed stand-off waypoint list with an LP- or greedy-precomputed zoom pointing schedule, plus a "hole alarm" event handler, needs negligible CPU compared with the 500 ms vision budget.
- **[derived] Risk.** This brief and the project's memory note that an earlier stand-off fence watch helped lone men but hurt crews. Zoom stand-off views of bunched crews face occlusion and identity ambiguity, so the close pass after 240 s may need to target crews specifically.

### Gaps
- No published result was found that gives the optimal *start time* of a sweep for a given arrival-time distribution and deadline in a form usable directly here. The DTIC raid-recognition report is the closest; only its abstract-level description was seen.
- No measured PTZ detection rates for humans at 60-100 m from about 20 m AGL were found. Zoom confirm probability at range is a simulator parameter to measure.

## 6. Approach geometry: upwind, from altitude, or along the fence; evidence of reduced detection by targets

### Takeaway
The field evidence is mostly from wildlife:
- Vertical, overhead approaches provoke more reactions than horizontal ones.
- Approach speed and repeated approaches had no significant effect in the main bird experiment.
- Target-oriented approaches disturb more than lawn-mower passes.
- Altitude and horizontal distance dominate response probability for ground mammals (below about 60 m AGL combined with within about 100 m horizontal triggered most species).

In this simulator, hearing is a 3-D distance threshold (20-50 m), so:
- **Altitude within 17-24 m** cuts the horizontal hearing radius by only about 3 m for 48 m listeners and about 9 m for 27 m listeners [derived].
- **Wind side** changes the radius by up to 2.5x [derived from the brief].
- **The zoom stand-off** removes the need to approach at all.

### Cited Findings
- **Vas et al., "Approaching birds with drones" (Biology Letters 2015)** [secondary reports].
  - In 80 % of flights the drone got within 4 m of mallards, flamingos and greenshanks without observable reaction.
  - Vertical approaches (90°, from directly above, predator-like) were more likely to provoke a reaction.
  - Approach speed, drone colour and repeated approaches had no significant effect.
  - — [Popular Science summary](https://www.popsci.com/how-not-fly-drones-around-birds/); [10,000 Birds](https://10000birds.com/attack-of-the-drones.htm)
- **Predatory drone shapes.** Red-winged blackbirds perceived drones with predatory features as riskier than common multirotor or fixed-wing models [snippet]. — [Dryad dataset](https://datadryad.org/dataset/doi:10.5061/dryad.brv15dv66)
- **Systematic review (PLOS ONE 2017).**
  - Target-oriented flights produced more reactions than lawn-mower flights.
  - Other studies report vertical approaches more disturbing than horizontal ones, and faster, more directional approaches provoking reactions at larger distances.
  - Recommendations: indirect approaches, highest feasible altitude, ground station 100-300 m from the area.
  - — [PMC5479521](https://pmc.ncbi.nlm.nih.gov/articles/PMC5479521)
- **Seven herbivore species in Botswana (Scientific Reports 2019).**
  - VTOL drones below 60 m AGL and within 100 m horizontally triggered behavioural responses in most species.
  - Altitude, distance and species were the main factors. Elephant, giraffe, wildebeest and zebra were the most reactive; impala and lechwe the least.
  - [snippet; the full page was blocked by a browser check]
  - — [PMC6375938](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC6375938/)
- **Nesting-bird meta-analysis (17 studies, 2023).** Flights above 50 m showed no evidence of disturbance [snippet]. — [Journal of Field Ornithology via DOAJ](https://doaj.org/article/c4cdbd6960dc4767acefe57e376fd6c2)
- **2025 review.** Altitude, speed, approach distance and noise level are the key operational variables. Terrestrial mammals remain under-studied [snippet]. — [NSF PAR](https://par.nsf.gov/biblio/10611534-impact-drone-disturbances-wildlife-review); [Preprints.org](https://www.preprints.org/manuscript/202503.0892/v1)

### Inferences
- **[derived] Altitude.**
  - Going from 17 to 24 m AGL shrinks the horizontal hearing radius by 3.3 m at H = 48 m, by 5.1 m at H = 35 m, and by 8.6 m at H = 27 m.
  - The same change shrinks the wide camera's horizontal reach by 2.8-4.2 m (55 m and 40 m slant).
  - So flying high (24 m) helps most against short-range listeners (H ≈ 20-30 m: hearing radius 0-18 m at 24 m AGL). It barely helps against the 40-50 m listeners who produce the unreported runners.
- **[derived] Upwind approach.** If the simulator's hearing range is longest when the man is downwind of the drone, then approaching with the drone downwind of the man, i.e. flying into the wind toward him, minimises his hearing radius. Pair this with a parked zoom look from just outside the *minimum* hearing radius on that side.
  - For lane sweeps this has to be weighed against the brief's note that earlier research found distance to be the only quiet tactic.
  - The wildlife literature has no wind-direction results.
- **[derived] Along the fence.**
  - The hole is the single choke point. Flying near the fence near the hole is the worst geometry, because it alarms new arrivals as they step through (one of the two main sources of unreported runners).
  - The hole should be watched from at least about 50 m slant, preferably on its downwind side, with the zoom: 50-100 m slant, about 46-98 m horizontal at 20 m AGL.
- **[derived] Direct, target-oriented closing moves.** Wildlife evidence says they alarm more. In this simulator they matter only through the minimum 3-D distance reached. A zoom confirmation removes the need for any closing move toward an unalarmed man.

### Gaps
- No human-subject field data on drone approach direction, altitude or wind side against detection by people on the ground were found. The Namibian mock-poacher trial has such logs but the numbers were not retrievable.
- No source was found on hunting or stalking practice (approaching game from downwind) with quantified detection distances.
