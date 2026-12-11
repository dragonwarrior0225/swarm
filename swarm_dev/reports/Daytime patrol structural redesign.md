# See first, count next, report once

The published evidence supports rebuilding the day patrol around three structural changes rather than more threshold tuning, and it explains why the tuning stalled. **First, fly covert first and loud last.** The 7x zoom confirms men out to about 98 m over the ground. The simulated hearing radius reaches at most 47-58 m over the ground. So every man can be found and confirmed from beyond earshot while the crew arrives, and the loud coverage pass belongs after about 240 s, when every man is inside and alarming one who is already reported costs nothing. Alarm-based patrolling theory finds "park, watch the choke point, respond" optimal even when the alarm sometimes misses. **Second, decide identity from a head count, not from matching each sighting.** Once look-alike men pass close to each other, identity-management theory shows that no single sighting can be assigned reliably, while the count stays exact. That is why every refit of the same-man rule only traded wrong holds for wrong new-man calls. Three pieces attack both remaining identity causes: a crew count taken where the men must pass or stand together, a small hypothesis set in which men are born only at the fence hole, and a report gate on the probability that more men are present than have been reported. **Third, replace the fixed 0.6 threshold and the box gate with a precomputed report / look-again / drop table.** Its thresholds fall only as the chance of losing the man before the next look rises. At stand-off that chance is near zero, which makes confident reports and box waits almost free. Perception and training are enablers. The main one is that a drone hovering at a stand-off station is a static camera, the setting in which stacking two or three frames lifted tiny-person AP50 from 51.2 to 76.9. This report's estimated effects add up to roughly 15-25 fewer mistakes per 2000, against the 19-22 needed, so the target is reachable only if the three structural items work together. They have to be confirmed as one bundle, because each alone sits below what 1000 paired seeds can resolve, and no cited figure was measured on this task. For a commercial submission, NOMAD, SARD, KIOS, MOBDrone, SeaDronesSee, MEVA, MAVREC, the colour part of WiSARD and the TrackID3x3 data carry licences that allow it. Okutama-Action, VisDrone, UAV-Human, CrowdHuman and the sports tracking sets do not. Archangel, DroneCrowd and MovingDroneCrowd are unconfirmed. The simulator's own renders remain the training source.

## Four pools hold the last 38 mistakes, and threshold changes cannot drain them

The starting point is the project's own confirmation run, not the literature. On 1000 fresh paired day seeds, the current day candidate (v260: bystander rule, gallery door, look-back and box gate) scored **38.4 mistakes per 2000, against 42.0 for the shipped day controller (−3.6 ± 3.7)**, after a development read of −11.0. Its leftover mistakes fall into four pools of unequal size (Table 1):

- **Identity, about 16 per 2000:** new crew men held as an already reported mate (10.7) and repeat reports (5.4).
- **Hearing, about 11:** men who hear the drone while stepping through the fence and are inside only seconds (about 7 on development seeds), and lone runners heard at 30-35 m before any close-up (most of the 4.7 "never close-up'd").
- **Single-look decisions, about 10-12:**
  - men with one unsure close-up and no second (about 5);
  - reports held by the box gate and never released (3.5);
  - bad-box reports (1.3);
  - unresolved "unsure" calls.
- **Hidden men:** the last few, who stoop or lie flat and are never boxed again.

All of these are project measurements, and their sum is the 38 that has to fall below 20.

Three entries in the project log show the ceiling of rule tuning, and the literature names the mechanism behind each.

**Refits only trade one error for another.** Refitting the same-man rule on 1535 logged decisions moved the errors from 133 wrong holds and 13 wrong new-man calls to 57 and 85, so the decision is limited by the information it is given, not by its threshold. Identity-management theory explains why. Tracks and identities form a doubly stochastic belief matrix. Every close pass of two targets (a "mixing event") blends their identity columns, and only new evidence sharpens them again, while the row and column sums, which hold the count, stay exact throughout ([Guibas](https://geometry.stanford.edu/lgl_2024/papers/g-impss-08/g-impss-08.pdf)). Trackers built on per-target estimates fail at the same point: joint probabilistic data association merges the tracks of close targets, multiple-hypothesis tracking pushes them apart, and identity swaps follow when the targets separate ([Kropfreiter et al.](https://arxiv.org/abs/2308.06326)).

**Seeing farther created repeats.** A far-looking sweep cut misses but doubled false alarms (12.3 → 26.0 per 2000, repeats 4.6 → 12.3), because men first reported far away did not match their own later near looks. The trouble is that the agent tries to match sightings at all once a man is reported.

**Fitted rules lose their gains on fresh seeds.** Each fitted rule lost most of its development gain: −11.0 → −3.6 for v260, and −5.5 → −1.4 for the fence-watch add-on.

The one precedent for a cut of the size now needed is the project's night rebuild: a stand-off patrol with a new tracker took **700 fresh theft nights from 110 to 58 mistakes**. That was a structural change, not a tuning step.

Table 1. Where the remaining day mistakes sit (project logs; v260 on 1000 fresh seeds, residual split from 409 development flights).

| Pool | Causes, per 2000 | Evidence the agent lacks | Structural answer in this report |
|---|---|---|---|
| Identity, ~16 | Held as a reported mate 10.7; repeat report 5.4 | A quantity that look-alikes cannot corrupt | Crew count and a closed population |
| Hearing, ~11 | Heard while stepping through the fence ~7; lone runners heard before any close-up ~4 | A look from beyond earshot before the man hears | Covert-first, loud-last patrol |
| Single-look decisions, ~10-12 | One unsure look and no second ~5; box-gate wait never settled 3.5; bad box 1.3; unsure ~2 | The cost of waiting, per man | Hazard-indexed report table and zoom index |
| Hidden men, ~3 | Stooping or flat men never boxed again; half-hidden veto | Evidence summed over views | Ground evidence grid and matched training |

## The zoom out-ranges hearing two to one, so the search has to go quiet

### Hearing makes wide-camera search loud by construction

The simulator decides hearing by three-dimensional distance. The brief puts the hearing distance at 20-50 m. The simulator code draws 20-40 m per man, scales it by wind (1.25 in still air, 0.65 in strong wind) and by ±25% for downwind or upwind, and caps it at 60 m (project log). A man who hears the drone freezes (40%), hides (25%), keeps working (20%) or runs (15%). A picture never alarms anyone.

Table 2 converts hearing distance into a radius over the ground. At 20 m height the wide camera reaches about 34.6-51.2 m over the ground and the 7x zoom about 98 m (derived). So for a man with 40 m of hearing or more, the wide camera at its best barely out-ranges him (51.2 m against 34.6-45.8 m at 20 m height), and at the low end of its working range it does not out-range him at all. Only the zoom out-ranges hearing clearly, by about two to one.

The project logs show the consequence:

- Of runners who heard the drone before any picture showed them inside, **16 of 26 were missed, against 6 of 98 runners who were seen first**.
- 73% of valid reports are already made before the man hears.

The same logs show that confirmation from beyond earshot already works. With a silent drone 18 m up, 85-94% of men at 40-100 m were in line of sight, and the existing 7x network boxed them well in a large majority of looks:

| Range | 7x zoom, good box | Wide camera, man found | 3x zoom, man found |
|---|---|---|---|
| 40-55 m | 90% | 82% | 84% |
| 55-70 m | 83% | 62% | 71% |
| 70-85 m | 81% | 30% | 49% |
| 85-100 m | 73% | 14% | 26% |

What is missing is a finder that spots men at these ranges and a flight plan that uses the zoom from there.

Table 2. Hearing radius over the ground against camera reach (derived by Pythagoras; the 27-50 m rows follow the research notes, the 60 m row and the camera rows are this report's arithmetic).

| Hearing distance (3-D) | Radius over the ground at 17 m height | At 24 m height |
|---|---|---|
| 27 m | 21.0 m | 12.4 m |
| 35 m | 30.6 m | 25.5 m |
| 40 m | 36.2 m | 32.0 m |
| 48 m | 44.9 m | 41.6 m |
| 50 m | 47.0 m | 43.9 m |
| 60 m (simulator cap) | 57.5 m | 55.0 m |
| Wide camera, 40-55 m slant at 20 m height | 34.6-51.2 m | |
| 7x zoom, 100 m slant at 20 m height | 98.0 m | |

Once a man has bolted unseen, chasing him is futile by a classical bound. Consider a sweeping sensor of half-width r against evaders that react to the searcher and move at up to V_T. No sweep can even confine them unless the sweeper's speed exceeds π·R0·V_T/r, where R0 is the radius of the region where an evader may be, and a circular sweep needs more than twice that ([Francos and Bruckstein](https://arxiv.org/pdf/1905.04006)). With r = 35-45 m for the wide camera and an assumed running speed of 3 m/s, a 5 m/s drone can contain a runner only if it knows his position to within about 20 m when he bolts. An alarm without a picture leaves an uncertainty at least as large as the hearing radius, 21-45 m over the ground (derived; the running speed should be read from the simulator).

The useful theory is about searchers whose own emissions give them away. When the target can detect the searcher's active sensor before being detected, the best searcher alternates quiet and active periods, and the optimum lies strictly between always on and never on ([intermittent active sensing](https://arxiv.org/abs/1312.5224), abstract only). Here the quiet sensor is the zoom at stand-off and the active one is the drone's close pass. The quiet search therefore comes first and the loud pass last.

### Choke-point theory says park, watch the hole and respond

Game-theoretic patrolling gives the quiet phase its shape. One model has intruders who need a fixed time to complete an attack and sensors that raise alarms of uncertain position. There, **the optimal defender, absent false or missed alarms, stays at one location, waits for a signal and responds**. That stays optimal with non-negligible missed-detection rates, and in the realistic Expo 2015 instance static placement remained optimal with false-positive rates up to 30% ([Basilico, De Nittis and Gatti](https://ar5iv.arxiv.org/html/1506.02850)).

The fence hole is a better alarm than that model assumes, because its location is certain: every entrant passes it. A zoom aimed at the hole from outside the hearing radius is the alarm sensor. The response is a covert zoom look at the entrant's work spot, not an approach. Search theory with unequal detectability says the same about effort: concentrate it where detection is most likely ([two-cell search](https://www.sciencedirect.com/science/article/abs/pii/0377221781900072), search summary only).

Randomisation, the central tool of security games, has nothing to offer. It pays only against intruders who observe and exploit the schedule, and field data from anti-poaching patrols show that even poachers mostly learn patrol effort indirectly, through confiscated snares ([green security games](https://arxiv.org/html/2006.12411)). Here arrival times and reactions are fixed random processes. Against those, the best single deterministic plan is at least as good as any mixture of plans (derived). Deterrence, the other aim of visible patrols, is the wrong objective when an alarm only creates runners.

Unalarmed men are static for most of the patrol: they walk from the hole to a work spot and stay there. That puts confirmation in the easy class of coverage problems. Persistent-monitoring controllers keep an "uncertainty field" bounded using fixed closed paths with speeds chosen by a linear program; if the program has no solution, no controller of that form can keep the field bounded ([Smith, Schwager and Rus](https://arxiv.org/abs/1102.0603)). For pan-tilt camera patrolling against static intruders, the optimal camera trajectory reduces to dividing the area into parts ([DTIC ADA564527](https://apps.dtic.mil/sti/pdfs/ADA564527.pdf), search summary only).

The research notes turn this into a planner small enough for the 500 ms budget:

1. Cut the park into cells of about 25 m.
2. Mark each cell unknown, verified or contaminated. Contamination enters only through the hole and along walks to work spots.
3. Let the drone fly only where its three-dimensional distance to every unknown or contaminated cell stays above the hearing radius.
4. Verify cells with the zoom up to about 98 m.

A greedy or breadth-first search over 50-100 cells costs nothing measurable (derived).

Approach style is a second-order matter. Wildlife studies find that target-oriented approaches provoke more reactions than lawn-mower passes, and they recommend indirect approaches and a distant ground station ([PLOS ONE review](https://pmc.ncbi.nlm.nih.gov/articles/PMC5479521)). Drone sound falls by about 6 dB per doubling of distance, as from a point source ([Frontiers in Acoustics](https://www.frontiersin.org/journals/acoustics/articles/10.3389/facou.2025.1624669/full)). In the simulator only the closest three-dimensional distance counts. Climbing from 17 to 24 m shrinks the radius over the ground by only 3.3 m for a man with 48 m hearing (derived), so height is no substitute for distance.

### The arrival clock decides when noise becomes free

Every man is inside by about 236 s, and nobody leaves before 300 s unless alarmed (project log). Two consequences follow:

- Any loud flight before the crew has entered risks scaring a man as he steps through the hole, which is today's largest hearing loss.
- Any loud flight after a man is reported costs nothing. He needs no further report, and a second report would count as a mistake.

The schedule that follows is covert until the crew has been counted and each man confirmed, or until about 240 s. After that the drone may be loud over the cells the zoom could not verify: those beyond 98 m, occluded, or holding an ambiguous group.

Coverage lanes need not wait for the loud phase. Men react only once they are through the fence, so before anyone is inside nobody can hear. A cell that holds only reported men is also free. Lanes outside the keep-out discs around the hole and around unconfirmed men can therefore be flown at any time (derived from the brief).

The 80-zoom budget decides how the quiet phase looks. The simulator's 7x lens has a 15° diagonal and the 3x lens a 35° diagonal (project log), about 12° and 28° across a 4:3 frame (derived). So a 7x frame spans about 14 m of ground at 65 m slant and 17 m at 80 m, and a 3x frame about 33 m at 65 m. Blind 7x tiling of a 90° sector takes about eight frames. Repeating it every 30 s through 240 s would spend 64 of the 80 zooms (derived). The zoom therefore has to be cued, by the wide camera at the hole and by a finder in the field, with blind tiling kept for the hole itself.

The same frame width is the quiet phase's largest gift to the identity problem. A crew working 1-6 m apart fits inside one 7x frame from 65-80 m, so one picture shows every man at once, and two bodies in one picture are two men. In a three-camera simulation, zoomed shots that covered several targets at once cut the share of pedestrians missed from 4.7% to 0.2% ([Merati and Castanon](https://arxiv.org/html/2505.04596v1)).

A stand-off look is also shallow: about 15° below the horizon at 65 m from 17 m height (derived). It sees under table edges from the side, where a close overhead pass sees only a stooping man's back.

### Where the plan breaks

Five weaknesses are known in advance, and most have a mitigation elsewhere in this report.

**Coverage.** One full lane pass takes about 170 s (project log), but only 150 s remain after 240 s. Lanes therefore have to be flown during the quiet phase, which competes with the hole watch: the gimbal only tilts, so the nose must face whatever the zoom looks at. The earlier day report's space-time keep-out is the starting design: lanes far from the hole, with a glance back at the predicted crossing.

**Placement near the fence.**
- The project's short fence watch caught fence runners but made crews of three to five worse. Men held as a reported mate rose from 7.2 to 10.2 per 2000, and wrong-place reports from 0.7 to 1.6, because mates still outside the hole were placed inside from 31-48 m.
- Logged placement errors have a median of only 0.4-0.5 m out to 70 m, but errors over 2 m occur in 6-7% of looks at 28-44 m and 11% beyond.
- The redesign therefore counts men at the hole and reports them at their work spots, deep inside. For men who stay near the fence it keeps the two-look inside rule: both looks at least 1 m inside, which 70% of truly inside men pass and 1 of 399 outside looks passes (project log).

**Repeats from far reports.** Men first reported from far away will be seen up close in the loud phase. That is what doubled repeats in the far-looking sweep, and only the count ledger of the next section closes that path. The two must therefore ship together.

**The finder.** In single frames the wide camera finds only 62%, 30% and 14% of men at 55-70, 70-85 and 85-100 m. The section on hovering cameras deals with this.

**Hearing in still air.** The 60 m cap means a fixed station 50 m out is not silent for everyone. The station radius should follow the wind state, since the simulator scales hearing by 0.65 in strong wind against 1.25 in still air.

## A head count survives look-alike crews; per-sighting identity does not

### Count where the men are resolved, and keep the mode

Counting people who cross a line is a mature task, and its published errors concentrate in the crew case.

**Line counting.** With regression counts at a counting line, the cumulative error over whole sequences was 0.60-0.82 people. A KLT tracker erred by 3.09-5.75, and blob counting by 1.72-8.24, jumping whenever a group blob was counted. Two person detectors applied at the line scored 1.78-3.29 and 5.50-7.86, and the authors trace their failures to "people walking together in a group" ([Ma and Chan](http://visal.cs.cityu.edu.hk/static/pubs/journal/tcsvt16-linecount.pdf)).

**Group counting.** A calibrated-camera group counter keeps, for each group, a history of per-frame counts and reports its mode. Its average per-frame error never exceeded 2 even for groups of up to 10. It failed when two or three people stood close without walking together and merged into one blob, and it over-counted far groups about twofold ([Ribnick et al. project page](https://www.cts.umn.edu/research/project/multi-camera-monitoring-of-human-activities-at-critical-transportation-infrastructure-sites)). Its ground-footprint test classified 460 of 468 individuals correctly ([Ribnick et al. report](https://cts-d10resmod-prd.oit.umn.edu/pdf/cts-08-08.pdf)).

**Video individual counting.** This task counts the unique people in a clip without long-lived identities, and it now has drone benchmarks. Counting the inflow between consecutive frames gave a mean absolute error of 41.00 on moving-drone crowd video, against 153.17 for a tracking-based count ([MovingDroneCrowd](https://arxiv.org/abs/2503.10701)). Inflow and outflow labels alone are enough to train it ([weakly supervised VIC](https://arxiv.org/abs/2312.05923)). These are dense crowds and large networks. What transfers is the bookkeeping: the count is kept as a quantity of its own, not inferred from identities.

The design consequence is to count only where the men are resolved and to take the count as a mode over a window. In a 7x frame from 55-85 m a man is about 57-72 px tall (project probe), far above the blob regime of the counting failures. Two places suit it:

- **The hole.** Men cross it one at a time. It should be viewed so that they cross from side to side in the picture, not toward or away from the camera.
- **The work site.** A group shot from two bearings shows the crew spread 1-6 m apart.

The crew size is then the mode of the per-frame counts over the hole crossing and the group shots. The largest number of separated boxes seen in a single frame is a hard lower bound (derived).

### A tracker in which men are born only at the hole

For tracking a handful of targets through missed detections, the Poisson multi-Bernoulli mixture (PMBM) filter has the closest published analogue. In one scenario four targets appear at different times from the same birth location, with a detection probability of 0.8. There **PMBM missed 4.54 targets, against 6.16 for the δ-GLMB filter and 44.15 for the LMB filter**, and ran about nine times faster than δ-GLMB (32 against 287 time units). In a two-target scenario where the targets move close and then split, it missed 0.63 targets against 2.88 and 23.88, and its position error did not grow while the targets were close, while the other two filters' did ([Granström, Fatemi and Svensson](https://arxiv.org/pdf/1605.06311)).

The price is slow removal of targets that have left: 23.96 false targets against 11.88. So the count that gates reports should be the number of men born and confirmed, not the filter's current estimate of how many are present.

The Poisson part of the filter models every target never yet detected. Its intensity is multiplied by the miss probability wherever the sensor looked. In a lidar experiment it correctly stayed high in an occluded area and fell everywhere else ([same paper](https://arxiv.org/pdf/1605.06311); [direct derivation](https://ar5iv.arxiv.org/html/1703.04264)). With the detection probability set to zero outside the camera's footprint, that intensity is exactly a map of where unseen men may still be, and its total is the expected number of men not yet seen (derived). It serves as the search map in the quiet phase and as the target list for the loud pass. Sensor-management work on these filters chooses the action that most reduces the variance of the count ([arXiv 1312.6215](https://arxiv.org/html/1312.6215.pdf), search summary only), which is the right objective for an identity zoom.

The simulator adds a constraint the filter can use directly: men enter only through the hole, and nobody enters after about 236 s. Births are therefore confined to the hole and to the arrival window, and after it the population is closed (derived). In the loud phase every sighting is either a reported man or one of the expected unseen men. A sighting at a place where the zoom has verified reported man A is A, unless the count says otherwise.

On two cores the filter is cheap. With at most five targets and ten detections per frame, a numpy port of the BSD-2-licensed reference code, plus a k-best assignment from the MIT-licensed fastmurty package, should run far inside 500 ms. That is a derivation still to be benchmarked ([MTT reference code](https://github.com/Agarciafernandez/MTT); [fastmurty](https://github.com/motrom/fastmurty)).

### Capture-recapture makes "how many" the decision variable

Ecology has a statistical model for this exact question. Spatial capture-recapture with partial identity resolves samples of uncertain identity by where they were captured, since "records in close proximity are more likely to be the same individual". It estimates the population size directly as its posterior quantity ([Augustine et al.](https://arxiv.org/abs/1503.06873)). A latent-identity version handles detectors that cannot identify individuals at all, and finds that extra marks such as time of arrival make the estimate reliable ([Biometrics 2024](https://academic.oup.com/biometrics/article/80/1/ujad019/7610189)).

Read for the patrol, each reported man is a marked individual. Each later sighting is a partial-identity sample: appearance is a weak mark, place and time are the strong cue, and the posterior on the population size N answers "how many distinct men".

Hard constraints sharpen it:

- **Seen together means different.** Two tracks that overlap in time "cannot be grouped together, since they must represent different characters" ([Brown et al.](https://arxiv.org/pdf/2105.09939)). That rule alone raised cluster purity from 77.7% to 87.3% in a face-clustering benchmark ([C1C](https://www.bmva-archive.org.uk/bmvc/2020/assets/papers/0899.pdf)).
- **Out of reach means different.** A sighting that a reported man could not have reached at walking or running speed cannot be him.
- **Seen elsewhere means different.** A sighting made while he is confirmed somewhere else cannot be him.

With at most five men every assignment can be listed: 52 ways to group five tracklets, or 120 ways to match five identities. No approximation is needed (derived).

The report rule then becomes a gate on the population. Report a new man only when the probability that more distinct men are present than have been reported exceeds one half, which is the Bayes threshold when a miss and a false report cost the same. Re-decide at fixed checkpoints, such as the end of a crew's crossing (derived). Identity-free tracking shows that such a count can stay right while identities are dropped: estimating sets instead of labelled tracks reduces track merging ([Set JPDA](https://publications.lib.chalmers.se/records/fulltext/146503/local_146503.pdf)), and a tracker trained without identity labels reaches state-of-the-art results, especially at low frame rates ([Engilberge, Grosche and Fua](https://arxiv.org/abs/2411.16466)).

One project lesson bounds the rule. On night flights, blocking further reports once their number reached the largest count of men seen together made a replay worse (62 → 66 mistakes), because that count is a lower bound, not an estimate. A hole count estimates N itself, so it can block reports as well as force them, but only if it is right. Until its accuracy has been measured on simulator crews, it should enter as a prior on N, not as a cap.

Used that way, it addresses both identity causes. A new man who looks like a reported mate gets reported, because the count says someone is still missing. A reported man seen again in the loud phase does not, because the count says nobody is.

## Report thresholds should fall only when the man may be lost

### Deadlines pull the two thresholds together

Sequential testing gives a report rule its shape. Wald's test adds up log-likelihood ratios and stops at one of two thresholds set from the tolerated error rates ([SPRT](https://en.wikipedia.org/wiki/Sequential_probability_ratio_test)). Tracking already uses it to confirm tracks by score ([MathWorks track score logic](https://www.mathworks.com/help/fusion/ref/trackscorelogic.html)).

The patrol differs in one way that matters: the man may leave or run before the next look. Frazier and Yu solved the test for a random deadline. The range of beliefs in which looking again is optimal only shrinks over time, so the two thresholds "decay toward each other over time and eventually meet". This holds for any deadline whose hazard does not fall, and with no deadline the classic fixed thresholds return. They also warn that when the penalty for running out of time is below the cost of an error, waiting may be preferred ([Frazier and Yu](https://papers.neurips.cc/paper_files/paper/2007/file/9c82c7143c102b71c593d98d96093fde-Paper.pdf)).

For the patrol, failing to report costs something only if the candidate is real (probability p). So the risk of losing a man lowers the report threshold but barely moves the drop threshold. Waiting on a weak candidate stays cheap, because nothing is lost if clutter "leaves" (derived).

The research notes solved the resulting three-action problem (report, look again, drop) by dynamic programming over a calibrated probability p. The model uses unit costs, a per-look separation d' between real men and clutter, a zoom cost c counted in mistakes, and a per-look chance h of losing the man (Table 3).

- With no hazard, the agent should keep looking until p reaches 0.87-0.99.
- A 20-40% chance of losing the man justifies a report at 0.57-0.81.

**A single fixed threshold of 0.6 is right only for a man about to be lost**, and too eager for everyone else, provided the score is calibrated.

The hazard h is not a free parameter here. It is the chance that the drone's planned path brings it inside the man's hearing radius before the next useful look, taken from the simulator's hearing distribution, times the share of reactions that end in a loss. In the project's day logs, runners were missed at 18%, against 1-2.5% for men who froze, hid or kept working. In the quiet phase h is near zero for almost every candidate, which is what makes high-confidence reporting affordable. In the loud phase it rises, and the thresholds fall with it.

Table 3. Optimal report threshold on the calibrated probability, by per-look separation d', zoom cost c and per-look loss hazard h (the research notes' illustrative dynamic program with unit symmetric costs; derived, not published).

| d' | c (mistakes per zoom) | h = 0 | h = 0.1 | h = 0.2 | h = 0.4 |
|---|---|---|---|---|---|
| 1 | 0.01 | 0.960 | 0.761 | 0.676 | 0.591 |
| 1 | 0.03 | 0.869 | 0.712 | 0.642 | 0.570 |
| 2 | 0.01 | 0.984 | 0.857 | 0.770 | 0.656 |
| 2 | 0.03 | 0.949 | 0.828 | 0.745 | 0.638 |
| 3 | 0.01 | 0.988 | 0.886 | 0.805 | 0.688 |
| 3 | 0.03 | 0.964 | 0.864 | 0.785 | 0.671 |

### A box gate pays only when the man will still be there

With symmetric costs the final report rule is simple once the probabilities are calibrated. Let b be the probability that the box is good. There are two cases (derived):

- **A bad-box report costs one mistake and the man can still be reported later.** Report when p exceeds 1/(1+b): 0.5 for a sure box, 0.56 for b = 0.8 and 0.67 for b = 0.5.
- **A bad-box report also burns the man**, as the benchmark's rule of one report with a good box suggests. Report when the probability of a fully valid report, p·b, exceeds 0.5.

Holding for a better box is worth it only when p·k·[(1−b) − (1−h)(1−E[b_best])] exceeds c + p·h. Here k is the number of mistakes a bad box causes and E[b_best] is the expected box quality after more looks. With b = 0.6, an expected 0.8 after waiting, and k = 1, the gate should hold at h = 0.1 and report at once at h = 0.3 (derived).

A gate that ignores the hazard trades bad boxes for lost men, and it does so exactly on the high-hazard candidates. The project's confirmation shows that trade: the box gate cut bad-box reports from 5.4 to 1.3 per 2000 while adding 3.5 per 2000 of men whose wait never settled. In the quiet phase, with h near zero, the same gate would cost only zoom budget.

The probabilities have to be calibrated, and calibration is cheap. Validity splits approximately into four factors: P(person), P(inside), P(not yet reported) and P(good box). Each can be calibrated separately with a two-parameter logistic fit on logged looks. P(inside) can be taken as a normal integral of the signed distance to the fence divided by the measured position error (derived). The evidence that such fits work:

- **One parameter is often enough.** Temperature scaling cut the expected calibration error of a CIFAR-100 network from 16.53% to 1.26% without changing its accuracy, and histogram binning typically beat isotonic regression ([Guo et al.](https://ar5iv.labs.arxiv.org/html/1706.04599)). Logistic (Platt) calibration is the recommended choice when calibration data are few ([scikit-learn](https://scikit-learn.org/0.22/modules/calibration.html)).
- **Detector scores need box-aware calibration.** Detector confidence is miscalibrated in a way that depends on box position and size. Histogram binning of the confidence cut a Faster R-CNN's detection calibration error from 19.235 to 0.890, and the same work extends the fit to box position and size ([Küppers et al.](https://ar5iv.labs.arxiv.org/html/2004.13546)). The fit should therefore include range or box height.
- **Looks are not independent.** Looks at one man taken seconds apart are correlated. Summing per-feature log-odds as if they were independent drives probabilities toward 0 or 1 and makes them over-confident ([Bennett](https://www.microsoft.com/en-us/research/?p=354140)). Evidence across looks should therefore enter as a sum of calibrated log-odds with a discount weight fitted on logged tracks (derived).

### Zoom the man about to be lost, unless the look changes nothing

Where to point the zoom next is a sensor-management problem, and the published magnitudes are clear:

- **Planned looks beat scanning.** Choosing each look by expected information gain needed about 13 to 20 times fewer looks than periodic scanning for the same tracking error. Looking two steps ahead halved track loss (22% → 11%) by measuring first the targets about to become invisible ([Kreucher, Kastella and Hero](https://chriskreucher.github.io/papers/2005SP.pdf)).
- **Scheduling on the task metric works.** When a task metric exists, scheduling on it matched or beat information gain ([Kreucher, Hero and Kastella](https://dblp.uni-trier.de/rec/conf/cdc/KreucherHK05.html)). The patrol has one: expected mistakes.
- **Exact optimal ordering buys little.** A Whittle-index scheduler beat a myopic one by only 1-5% in total cost, and its gap to the lower bound was 3.0% against the myopic scheduler's 7.8% ([non-myopic beam scheduling](https://arxiv.org/html/2312.07858v1)).
- **Urgency alone is a poor rule.** A single pan-tilt-zoom camera labelling pedestrians kept more than 0.85 of track length correctly labelled with a score that weighs how much a look resolves. A naive scheduler that zooms on whoever leaves first reached only 0.55 ([multi-strand graph](https://ar5iv.labs.arxiv.org/html/1506.08485)).
- **Planning pays most in the crew situation.** A decision-theoretic camera controller whose cost grows only linearly with the number of targets beat a current-position scheduler, round robin and static cameras in every case. It won most clearly when targets were fast and clustered and the zoom view narrow, which is the crew situation ([Natarajan et al.](https://www.comp.nus.edu.sg/~lowkh/pubs/aamas2012p.pdf)).
- **A fixed budget changes the look-ahead.** Efficient non-myopic search adds the best (budget − 1) probabilities to the immediate gain, so exploration shrinks as the budget runs out. With 500 queries it found 303 and 276 targets on two drug-screening tasks, against 297 and 261 for two-step look-ahead and 189 and 134 for one-step ([Jiang et al.](https://ar5iv.arxiv.org/html/1811.08871)).
- **Greedy is safe, but reports need a separate rule.** Greedy selection is guaranteed to be within a factor of two of the best multi-step choice. Gittins-type index policies require actions that can be revoked ([Hero and Cochran](https://ar5iv.arxiv.org/html/1109.2363)), and reports cannot be.

The design that follows keeps two structures: an index for where to look and a stopping table for when to report. Each candidate's index is the regret of waiting: his expected mistakes if his look is deferred one slot, minus his expected mistakes if he is zoomed now, both read from the same table as the report decision. A candidate whose index falls below the shadow price of a zoom is not zoomed. That price can be estimated from logs as the mistakes saved per extra zoom near the end of the budget. Reported men score zero (derived).

The table, about 200 probability bins by 10 box-quality bins by 10 hazard bins, takes kilobytes and is computed offline in seconds with numpy. MIT- and Apache-licensed tools exist for experiments ([pomdp-py](https://github.com/h2r/pomdp-py); [netcal](https://pypi.org/project/netcal/)). The best-known offline POMDP solver wraps GPL-2.0 code and should not ship ([SARSOP.jl](https://github.com/JuliaPOMDP/SARSOP.jl)).

## A hovering camera is the static camera that temporal detectors need

### Stacked frames pay most where the camera holds still

The large video detectors are out of reach, and on small aerial targets they are no better. Feature-aggregation detectors gain up to 7.8 AP50 on ImageNet video, but YOLOV-S needs 26 GFLOPs to do it ([YOLOV](https://ar5iv.labs.arxiv.org/html/2208.09686)), and the flow-based FGFA scored 17.7 AP50 on drone video against 22.8 for a single-frame YOLOv8n ([Wang and Zhang](https://arxiv.org/html/2605.22605)).

Several cheap temporal methods have measured gains at the patrol's cost:

- **Frame stacking.** Feeding earlier frames as extra input channels lifted AP50 on mostly sub-20 px persons from 51.2 to 76.9, and AP on objects under 8 px from 22.5 to 42.8. Using past frames only gave 76.7 ([Corsel et al.](https://openaccess.thecvf.com/content/WACV2023W/RWS/papers/Corsel_Exploiting_Temporal_Context_for_Tiny_Object_Detection_WACVW_2023_paper.pdf)). Three stacked frames took 5-15 px objects from 0.583 to 0.839 mAP "with the same computational requirements" ([Temporal-YOLOv8](https://pmc.ncbi.nlm.nih.gov/articles/PMC11598073/)).
- **Recurrent memory.** A ConvLSTM memory in a 0.7 M-parameter mobile detector added 3.1 mAP at unchanged speed, with the largest gain in the smallest model ([Looking Fast and Slow](https://ar5iv.labs.arxiv.org/html/1903.10172)).
- **Shifting channels in time.** This added 4.6 AP on fast objects at zero extra computation ([TSM](https://ar5iv.labs.arxiv.org/html/1811.08383)).
- **Score linking after detection.** Linking scores along short tracks added 6.5 mAP for 2.6 ms ([REPP](https://ar5iv.labs.arxiv.org/html/2009.11050)).
- **Feeding back the previous detections.** A tracker that feeds the previous frame and detection heatmap into the detector cut false negatives (30.3% → 28.4% on MOT17), but only when the heatmap was deliberately corrupted during training (MOTA 66.1 against 34.4 without corruption) ([CenterTrack](https://ar5iv.labs.arxiv.org/html/2004.01177)).

The two strongest numbers come from static cameras at about two frames per second, and a drone hovering at a stand-off station is exactly that. In flight at 5 m/s, the previous frame was taken from 2.5 m away and has to be warped through the known-pose ground mapping before stacking. After warping, the leftover shift from viewpoint is about 0.23 m at head height, 0.12 m at mid-body and 0.04 m for a man lying flat (derived): small for crouched and prone men, noticeable for upright ones. Hovering removes the warp altogether.

That makes the finder, the missing link of the quiet phase, the best-evidenced temporal problem in the notes. The proposal is a past-only stack of two or three hover frames on the wide or 3x camera, retrained on consecutive simulator frames. The project's single-frame far finder raised far recall from 0.667 to 0.791 but nearly doubled false positives (297 → 524 per 2525 frames). So the finder must only nominate zoom looks. It must never create a box, an identity or a report; the zoom confirms.

Motion cues help with the walk from the hole but fail on frozen men by construction: motion-map detectors miss hovering or slow targets ([YOLOMG](https://arxiv.org/html/2503.07115v1)). Appearance stacking is the part that serves men at work. Day thermal is weak in the simulator: men are darker than the ground in 56% of cases and brighter in 38%, at a median contrast of 8-21 of 255 grey levels (project log). Field work did find that thermal imagery improved human detection from drones, especially in cooler hours ([LJMU poacher study](https://researchonline.ljmu.ac.uk/id/eprint/10327/7/Detecting%20poachers%20with%20drones.pdf)).

### Evidence summed on the ground finds men who never move

Track-before-detect postpones the threshold and adds up raw evidence along candidate paths. A dynamic-programming version over ten infrared frames gained about 7 dB of sensitivity over plain thresholding ([SPIE 1305](https://astronomicaltelescopes.spiedigitallibrary.org/conference-proceedings-of-spie/1305/0000/Detecting-and-tracking-low-observable-targets-using-IR/10.1117/12.2321760.full), search summary only). A particle-filter version tracked a radar target down to a 7 dB signal-to-noise ratio, where threshold-then-track failed below 14 dB ([PMC4118413](https://pmc.ncbi.nlm.nih.gov/articles/PMC4118413)). The ideal gain from N independent looks is 10·log10(N) dB: 3 dB for two looks and 10 dB for ten (derived).

For a frozen, stooping or prone man the velocity is zero, and the method reduces to adding evidence per cell on the ground:

1. Project the detector's score map, taken before overlapping boxes are suppressed, through the known pose onto a 0.5 m grid.
2. Add the log-odds in each cell.
3. Subtract a "miss" amount wherever a cell was in view at good range and gave no response.

For a 100 m by 60 m area this costs about a millisecond (derived). It is the same object as the PMBM's map of where unseen men may be.

Multi-view evidence on the ground has strong numbers. Projecting per-camera features into a ground occupancy map gave a detection accuracy (MODA) of 88.2, against 11.3-74.1 for baselines that detect in each view first and fuse afterwards ([MVDet](https://ar5iv.labs.arxiv.org/html/2007.07247)). Five registered frames detected completely stationary vehicles at F1 0.927, against 0.631 for a motion-based tracker ([ClusterNet](https://ar5iv.labs.arxiv.org/html/1704.02694)). Combining about 360 thermal views through forest raised person AP from at best 24.8% to 92.2% ([Schedl, Kurmi and Bimber](https://www.nature.com/articles/s42256-020-00261-3)). That last figure comes from hundreds of views through sparse, random foliage and should not be expected from a few views past solid panels.

Two cautions apply. Consecutive looks from nearly the same viewpoint are correlated, so the grid has to count effective independent looks per few metres of travel or degrees of bearing, or it will confirm fixed clutter (derived). And a solid occluder close to the man cannot be seen around within one pass. Looking past a 0.2 m post standing 0.5 m in front of a man at 40 m takes about 16 m of sideways travel, and wide panels need a look from the other side (derived).

### Box quality becomes a number the gate can trust

Partly visible people are a labelling problem before they are a model problem. A detector trained with attention on the visible region missed 39.4% of heavily occluded pedestrians in CityPersons, against 44.2% for the best comparable method, while both stayed at about 10-11% on the main test subset ([MGAN](https://ar5iv.labs.arxiv.org/html/1910.06160)). Synthetic prone and kneeling poses raised a nano detector's AP50 by about 30 points ([Archangel](https://ar5iv.labs.arxiv.org/html/2209.00128)). Visible-region boxes are found as often as full-body boxes but placed less precisely: at IoU 0.5 their miss rate was 53.75, against 49.18 for full boxes at equal AP, because visible boxes are smaller and vary more in shape ([V2F-Net](https://ar5iv.arxiv.org/html/2104.03106)).

The project's bad boxes point to a mismatch in box convention. 10 of 13 were half-hidden men boxed on the upper body, while the judge's visible region still contained legs seen below a panel. The cheapest check is offline: compute the overlap between the training labels and the judge's visible-pixel box on the same frames, and treat any frame below 0.9 as a labelling problem, not a capacity problem (derived).

Quality-aware heads then make box quality a trustworthy number at no inference cost:

- **Quality-aware scores.** Training one score for both class and box accuracy (quality focal loss) took the ATSS detector from 39.2 to 39.9 AP, and adding a probability distribution for each box edge took it to 40.2 ([GFL](https://ar5iv.labs.arxiv.org/html/2006.04388)). An IoU-aware class score gave 40.2 AP against 39.3 for focal loss, with AP75 of 44.0 against 42.5 ([VarifocalNet](https://ar5iv.labs.arxiv.org/html/2008.13367)).
- **Predicting the overlap.** A small 20-input predictor that reads the edge distributions reached 41.1 AP, and its predicted IoU correlated with the true IoU at 0.660 ([GFLv2](https://ar5iv.labs.arxiv.org/html/2011.12885)). The class score alone correlates with true IoU at only 0.217, against 0.617 for a predicted IoU ([IoU-Net](https://ar5iv.labs.arxiv.org/html/1807.11590)).
- **Mis-ranking is the main loss.** Ranking boxes by their true IoU would lift AP from 39.2 to 74.7 ([VarifocalNet](https://ar5iv.labs.arxiv.org/html/2008.13367)).

For the project's centre-point networks the transplant has two parts (inference). At each positive peak, set the heatmap target to the IoU between that location's box and the visible box. And regress each box edge as a short distribution; the bottom edge's distribution goes flat or two-peaked when the legs are hidden. The predicted IoU, calibrated against true visible-box IoU by figure height, becomes the b of the report table. All these gains were measured on ResNet-50 models on COCO; none was measured on networks under 2 M parameters.

### Train on the simulator's own scenes, oversample failures, distil the box

When training and test frames come from one renderer, the evidence favours sampling from the simulator's own scenes over random variation. Placing objects in plausible scene context roughly doubled AP on hard cases over uniform randomisation (KITTI-hard 52.2 against 24.0 at 25,000 images) ([structured domain randomisation](https://ar5iv.labs.arxiv.org/html/1810.10093)). Naively merging external synthetic images into a small aerial training set hurt (Okutama AP50 41.61 → 34.26) ([PTL](https://ar5iv.labs.arxiv.org/html/2211.01778)). So, in the project's own tests, did mixing 15% real crops into render training, while pre-training on real data and then fine-tuning on renders gained 1-2 points.

Image counts plateau early:

- about 10,000 images with pre-trained weights, and 50,000 from scratch, for plain randomisation ([Tremblay et al.](https://ar5iv.labs.arxiv.org/html/1804.06516));
- 10,000-25,000 for structured randomisation;
- about 49,000 for synthetic person pre-training ([PeopleSansPeople](https://ar5iv.labs.arxiv.org/html/2112.09290)).

Beyond that, sampling the failure cases more often (stooping at table edges, lying flat, half behind panels) beats rendering more. A practitioner rule asks for at least 10,000 labelled instances per class, which can be applied to each failure type ([Ultralytics tips](https://docs.ultralytics.com/yolov5/tutorials/tips_for_best_training_results/)).

False boxes have cheap remedies. Mining hard examples during training raised COCO AP from 19.7 to 22.6 ([OHEM](https://ar5iv.labs.arxiv.org/html/1604.03540)). The same practitioner guide recommends 0-10% person-free images ([Ultralytics tips](https://docs.ultralytics.com/yolov5/tutorials/tips_for_best_training_results/)). And every far nomination the zoom rejects in flight is a free, labelled hard negative.

Distillation and resolution are the two remaining levers. Distilling a larger teacher's box-edge distributions lifted a ResNet-18 student from 35.8 to 37.5 AP and from 38.2 to 40.4 AP75, and box knowledge mattered more than class knowledge (41.1 against 40.2 AP in the ablation) ([localisation distillation](https://ar5iv.labs.arxiv.org/html/2102.12252)). With unlimited renders, a large teacher costs only GPU time. For small objects, cutting the image into slices at inference raised AP50 on VisDrone drone images by about 5 points, and also training on slices raised it by 13-14 ([SAHI](https://ar5iv.labs.arxiv.org/html/2202.06934)). On two cores, the affordable half is training on slices while running a single full-resolution pass in flight.

Eight-bit inference is not a free speed-up on x86 CPUs without VNNI instructions. A static INT8 ResNet-50 ran 1.76 times slower than 32-bit floats on a Core i9-10900K ([arXiv 2609.16085](https://arxiv.org/abs/2609.16085)), and AP on objects under 12 px fell 35% after post-training quantisation in one thesis ([LIACS thesis](https://theses.liacs.nl/pdf/2025-2026-JohannsenL.pdf)). Weights may be stored in 16 bits to save space, but should be computed in 32.

Should the networks be replaced, Table 4 lists the permissively licensed candidates. Ultralytics models are excluded because trained weights inherit the AGPL-3.0 licence ([Ultralytics licence](https://www.ultralytics.com/license)).

Table 4. Small detectors and their licences (figures as published; none timed on two x86 cores).

| Model | COCO AP (input size) | Parameters and size | Published CPU latency | Licence |
|---|---|---|---|---|
| NanoDet-Plus-m | 27.0 (320), 30.4 (416) | 1.17 M; 2.3 MB at 16 bits | 5.25 / 8.32 ms, i7-8700, OpenVINO | Apache-2.0 ([NanoDet](https://github.com/RangiLyu/nanodet)) |
| PP-PicoDet-XS / S | 23.5 / 29.1 (320) | 0.70 / 1.18 M | 3.9 / 4.8 ms, i7-10750H, 12 threads | Apache-2.0 per the notes ([PicoDet](https://github.com/PaddlePaddle/PaddleDetection/blob/release/2.8/configs/picodet/README_en.md)) |
| YOLOX-Nano | 25.8 (416) | 0.91 M | ARM only, in the NanoDet table | Apache-2.0, recalled and not re-read ([YOLOX](https://github.com/Megvii-BaseDetection/YOLOX)) |
| FastestDet | 13.0 (352) | 0.24 M | 4.33 ms, i7-8700, ncnn | BSD-3-Clause ([FastestDet](https://github.com/dog-qiuqiu/FastestDet)) |
| RTMDet-tiny | 41.1 (640) | 4.8 M; 8.1 GFLOPs | not given | Apache-2.0 in MMDetection; the MMYOLO version is GPL-3.0 ([RTMDet](https://github.com/open-mmlab/mmdetection/blob/main/configs/rtmdet/README.md)) |
| DAMO-YOLO-Ns | 32.3 (416) | 1.41 M | 4.08 ms, Xeon, OpenVINO | not verified ([repository](https://github.com/tinyvision/damo-yolo)) |
| Ultralytics YOLOv5n to YOLO26 | — | — | — | AGPL-3.0, inherited by trained weights; exclude |

## Renders ship; only a handful of CC BY sets may join them

The redesign lowers the stakes of public data further. Counting and identity bookkeeping need no model. The decision table is fitted on the simulator's own logs. The networks are trained on renders, because mixing outside images into render training hurt both in the literature and in the project.

Public sets therefore serve as outside checks and, at most, as pre-training stock. Table 5 marks commercial use as "yes" only where a permissive licence is stated for the data itself, "no" where the terms say non-commercial, and "unclear" where no data licence could be found. An unclear set grants nothing and is treated as no. Licence readings come from the research notes of 2026-12-07 to 2026-12-10; no archive was opened to look for a licence file.

Table 5. Public data for the redesign, by commercial usability.

| Dataset | Use in this redesign | Licence | Commercial use |
|---|---|---|---|
| NOMAD | 100 actors walking, lying and hiding at 10-90 m; 42,825 annotated keyframes with ten visibility levels per box and 500 person-free clips; outside check for the hidden-man finder | CC BY 4.0 ([paper](https://arxiv.org/html/2309.09518v2); [repository](https://github.com/ArtRuss/NOMAD)) | Yes, with attribution |
| SARD | 1,981 stills of people standing, walking, running, sitting and lying | CC BY 4.0, behind a login ([IEEE DataPort](https://ieee-dataport.org/documents/search-and-rescue-image-dataset-person-detection-sard)) | Yes |
| KIOS small-object aerial persons | 3,136 top-down images with 61,708 person boxes | CC BY 4.0 ([Zenodo](https://zenodo.org/records/7740081)) | Yes |
| WiSARD (colour part) | 26,862 search-and-rescue images from 20-120 m | MIT-style ([dataset page](https://sites.google.com/uw.edu/wisard/)) | Yes |
| MOBDrone; SeaDronesSee (tracking part) | 126,170 frames of people in water at 10-60 m; 54,105 frames of swimmers and boats | CC BY 4.0 ([Zenodo](https://zenodo.org/records/5996890)); data CC0, code MIT ([repository](https://github.com/Ben93kie/SeaDronesSee)) | Yes, but water scenes |
| MEVA; MEVID | Activity video including sitting down and picking up, partly from drones; ground-camera re-identification with 158 identities | CC BY 4.0 ([mevadata.org](https://mevadata.org/); [MEVID](https://github.com/Kitware/MEVID)) | Yes |
| MAVREC | Paired ground and drone video | CC BY 4.0, gated ([Hugging Face](https://huggingface.co/datasets/rjccv/MAVREC)) | Yes |
| TrackID3x3 | 92 min of drone video of 3x3 basketball, six players in two kits of three, with identities; a test bed for count and identity rules | Data CC BY 4.0; a bundled jersey-number pipeline is CC BY-NC 3.0 ([repository](https://github.com/open-starlab/TrackID3x3)) | Yes for the data |
| Render assets: MakeHuman, Rocketbox, RandPerson | Characters for crews and decoys; 8,000 synthetic identities | CC0 for MakeHuman assets and outputs ([licence](https://github.com/makehumancommunity/makehuman/blob/master/LICENSE.md)); MIT for Rocketbox ([repository](https://github.com/microsoft/Microsoft-Rocketbox)); Apache-2.0 on the RandPerson repository ([repository](https://github.com/VideoObjectSearch/RandPerson)) | Yes |
| TeamTrack | Drone soccer and basketball with teams in one kit | MIT in the hosting site's licence field, not restated for the data ([Kaggle](https://www.kaggle.com/datasets/atomscott/teamtrack)) | Evaluation only until confirmed |
| SynDrone; SkyScenes | 72,000 urban drone renders; CARLA renders at three altitudes | CC-BY per the arXiv listing, variant unread ([arXiv](https://arxiv.org/abs/2308.10491v1)); MIT on the hub ([Hugging Face](https://huggingface.co/datasets/hoffman-lab/SkyScenes)) | Leans yes; verify the variant first |
| Okutama-Action | Closest match for small groups seen from 10-45 m | CC BY-NC-SA 3.0, commercial terms on request ([project page](http://okutama-action.org/)) | No |
| VisDrone; UAV-Human; Stanford Drone | Drone pedestrians; squatting and digging; campus tracks | No licence in the repository, and a mirror says CC BY-NC-SA 3.0 ([mirror](https://huggingface.co/datasets/Voxel51/VisDrone2019-DET)); non-commercial ([UAV-Human](https://github.com/SUTDCV/UAV-Human)); CC BY-NC-SA 3.0 ([Stanford Drone](https://cvgl.stanford.edu/projects/uav_data/)) | No |
| CrowdHuman; SportsMOT; DanceTrack | Overlapping people; look-alike team tracking | Non-commercial ([CrowdHuman](https://www.crowdhuman.org/download.html)); CC BY-NC 4.0 ([SportsMOT](https://github.com/MCG-NJU/SportsMOT)); non-commercial ([DanceTrack](https://github.com/DanceTrack/DanceTrack)) | No |
| Archangel; DroneCrowd; MovingDroneCrowd and UAVVIC; MultiviewX | Stand, kneel and prone people at the patrol's altitudes and pitches; dense drone crowds; multi-view synthetic occupancy | No data licence found ([Archangel](https://ar5iv.labs.arxiv.org/html/2209.00128)); citation request only ([DroneCrowd](https://github.com/VisDrone/DroneCrowd)); not checked ([MovingDroneCrowd](https://github.com/fyw1999/MovingDroneCrowd)); not verified ([MultiviewX](https://github.com/hou-yz/MultiviewX)) | Unclear; treat as no |

The code side is cleaner.

**Usable (permissive licences):**
- The PMBM, PHD and GOSPA reference code is BSD-2 ([MTT](https://github.com/Agarciafernandez/MTT)).
- Stone Soup brings Gaussian-mixture PHD and CPHD filters in Python under MIT ([Stone Soup](https://github.com/dstl/Stone-Soup)).
- fastmurty's k-best assignment is MIT, netcal is Apache-2.0 from version 1.2.0, and pomdp-py is MIT.
- NanoDet, PaddleDetection, MMDetection and FastestDet are Apache-2.0 or BSD-3, and SAHI is MIT ([SAHI](https://github.com/obss/sahi)).

**Keep out of the submission:**
- Ultralytics: AGPL-3.0, inherited by trained weights.
- APPL/SARSOP: GPL-2.0.
- The standalone GM-PHD package ([gmphd](https://github.com/danstowell/gmphd)): GPL.
- BlenderProc ([README](https://github.com/DLR-RM/BlenderProc/blob/main/README.md)): GPL-3.0. Whether that licence reaches rendered images was not checked.
- MMYOLO: GPL-3.0.

**Usable with caveats:**
- Unity Perception is Apache-2.0 but discontinued ([repository](https://github.com/Unity-Technologies/com.unity.perception)).
- PeopleSansPeople's generator is Apache-2.0, but its human assets are not distributed ([repository](https://github.com/Unity-Technologies/PeopleSansPeople)).

**Not verified:** the licences of DAMO-YOLO and of the temporal-detection repositories (TSM, CenterTrack, REPP, YOLOMG).

## Ranked catalogue: three structural builds carry the target

Table 6 orders the work by four considerations: the share of the 38 mistakes an item addresses, the strength of its evidence, its cost and dependencies, and whether its effect can be confirmed.

The "expected effect" column is this report's judgement. It is the size of the pool the item addresses (from the project's logs) times the share the evidence makes plausible. The effects overlap and do not add up, and they are not forecasts. Ranks 1-3 are the structural core and should be built and confirmed as one bundle. Ranks 4 and 5 are its enablers; ranks 6-8 amplify it and can follow as add-ons.

Table 6. Ranked catalogue of what to build or train for the day part.

| Rank | Build or train | Pool addressed (per 2000) | Expected effect per 2000 (judgement) | Cost: build; run time | Main risk | Strongest evidence |
|---|---|---|---|---|---|---|
| 1 | **Covert-first, loud-last day patrol.** Stations outside the wind-dependent hearing radius of the hole and of every unconfirmed man; the hole watched as the alarm sensor; cued 7x confirmation of static men at their work spots and group shots of the crew; coverage lanes only outside keep-out discs before ~240 s; loud pass over unverified cells afterwards | Hearing ~11 (fence-step runners ~7, runners heard before a close-up ~4); also feeds ranks 2 and 3 | −5 to −8 | Largest: a flight-plan rewrite on the scale of the night rebuild; cell planner under 1 ms | Coverage within 390 s; finder recall at 55-100 m; zoom budget; repeats from far reports unless rank 2 ships with it | Wait-and-respond optimal even with missed alarms ([Basilico et al.](https://ar5iv.arxiv.org/html/1506.02850)); confinement bound ([Francos and Bruckstein](https://arxiv.org/pdf/1905.04006)); 7x good boxes in 73-90% of looks at 40-100 m (project probe); night rebuild 110 → 58 (project) |
| 2 | **Count-first identity ledger.** Crew count at the hole and from group shots (mode over frames); a PMBM-style hypothesis set with births only at the hole and a closed population after the arrival window; seen-together and out-of-reach vetoes; every assignment listed for up to 5 men; report a new man only when P(N > reports) > 0.5; no loud-phase report without a proven extra body | Identity ~16 (held 10.7, repeats 5.4) | −5 to −9 if the count is right in ≥ ~95% of crews; −2 to −4 as a soft prior | Medium: logic, 0 MB; numpy PMBM port or plain listing; milliseconds | Undercounting tight crews turns into misses; a block at the seen-together count once hurt at night | Count stays exact while identities mix ([Guibas](https://geometry.stanford.edu/lgl_2024/papers/g-impss-08/g-impss-08.pdf)); fewest misses with one birth location ([Granström et al.](https://arxiv.org/pdf/1605.06311)); seen-together rule purity 77.7 → 87.3 ([C1C](https://www.bmva-archive.org.uk/bmvc/2020/assets/papers/0899.pdf)); mode of the count history ([Ribnick et al.](https://cts-d10resmod-prd.oit.umn.edu/pdf/cts-08-08.pdf)) |
| 3 | **Hazard-indexed report table.** Report, look-again and drop thresholds from an offline dynamic program over calibrated validity, box quality and hazard (hazard from the planned path, the hearing model and reaction losses); replaces the 0.6 threshold and the fixed box gate; validity split into factors, each with its own logistic calibration, and a fitted discount for correlated looks | Single-look ~10-12 (one unsure look ~5, gate never settled 3.5, bad box 1.3, unsure ~2) | −3 to −5 | Low: offline program and fits on logged reads; table of kilobytes, microseconds per decision | Over-confidence from correlated looks; calibration shift between stand-off and close looks | Thresholds collapse under a deadline hazard ([Frazier and Yu](https://papers.neurips.cc/paper_files/paper/2007/file/9c82c7143c102b71c593d98d96093fde-Paper.pdf)); calibration error 16.53 → 1.26 ([Guo et al.](https://ar5iv.labs.arxiv.org/html/1706.04599)) and 19.235 → 0.890 ([Küppers et al.](https://ar5iv.labs.arxiv.org/html/2004.13546)); the derived hold rule reproduces the project's gate trade |
| 4 | **Zoom index.** Regret of waiting read from the rank-3 table, with a hazard term; zero for reported men; a shadow price per zoom; group shots preferred | Shares pools 1-3; keeps 80 zooms sufficient | −1 to −3 | Low: logic | A mis-set shadow price starves late candidates | Track loss 22% → 11% with look-ahead ([Kreucher et al.](https://chriskreucher.github.io/papers/2005SP.pdf)); 0.85 against 0.55 ([multi-strand graph](https://ar5iv.labs.arxiv.org/html/1506.08485)); exact index only 1-5% better ([beam scheduling](https://arxiv.org/html/2312.07858v1)) |
| 5 | **Hover-stacked finder.** Wide or 3x detector retrained on two or three past-only stacked frames (warped by pose when moving); nominates zoom looks only | Enabler for rank 1; part of never-close-up'd | Enabler; −1 to −3 directly | Medium: consecutive-frame renders and one training run; 2-4 extra input channels, same size | False nominations spend zooms (the single-frame far finder nearly doubled false positives) | AP50 51.2 → 76.9 at 2 fps with a static camera ([Corsel et al.](https://openaccess.thecvf.com/content/WACV2023W/RWS/papers/Corsel_Exploiting_Temporal_Context_for_Tiny_Object_Detection_WACVW_2023_paper.pdf)); 0.583 → 0.839 ([Temporal-YOLOv8](https://pmc.ncbi.nlm.nih.gov/articles/PMC11598073/)); +3.1 mAP at 0.7 M parameters ([LSTM-SSD](https://ar5iv.labs.arxiv.org/html/1903.10172)) |
| 6 | **Ground evidence grid.** Per-cell log-odds from score maps taken before box suppression, with miss amounts; shared with the PMBM map of unseen men; zooms sent to cells whose evidence persists | Hidden ~3; part of single-look | −1 to −2 | Low: logic, about 1 ms | Correlated looks confirm fixed clutter; needs effective-look counting | MODA 88.2 against 11.3-74.1 ([MVDet](https://ar5iv.labs.arxiv.org/html/2007.07247)); F1 0.927 against 0.631 on stationary targets ([ClusterNet](https://ar5iv.labs.arxiv.org/html/1704.02694)); about 7 dB over ten frames ([SPIE 1305](https://astronomicaltelescopes.spiedigitallibrary.org/conference-proceedings-of-spie/1305/0000/Detecting-and-tracking-low-observable-targets-using-IR/10.1117/12.2321760.full)) |
| 7 | **Box-quality fix.** Label audit against the judge's visible box; IoU-valued heatmap target; per-edge distributions; calibrated predicted IoU feeding rank 3 | Bad box 1.3, gate never settled 3.5, half-hidden ~2 (overlaps rank 3) | −1 to −3 | Medium: training; no run-time cost | Gains measured on ResNet-50 COCO models only | Predicted IoU correlates at 0.660 with the true one ([GFLv2](https://ar5iv.labs.arxiv.org/html/2011.12885)) against 0.217 for the class score ([IoU-Net](https://ar5iv.labs.arxiv.org/html/1807.11590)); 10 of 13 bad boxes half-hidden (project) |
| 8 | **Matched retraining.** Each failure type brought to about 10,000 instances; 5-10% person-free frames with decoys; hard negatives mined from flight logs; box distillation from a larger render-trained teacher; training on slices; optional swap to a NanoDet-Plus or PicoDet head | Hidden ~3; part of single-look | −1 to −2 | Medium to high: GPU days | Detector gains have often failed to reach the patrol score | Matched sampling 52.2 against 24.0 ([structured domain randomisation](https://ar5iv.labs.arxiv.org/html/1810.10093)); +1.7 AP from box distillation ([localisation distillation](https://ar5iv.labs.arxiv.org/html/2102.12252)); +2.9 COCO AP from hard-example mining ([OHEM](https://ar5iv.labs.arxiv.org/html/1604.03540)) |
| Skip | Heavy video detectors (FGFA, SELSA, MEGA, YOLOV); full POMDP solvers; δ-GLMB and PHD/CPHD filters; crowd-counting networks; randomised or deterrent patrols; chasing unseen runners; height or approach style as quiet tactics; INT8 computation on CPUs without VNNI; training with Ultralytics code; mixing external data into render training; head or keypoint detection on wide frames | — | 0 | — | — | Sections above |

At the midpoints, ranks 1-8 add to about 26 per 2000 if the count proves reliable, and about 22 if it serves only as a prior. Because they overlap, a realistic total is 15-25 against the 19-22 needed. The target therefore depends on ranks 1-3 landing in the middle or upper part of their ranges.

Seven measurements on the simulator come before the first build. Each sets a parameter or an order in Table 6 that no paper can supply:

1. **Arrival process.** When crews reach the hole, how far apart in time their members pass, and whether stragglers exist. This fixes how long the hole watch lasts.
2. **Count accuracy.** The share of crews whose size is right from one, three and five 7x frames at 60-80 m, at the hole and at the work site, by crew size. Above about 95%, the count can cap reports as well as force them.
3. **Finder performance.** Recall and false nominations per frame at 55-100 m for single frames against two- and three-frame hover stacks, on the existing far-finder frame sets.
4. **Calibration.** The per-factor calibration and the discount for correlated looks, fitted on the logged reads.
5. **Coverage feasibility.** How much of the lane pass can be flown outside the keep-out discs before 240 s, and whether the rest fits afterwards.
6. **Zoom budget.** Zooms spent per phase, measured in mock flights.
7. **Label audit.** Overlap of the training labels with the judge's visible-pixel box.

Evaluation follows from the effect sizes. The project's paired error was 3.7 per 2000 on 1000 fresh seeds. An item therefore needs roughly 8 per 2000 to pass the project's ship rule (z ≤ −2.18) on its own (derived), and only ranks 1 and 2 might reach that alone. Development reads have lost two-thirds or more of their gain on fresh seeds. The plan is therefore:

1. Build the structural core (ranks 1-3, with 4 and 5 as enablers) and pre-register it as one candidate.
2. Screen it on development seeds only for errors, coverage and zoom budget.
3. Confirm it once on fresh paired seeds, as the night rebuild was.
4. Add ranks 6-8 later as add-ons, each confirmed the same way.

## Conclusion

The redesign changes the agent's unit of decision. Today it decides per sighting: is this figure a man, is he new, is his box good enough. The literature on look-alike targets says that per-sighting identity decays with every close pass, while the population count does not. The simulator offers an unusually clean count: one entry point, a closed arrival window, and crews small enough to fit in one zoom frame. Making the count the primary state, with identity following from it, is the one move that addresses both held mates and repeats. It is also what turns far reports from a source of repeats into a safe early answer. The drone's noise changes role in the same way. It stops being a side effect to minimise and becomes a resource to schedule: harmful while men are arriving, free once each is confirmed. And once the drone is silent, waiting for a better look costs almost nothing, which removes the trade that sank the box gate.

The evidence also marks its own limits. No paper measures:

- counting accuracy for two to five people passing one gap, seen from a drone;
- track-before-detect on detector score maps of people;
- covert flight planning against an acoustic detection radius.

Every cited gain comes from other data, other hardware and metrics that do not count single mistakes. The simulator can measure each of these within days, and the seven measurements above show whether the target is in reach before the large build begins. If the crew count proves reliable and hover stacking lifts recall at 55-85 m well above today's single-frame 30-62%, the bundle has a credible path below 20 mistakes per 2000. If either fails, the honest expectation is the mid-20s.
