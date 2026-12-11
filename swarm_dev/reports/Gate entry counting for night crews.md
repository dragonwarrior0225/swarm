# Report each entrant before the crew mingles

**The camera views flown today already allow fewer than 10 night mistakes per 2000 seeds. Getting there means tying a report to each man at the moment he comes through the hole in the fence, while the hole is in view and he is the only new figure there. Every rule tried so far decided who is who later, and none of them worked.** With perfect who-is-who decisions on today's frames the agent would make 6.2 mistakes; v233 makes 43.4. Under 10 therefore means recovering about 90% of the 37 mistakes now lost in the layer that decides identities and reports. Counting entrants and using the count afterwards fails. A perfect entry count used to release held figures scored 51.2, worse than today: by then the crew has mixed, and a number cannot say which figure is new. Today a tighter motion-model reach for the held rule failed the same way (48.6-54.8). Published work agrees from two directions. Doorway counters that count events at the moment of crossing stay near 95% correct per event even when their tracker swaps identities. Tracking theory supplies the missing parts: a "new man at the hole" option in each frame's assignment, a decision deferred 3-5 frames around the hole, and a confirmation bar that falls to 0.5 as loss of the man nears. The recommended order starts with a gate ledger tested in replay, aimed at the 19.3 missed men per 2000 whose entry was clearly seen. The crossing count then serves as a cap on repeats. Flights then add a watch on the hole and a nearer station looking along the fence, for the 12.2 missed men whose entry was poorly seen or unseen. Decisions learned from counterfactual replay come last. My central estimate for the end result is about 18 per 2000. It falls under 10, roughly the champion's day-plus-night total, only if every step reaches its ceiling. **The hard constraint is precision.** About 736 men enter the park on night seeds per 2000 seeds, and the ledger may add only about 2 false reports. False crossings must therefore stay below about 0.3% per entrant, an order of magnitude better than any published doorway counter, so the ledger must never report on a crossing alone. Nothing needs a new network: every ledger component costs under 10 ms per frame and a few kilobytes. No public dataset matches the geometry, so the first job is a table of entry events built from the simulator's logs.

## The views already allow under 10; the identity layer loses 37

**The measured position is unusually clear.** The replay re-runs v233's decision rules on the logged detections of its 500 stage-1 confirmation flights (400 theft nights, 100 empty nights), re-weighted to the simulator's mix of crew sizes. It counts **43.4 night mistakes per 2000 seeds: 31.5 missed men and 11.9 false reports**. On the same frames, perfect frame-to-frame tracking gives **26.6**, and perfect who-is-who decisions give **6.2**; the latter means reporting any unreported thief's good detection ([project replay](/root/.claude/projects/-workspace/memory/sentinel-entry-counting-1208.md)). The camera path therefore already shows almost every man well enough. The gap lies in how detections are joined into men and how reports are decided. Under 10 leaves only 3.8 mistakes of slack above the who-is-who oracle, and every new rule's side effects must fit inside that margin.

**Entry visibility splits the misses in three.** Of the 75 crew men missed on these flights:

| Entry view | Missed men | Per 2000 seeds | Reported men |
|---|---|---|---|
| Clearly in the picture within ±3 s of coming through the hole | 49 | 19.3 | 766 |
| In the picture but weakly seen | 12 | 4.3 | 118 |
| Not in the picture | 14 | 7.9 | 61 |

The well-seen missed men came a median 7 s after the previous entrant, and 19 of 45 within 5 s. The previous man's track or the held rule absorbed them.

**The "taken" cases are pairs walking together.** In 25 of 26, the reported man whose track took the newcomer's detection was in the same picture, a median 1.5 m away. Perfect tracking mostly turns taken men into held men rather than freeing them. Under perfect tracking, 31 missed men stay held. In 24 of those cases the reported man who "explains" the figure was out of the picture; in 23 he was last seen more than 20 s earlier; in 21 he was truly more than 20 m away. The rule's allowed reach had a median of 112 m, because it grows at 1.9 or 6.5 m/s ([project replay](/root/.claude/projects/-workspace/memory/sentinel-entry-counting-1208.md)).

Table 1 lists what the replay has already ruled out. Every row is a project measurement, not a published result.

Table 1. Decision rules already tested on the logged flights.

| Rule tested | Result (per 2000 unless marked) | What it shows |
|---|---|---|
| Remove the held rule | 666, with over 880 repeats | Holding back figures a reported man could explain is essential |
| Perfect entry count releases held figures while entrants > reported | 51.2 (missed 13.2, false 38.1); 33.8 with perfect tracking | A count says how many men are new, not which figure; a late release picks the wrong one |
| Same, releasing only tracks born after the last report / also born at the fence | 53.5 / 45.0 | Where and when a track was born is not an observed crossing |
| Motion model fitted to true thief moves used as the held reach (97.5th-99.5th percentile) | 48.6-54.8; 31.9 with perfect tracking (against 26.6) | Misses unchanged, repeats up: the explaining men were mostly still walking in, and the agent's record of where reported men are is out of date after swaps |
| Learned P(new man) (gradient-boosted trees on 34 features; AUC 0.90 overall, 0.71 on held cases) unlocking candidates | 62 → 78 replay mistakes on the older fresh set; repeats 12 → 20 | Per-frame unlocks multiply repeats |
| Head-count block: no report once reported men ≥ separate figures seen in one frame | 62 → 66 (blocked 8 real men to save 4 repeats) | A count from one frame undercounts crews |
| Stricter joining of detections to reported men's tracks | 142 → 172 (older set) | Refusing detections to reported tracks creates repeats |
| Cutting a track when simple cues signal a swap | 14% precise (needs > 50%) | Swaps cannot be found from these cues |
| Sideways look at merged crews | Nothing added | A glance does not separate men walking in single file |

Sources: [replay bounds and motion model](/root/.claude/projects/-workspace/memory/sentinel-entry-counting-1208.md); [head count, swap cues, sideways look](/root/.claude/projects/-workspace/memory/sentinel-crew-identity-1208.md); [learned P(new) and stricter joining](/root/.claude/projects/-workspace/memory/sentinel-night-research2-1207.md).

**A held figure is a reported man 95% of the time, so releasing one needs strong evidence.** Report-quality held figures are reported men 95% of the time, and still 94% at 40 m or more from the explaining man ([project note](/root/.claude/projects/-workspace/memory/sentinel-crew-identity-1208.md)). When a miss and a false report cost the same, the Bayes rule reports a figure exactly when its chance of being new is at least 0.5 ([García-Fernández et al.](https://ar5iv.labs.arxiv.org/html/2110.11788)). Moving a 5% prior to 0.5 needs evidence with a likelihood ratio of about 19 to 1. A classifier with an AUC of 0.71 cannot supply that, and neither can a tighter reach.

**Only one event in the logs carries that much evidence.** A man seen outside the fence and then inside it, through the hole, while the hole stays in view, is almost certainly new: a man already inside cannot reappear outside without going back out through the same watched hole. This evidence does not depend on what the tracker believes about identities, but it exists only for the few seconds of the crossing. The count oracle failed for the opposite reason: it had the number but not the moment.

**The precision budget dictates how the ledger may be used.** The simulator puts intruders in 2 of every 5 seeds, in crews of one to five men ([official rules](/workspace/swarm/docs/families/solar_patrol.md)), which gives about 400 theft nights per 2000 seeds. With 45% lone thieves and a mean crew of about 1.84 ([project note](/root/.claude/projects/-workspace/memory/sentinel-crew-mix-bias-1208.md)), that is roughly **736 night entrants per 2000 seeds, 336 of them second or later in their crew** (my arithmetic). Nearly every entrant is eventually reported, so a false crossing on a reported man becomes a repeat unless something else stops it. Adding at most 2 false reports therefore means **fewer than about 0.3% false crossings per entrant that pass all other checks**. Published counters manage 94-99% correct per event in clean conditions and 75-90% in hard scenes, as the next section shows. A ledger that reported on crossings alone would add several to dozens of mistakes per 2000. The crossing must act as a key alongside the agent's existing evidence. Its false-crossing rate on the 945 logged reported entrants must be measured before anything else is built.

## Doorway counters succeed by counting events at the line

**Only three of the five families of line-crossing methods suit this patrol.** The five families are:

| Family | What it counts | Suits the patrol? |
|---|---|---|
| Track-then-tripwire | A track's change of side | Yes |
| Zone or "virtual gate" logic | A track that goes from a start zone to an end zone | Yes |
| Temporal slices | Blobs in an image built from the pixels on the line over time | No: fails at low viewing angles |
| Density times velocity | A density map times a flow map, integrated across the line | No: needs a GPU |
| Event counting | Blobs born and ending in a small gate window | Yes |

On detector boxes, the three that suit it are bookkeeping costing well under 1 ms. Temporal slices are reported as not robust at low viewing angles ([Zhao et al.](https://mlanthology.org/eccv/2016/zhao2016eccv-crossing)). That is the drone's case, because any warm man standing behind the line projects onto it. Density-times-velocity networks need a GPU, and they lose to counting individuals in video anyway: count error 305.0 against 141.1 on CroHD ([DR.VIC](https://arxiv.org/abs/2203.12335)).

**Zone and event rules survive lost identities; pure tripwires do not.**

He and colleagues counted a person whose detection starts in a beginning area and reaches an end area through a counting area. Their camera looked about 45° down at a scenic-spot entrance. They reached **96.99% precision, 94.78% recall and an F1 of 95.87%**, even though their tracker made more identity switches (1,372) than the baselines (628-1,001). The zone rule shortens the continuous tracking each count needs ([He et al.](https://www.mdpi.com/2076-3417/9/8/1624/html)).

The tripwire in the MIT-licensed Supervision library (LineZone) counts a side change only after several consecutive frames on the new side. It skips frames in which a box straddles the line and remembers a track's side through short absences. Its documentation names the weakness: after an identity change, the first side seen becomes the reference "with no confirmation", so a crossing split across two identities can be lost. It also reports which detection completed each crossing ([LineZone docs](https://supervision.roboflow.com/latest/detection/tools/line_zone)).

Cokbas and colleagues' overhead thermal door sensor updates the count "only upon the completion of a door event". When a frame holds more blobs than the previous one, "the decision as to which blob will be associated with the new blob track is determined after data association". Lingering is cancelled by comparing the direction of a person's first and last crossing of the mid-line. Their multi-person version raised the share of count changes called correctly from 0.666 to 0.807 on lingering edge cases, and from 0.651 to 0.753 on a busy recording ([Cokbas et al.](https://arxiv.org/abs/2004.05685)).

Together these three systems give the ledger its rules: count events rather than tracks, decide which box is new at the moment of the event, and treat straddling and lingering as non-events.

**At a gate, visibility limits the count, not the counting rule.** GateTrace traced every missed crossing in a stadium study and on MOT20 ([GateTrace](https://arxiv.org/abs/2611.26388)). Standard trackers recovered **98.1-99.0% of clearly visible crossings but only 38.9-46.7% of low-visibility ones**. In 47-79% of the low-visibility misses there was no tracker output near the person, or no crossing was possible in the saved tracks. Removing the system's later checks cut precision from about 96% to 77%. Mapped onto the patrol, the 49 clearly seen missed entrants sit in the high-visibility regime, where a counting rule can recover them. The 26 poorly seen or unseen ones sit in the low-visibility regime, where only a different view helps. The precision result also means the agent's existing confirmation checks must stay in front of any report the ledger triggers.

**Published accuracy is far below the budget, and the best results need a geometry the drone cannot have.** An 8×8 thermal-array counter on a Raspberry Pi Zero counted single-file walks through a 180 cm door at 96% for entries and 94% for exits, and 75 of 75 through a 90 cm door. It needed at least three tracked frames per walk and could not separate "two people walking very closely". With the sensor mounted on the side, the nearer person hid the farther one ([Mohammadmoradi et al.](https://nsl.cs.uh.edu/papers/peoplecounting-dcoss17.pdf)). Vendors add three rules. Views should be as steep as possible, because "oblique views stack people behind each other" ([Ultralytics](https://www.ultralytics.com/blog/people-counting-occupancy-analytics)); one overhead thermal counter tolerates at most about 5° of tilt ([Irisys via Fluke](https://fluke.freshdesk.com/en/support/solutions/articles/19000162407-irc3000-series-indoor-people-counters)). Each person should be seen "both before and after crossing the line" ([Axis](https://whitepapers.axis.com/download/wp_counting_solutions_t10157830_2507.pdf)). And a persistence rule must stop people loitering at the line from creating extra counts. A hovering drone can meet every rule except the first. Reports need frames taken no more than 20 m above the ground, so the drone watches from 18 m and looks down only 17-27° at useful distances.

**Where the drone stands sets what it can separate.** Table 2 is my arithmetic from the official thermal camera: 640×512 pixels with a 45° diagonal field, so a focal length of about 990 px ([official rules](/workspace/swarm/docs/families/solar_patrol.md)). It assumes a drone 18 m up, a 1.75 m man and a 0.5 m body width. The figures are geometry, not measurements.

Table 2. What the 18 m view resolves at each stand-off distance.

| Ground distance to the hole | 35 m | 40 m | 50 m | 60 m |
|---|---|---|---|---|
| Look-down angle | 27° | 24° | 20° | 17° |
| Pixels per metre at the man | 25 | 23 | 19 | 16 |
| Standing man, px tall | 39 | 36 | 31 | 27 |
| Gap along the line of sight below which the rear man is hidden | 3.4 m | 3.9 m | 4.9 m | 5.8 m |
| Vertical image gap for men 2 m apart in file, viewed along their path | 23 px | 19 px | 13 px | 9 px |
| Side image gap for men 1.5 m apart, viewed across their path | 38 px | 34 px | 28 px | 24 px |
| Image offset of a man 1 m inside the fence, viewed along / across the fence | 25 / 11 px | 23 / 9 px | 19 / 6 px | 16 / 5 px |

Three conclusions follow.

**Merges come from looking along the men's path.** Men walking in file at 1-1.8 m/s ([official rules](/workspace/swarm/docs/families/solar_patrol.md)), a few seconds apart, are 2-6 m apart. From 50-60 m that gap is mostly inside the 4.9-5.8 m zone where the rear man is hidden, which matches the measured merged-box bucket.

**The bearing is the free lever.** Two men separate by more than a body width once the line of sight is more than about 15°, 20° or 30° off their walking direction, for gaps of 2 m, 1.5 m and 1 m respectively. Looking roughly along the fence achieves this and also makes the inside/outside offset 2.2-3.5 times larger.

**Standing nearer helps every row.** Moving from 50 m to 35 m shrinks the hidden zone from 4.9 m to 3.4 m and nearly doubles the fence offset. This fits v233's measured gain from its 50 m station ([project note](/root/.claude/projects/-workspace/memory/sentinel-crew-identity-1208.md)).

The price is noise. A man hears the drone at 20-40 m by day in light wind. Night adds a fifth, still air multiplies the distance by 1.25, and nobody hears it beyond 60 m ([official rules](/workspace/swarm/docs/families/solar_patrol.md)). A 35 m stand-off is a 39 m slant range, inside many men's hearing distance at night. The v241 (40 m) and v242 (35 m) screens measure exactly this trade.

## Bind each crossing to one box before the crew mingles

**The ledger is a few kilobytes of bookkeeping on the ground.** It projects the foot point of each detection onto the ground using the drone's position and attitude. Around the way in actually observed, it keeps an outer band A (0-6 m outside the fence), an inner band B (0-6 m inside) and two or three lines parallel to the fence. The rules allow a way in through a cut, the gate or the forest side, and every crew is inside within 36 s of reaching the fence ([official rules](/workspace/swarm/docs/families/solar_patrol.md)).

The ledger logs a crossing in three cases. The first is a track that moves from A to B and stays two or three frames on each side, with straddling frames ignored. The second is a figure that appears in B near the hole that no existing B track explains, while the A side was in view. The third is most of the parallel lines registering a crossing within 1 s, a vote used for one-by-one arrivals in an early overhead counter ([Sárándi 2015 survey](https://www.vision.rwth-aachen.de/media/papers/thesis_sarandi/sarandi_master_thesis.pdf)). Exits count as B-to-A crossings, and a first-versus-last-direction rule cancels lingering. A hole-watch log records for every frame whether the hole was in view.

A man walking at 1-1.8 m/s moves 0.5-0.9 m per thermal frame, at two frames a second, so he spends about 7-12 frames in a 6 m band. That is more than the three-frame minimum of the doorway systems. Access-control tailgating checks work the same way, flagging a mismatch between line crossings and door unlocks ([Kisi](https://getkisi.com/features/tailgating-detection)). The patrol's equivalent of an unlock is a reported man whose own crossing is on record.

**Taken detections come from a standard priority rule, and a birth option fixes it.** Textbook track initiation resolves conflicts by giving "a measurement in conflict to the oldest initiator" ([METU lecture after Blackman](https://users.metu.edu.tr/home405/umut/wwwhome/ee793/files/METULecture3.pdf)). A reported man's track coasting near the hole (running on its prediction because his detection dropped out) has a wide matching gate. The newcomer's detection then has only two options, "the reported man" or "unassigned", and it loses.

The fix is one assignment per frame in which each detection has three choices:

| Choice | Cost |
|---|---|
| Join an existing track | −ln(P_D·N(z; ẑ, S)) |
| Start a new man at the way in | −ln λ_b |
| Be clutter | Clutter cost |

P_D is the detection probability, and N(z; ẑ, S) is the Gaussian likelihood of detection z given the track's predicted position ẑ and covariance S. The likelihoods decide, and track age no longer does.

The birth intensity λ_b should depend on the time since the last arrival (a renewal intensity). It is the crew-size hazard P(N ≥ k+1 | N ≥ k), about 0.55 after the first man given 45% lone thieves. That is multiplied by the logged distribution of gaps since the last entrant (second groups come 30-120 s later, per the rules) and by a spatial Gaussian centred on the way in. No tracking paper with a "next arrival at the same gate" birth model was found. A Poisson birth process whose rate changes over time fits standard trackers without new theory.

Explicit births matter because measurement-driven "adaptive birth" under-counts when several objects appear in one area ([García-Fernández et al.](https://arxiv.org/abs/2207.06156)). Network-flow trackers already encode "new objects only at a known source". The k-shortest-paths tracker links its virtual source only to entry points ([Berclaz et al. patent](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/8615107)). Intertwined flows let an object appear only where its container is ([Wang et al.](https://infoscience.epfl.ch/handle/20.500.14299/116370)).

**Three cheap additions support the birth option.**

A track born at the hole should start there with a velocity prior pointing into the park, so it predicts away from the hole at once. Single-point initiation performs "consistently better" than two-point differencing ([Mallick & La Scala via METU](https://users.metu.edu.tr/home405/umut/wwwhome/ee793/files/METULecture3.pdf)).

Coasting tracks near the hole should have their velocity uncertainty capped during entry windows. Taking a detection behind the man would then require him to walk backwards.

The decision should be deferred 3-5 frames, around the hole only. The typical mistake, "the reported man took the hole detection", is contradicted two frames later when he reappears further in. Deferral keeps the alternative "he walked on, and a new man was born at the hole" alive until then. Multiple-hypothesis trackers do this with N-scan pruning, which assumes an ambiguity is settled within N frames ([Linköping lecture](https://www.control.isy.liu.se/student/graduate/targettracking/file/le5.pdf)). With at most three tracks and three detections near the hole, that is a few hundred hypotheses.

Entry order is a further free cue: in the first seconds inside, the man who came in first is further along the path. How often men overtake must be measured in the logs, because no paper formalises this.

**Merges need hard assignments.** Blom and Bloem modelled two targets that the sensor cannot always resolve. Adding only a "merged measurement" model raised track coalescence (both tracks collapsing onto one target) from 1% to **76%**. Adding the merge model and pruning all but the most likely assignment before merging cut coalescence to 0%, with 72% of runs ending "both correct or both swapped" ([Blom & Bloem 2007](https://reports.nlr.nl/bitstreams/69d74486-b3cd-42fb-be35-659839dc689f/download)). Their later work found that once targets separate without appearance cues, an output that keeps each track's path continuous beats one that minimises the chance of a swap, while plain averaging ends in 100% coalescence ([Blom & Bloem 2011](https://skoge.folk.ntnu.no/prost/proceedings/cdc-ecc-2011/data/papers/1421.pdf)). Joint probabilistic data association (JPDA)-type filters, which average over possible matches, "initially produce only one track" when two targets start close together. Multiple-hypothesis and belief-propagation trackers start both ([Kropfreiter et al.](https://arxiv.org/html/2308.06326v2)). That is exactly a pair stepping through the hole. The logs already supply the merge signal: a tall box of 2.4-2.7 m, against 1.7-2.0 m for one man ([project note](/root/.claude/projects/-workspace/memory/sentinel-crew-identity-1208.md)).

**Confirm in one or two frames, and lower the bar as loss nears.** Score-based confirmation is a sequential probability ratio test. It adds ln(P_D·N/β_FA) per hit, where β_FA is the density of false detections, and confirms at ln((1−P_TM)/P_FC). Here P_FC is the accepted chance of confirming a false track and P_TM the accepted chance of deleting a true one. In the lecture's example (P_FC = 0.01, P_TM = 0.1) the bar is about 4.5, so with little clutter one clean hit confirms a man. A 3-of-5 rule needs at least 1.5 s at two frames a second, long enough for the next man to arrive ([METU lecture](https://users.metu.edu.tr/home405/umut/wwwhome/ee793/files/METULecture3.pdf)).

For deciding whether a man is new, waiting pays only while another decisive look is likely. Report now if P(new) ≥ 1/(2 − q), where q is the chance of such a look before the man is lost. The bar therefore falls to 0.5 as the deadline nears, which matches published deadline results ([Frazier & Yu](https://proceedings.neurips.cc/paper/2007/hash/9c82c7143c102b71c593d98d96093fde-Abstract.html)). The "short track" and "still collecting proof" buckets are exactly the men lost while that test was still running.

**The crossing settles two questions at once.** It shows the man is new. It also shows he is inside the fence, which the scoring rules require "when the frame was taken" ([official rules](/workspace/swarm/docs/families/solar_patrol.md)), so it acts on the fence bucket too. To decide that one more man has arrived, a windowed CUSUM or finite moving average over the last few frames at the hole fits a published optimality criterion. That criterion is to catch an arrival within a fixed window while bounding false alarms in that window, without knowing the signal strength ([Tartakovsky et al.](https://arxiv.org/abs/2102.01310)).

**The count is a cap and a guide, not a release.** It has two decisive uses. First, suppose the hole was in view through a crew's whole entry window and the count says the crew is almost surely complete (P(N ≤ reported) above about 0.9-0.95). Then reports of figures first seen far from the way in should be blocked. Second, "men entered minus men reported" is the number still unfound. That is the quantity Skoglar and colleagues use to trade searching for undiscovered targets against re-finding known ones ([Skoglar et al.](https://www.mdpi.com/2072-4292/4/7/2076)), so it should set how long the watches on the hole and on the crew last.

This differs from the failed head-count block in two ways. Crossings are counted one after another, so the whole crew never needs to be visible at once. And the count keeps an explicit share of probability for men who may have entered unseen, taken from the hole-watch log, so an unwatched hole blocks nothing. With five men or fewer, that posterior can be enumerated exactly. It is the small-crew form of capture-recapture counting with misidentification ([Link et al.](https://pubs.usgs.gov/publication/70037051)).

For repeats, one more tool helps: track-segment association. It predicts an ended reported track forward, runs a young track backward to the same time, and joins the two if they match. In radar it improved track continuity and cut false tracks ([Yeom et al.](https://experts.mcmaster.ca/scholarly-works/144032)), but it repairs breaks, not swaps ([Raghu et al.](https://unpaywall.org/10.1109%2FTAES.2018.2820364)).

Table 3 maps each measured mistake bucket to the ledger. Bucket sizes are measured. Ceilings assume the gate reaches only the share of men whose entry was seen well (49 of 75). Realistic cuts are my estimates.

Table 3. Expected effect of the replay-side ledger (steps 1 and 2) on each measured bucket, per 2000 seeds.

| Bucket | Now | What acts on it | Ceiling for gate methods | Realistic cut | Main risk |
|---|---|---|---|---|---|
| Newcomer's detection on a reported man's track | 7.9 | Report at the crossing, before the pair walks together; birth option, inward start and deferral at the hole | about 5 | 3-5 | A reported man loitering in the hole creates a false crossing |
| Held (a reported man out of view could be there) | 5.4 | A watched crossing outweighs the hold for the man it is tied to | about 3.5 | 1-2.5 | Releasing the wrong figure, as the count oracle did |
| Track too short | 3.4 | Existence confirmed in 1-2 frames; crossing as evidence of novelty | about 2.2 | 1-2 | Confirming clutter |
| Still collecting proof | 3.4 | Bar falls to 0.5 as loss nears; crossing as proof | about 2.2 | 1-2 | A badly calibrated P(new) creates repeats |
| Inside/outside fence | 3.2 | Crossing proves inside; along-fence station in flights | about 2.1 | 1-2 | Depth error along the line of sight fakes a crossing |
| Two men in one tall box | 3.1 | Two crossings or a tall box count as two entrants; entry order; hard assignments only | about 2 | 0.5-1.5 | Coalescence |
| Looks like a dog | 2.3 | Dogs wander inside the fence ([official rules](/workspace/swarm/docs/families/solar_patrol.md)), so an upright figure followed in from outside is a man | about 1.5 | 0.5-1 | A dog near the hole |
| Always under 20 px | 1.6 | Nothing in replay; nearer station in flights | 0 | 0 | Being heard at 35-40 m |
| Repeats of reported men | 9.1 | Fewer swaps involving unreported men; cap after a watched, complete entry; track-segment association | about 6 | 2-5 | The cap blocks real men when a crossing was missed |
| Report on nothing; other small buckets | 4.0 | None | 0 | 0-0.5 | — |
| **Total** | **43.4** | | | **10-22 gross; 8-20 after 1-3 repeats the ledger itself adds** | |

Steps 1 and 2 should therefore take 43.4 to about **24-35, central near 28**. The rest must come from views and learned decisions.

**Cost fits the limits.** The ledger, the confirmation scores and the assignment with birth and clutter options cost well under 1 ms per frame in numpy for ten figures. Deferral around the hole costs an estimated 2-10 ms, and only during entry windows of at most 36 s per group. No model memory is added. These are estimates. v233 passed the project's timing check with a worst five-decision window of 476 ms out of 500 ([project note](/root/.claude/projects/-workspace/memory/sentinel-crew-identity-1208.md)), so the deferral must be timed on a quiet machine before any flight.

## Learn per-event and per-night quantities, never per-frame unlocks

**Why the learned unlock failed.** It scored an AUC of 0.90 offline but raised mistakes from 62 to 78 when run inside the replay. The literature names the mechanisms. A policy with per-step error ε on an expert's states can make up to T²ε mistakes on its own state distribution, and the bound is tight ([Ross et al.](https://arxiv.org/abs/1011.0686)). Predictions that drive decisions change the outcomes they predict ([Perdomo et al.](https://arxiv.org/abs/2002.06673)). Offline accuracy is weakly linked to closed-loop quality: "a network with very low prediction error can be catastrophically bad at actual driving" ([Codevilla et al.](https://arxiv.org/abs/1809.04843)), and a rule-based planner more than twenty years old beat the learned ones on nuPlan ([Dauner et al.](https://arxiv.org/abs/2306.07962)). Post-hoc calibration "falls short" under shift ([Ovadia et al.](https://arxiv.org/abs/1906.02530)). Features that echo the old rules' own decisions invite the model to copy them ([Wen et al.](https://arxiv.org/abs/2010.14876)).

Repetition makes it worse. A candidate held for 40 frames at a 1% per-frame false-unlock rate is wrongly unlocked with probability 1 − 0.99⁴⁰ ≈ 33%, which a frame-level AUC hides. A ground-truth teacher that labels "this candidate is new" would only reproduce that classifier. Its privileged knowledge is averaged away during imitation, the "imitation gap" ([Weihs et al.](https://arxiv.org/abs/2007.12173)): "the expert does not know what the trainee cannot see" ([Warrington et al.](https://arxiv.org/abs/2012.15566)).

**Worth learning: quantities decided once per event or once per night.** Four qualify.

A crossing classifier should be scored per event, as door-sensor work does.

A per-night posterior over crew size is fixed after the entry window and does not depend on later reports, so feedback barely touches it. It should be calibrated separately for each band of hole-watch time.

A binding scorer that picks which detection is the entrant can be tiny. PolarMOT, which uses geometry only, has 70,000 parameters and trains with 40-60% of nodes dropped plus fake boxes ([PolarMOT](https://arxiv.org/abs/2208.01957)). It should be trained on the tracker's own outputs, as 3DMOTFormer is, "to reduce the distribution mismatch between training and inference" ([3DMOTFormer](https://arxiv.org/abs/2308.06635)). It must refine the model-based tracker, never replace it. A learned motion-only tracker made 1,490 identity switches against 680 for a hand-built one ([Milan et al.](https://arxiv.org/abs/1604.03635)); neural-enhanced belief propagation keeps the model and lets the network correct it ([Liang & Meyer](https://arxiv.org/abs/2203.09948)).

Report-or-wait decisions should be labelled by their cost to the end of the flight, not by identity. At each decision state, the replay branches into "report now" and "hold", runs both to the end of the flight, and labels the state with the difference in final misses and repeats. This is AggreVaTe's cost-aware imitation ([Ross & Bagnell](https://arxiv.org/abs/1406.5979)), and LOLS can improve on a suboptimal reference policy ([Chang et al.](https://arxiv.org/abs/1502.02206)). These labels automatically price the later taken and repeat consequences that sank the learned unlock.

**Train on the new rule's own states.** In "replay-DAgger", each round replays training flights with the current learned rule, relabels every state it reaches, and retrains. Training stops when the decisions stop changing. Relabelling the states the student itself reaches is what made "learning by cheating" work: in its ablation, direct imitation reached 20% success, plain two-stage training 16%, and labels for every option plus training on the student's own states 100% ([Chen et al.](https://arxiv.org/abs/1912.12294)). MT3 is a warning about operating points. This learned tracker, trained on unlimited simulated data, beat a strong model-based filter on misses (1.995 against 3.225) but made more false tracks (0.364 against 0.163) ([MT3](https://arxiv.org/abs/2104.00734)). Under the ×5 rule, where each miss or false alarm wipes out 5 of the best seeds, that trade must be moved.

**Set the operating point with risk-controlling methods and test it the project's way.** Thresholds should be chosen on held-out flights from the last training round, against a target such as "added repeats per 2000 ≤ r". Three methods give such guarantees: selective classification with a guaranteed risk ([Geifman & El-Yaniv](https://arxiv.org/abs/1705.08500)), conformal risk control ([Angelopoulos et al.](https://arxiv.org/abs/2208.02814)) and Learn-then-Test ([Angelopoulos et al.](https://arxiv.org/abs/2110.01052)).

Evaluation should follow the project's own lessons:

| Practice | Why |
|---|---|
| Split by flight, never by frame | Frames from one flight are not independent |
| Compute every feature causally inside the replay | Avoids features that see the future |
| Report the first-unlock error per candidate, on the held and taken populations | A frame-level AUC hides repeated unlock chances |
| Test inside the replay, on flights never used for tuning | Offline scores predict closed-loop results poorly |
| Run a null control with shuffled labels | Measures how big a gain pure chance produces |
| Use paired-seed bootstrap intervals | Point estimates from few runs show "substantial discrepancies" ([Agarwal et al.](https://arxiv.org/abs/2108.13264)) |

A few hundred trees or a two-layer network fits under 1 MB and scores ten candidates in microseconds. It converts to ONNX through Hummingbird or onnxmltools ([Hummingbird](https://arxiv.org/abs/2010.04804)). Scores must be checked to be bit-identical between the training code and the shipped agent.

**Learning where to fly comes last, and its teacher must be fair.** The teacher should be a planner that scores options against worlds sampled from the agent's own belief, the clairvoyant-oracle-with-posterior-sampling scheme ([Choudhury et al.](https://arxiv.org/abs/1705.07834)). It should not be a pilot who knows where hidden men are. At a few hundred simulated flights per hour, five to ten such rounds of 300-500 flights cost 10-20 hours of compute.

## Simulator logs are the dataset; public sets only test the logic

**No public dataset fits, so five should be built from the simulator, in this order.** No public set shows thermal imagery of a fence hole from 15-50 m with entry labels, and none combines night aerial thermal views, crews of one to five and identities. The ledger itself needs no training data.

**The first and most important is a gate-event table** with one row per true entrant across all three logged replay sets: the 500 stage-1 flights, the 880 fresh v223 flights and the 882 development flights. Each row records the true crossing time (from the man's "inside" flag), the position and type of the way in, and whether the hole was in view in each frame from 10 s before to 10 s after the crossing. It also records the detections, the agent's tracks and the drone pose, the gap to the previous entrant, the crew and group, and whether and when the man was reported. Labels should follow the door-sensor convention that the count changes only when a figure has fully left the gate region ([TIDOS](https://vip.bu.edu/projects/vsns/cossy/datasets/tidos/)), scored per event within ±1 s ([Cokbas et al.](https://arxiv.org/abs/2004.05685)). This table yields the false-crossing rate on the 945 reported entrants, how often crossings are tied to the right box, and how often men overtake.

The other four follow from it. A counterfactual decision table holds every held, taken, short-track, fence and proof state, with the outcomes of both the report-now and the hold branches. A crew-size table holds one row per night, with gate features and the true crew size. Scripted hard entries cover tight single file at 1-2 s gaps, side-by-side pairs, loitering in the hole, second groups 30-120 s later, a man stepping out and back in, and entries through the gate and the forest side. Last, the replay set must be re-collected after every change to the camera path, because rules tuned on one camera path do not transfer to another.

Table 4. Public sets that can test the gate logic or motion priors; none is needed to ship.

| Item | What it holds | Licence (commercial use?) | Use here |
|---|---|---|---|
| [Edinburgh Informatics Forum](https://homepages.inf.ed.ac.uk/rbf/FORUMTRACKING) | 92,000+ tracks from an overhead camera about 23 m up, about 9 fps, named entrances and exits | © R. Fisher, cite (unclear) | Internal check of crossing and order rules on real walkers; at 24.7 mm per pixel a shoulder spans about 18-24 px, close to our men |
| [VISAL line counts](http://visal.cs.cityu.edu.hk/downloads/) | Line-crossing ground truth for UCSD, Grand Central and LHI (7 MB zip, live on 2026-12-08) | None stated (unclear) | Line-counting evaluation protocol on real walking |
| [TIDOS](https://vip.bu.edu/projects/vsns/cossy/datasets/tidos/) | Overhead 32×24 thermal door recordings: 118,208 frames, 261 entries and exits, with loitering and simultaneous passes | Non-commercial (no) | Event-labelling template; list of hard cases |
| [DUT / CITR](https://github.com/dongfang-steven-yang/vci-dataset-dut) | Top-down tracks from a hovering drone (1,793 + about 340) with 4K source video | No licence file (unclear) | Virtual-gate ground truth from a drone; motion priors |
| [Thermal soccer](https://www.kaggle.com/datasets/aalborguniversity/thermal-soccer-dataset) | 8 players filmed by elevated thermal cameras, annotated for tracking | CC BY-SA 4.0 (yes, share-alike) | Merged-figure crops if a two-man detector head is ever built |
| [UNIRI-TID](https://ieee-dataport.org/open-access/thermal-image-dataset-person-detection-uniri-tid) | Night thermal video of people near forest simulating border crossings; 6,111 frames with person and dog boxes | CC BY 4.0 (yes; the page also mentions a subscription) | Detector pre-training only |
| [PD-T](https://www.mdpi.com/1424-8220/20/7/1982/htm) | Thermal cameras on 9 m poles; groups of players; far and low-resolution cases | Unknown | Internal test of a merged-figure detector |
| [TU/e Crowdflow](https://data.4tu.nl/datasets/b8e30f8c-3931-4604-842a-77c7fb8ac3fc) | 20,000 single-walker head tracks from an overhead sensor | 4TU general terms (unclear) | Speed and turning statistics |
| [AVDL](https://zenodo.org/record/6274296) | Roadside line-slice crossing counts, 9,073 pedestrian crossings | CC BY 4.0 (yes) | Weak fit (road view) |

**Licences rule out shipping anything trained on most of these, and nothing needs to be shipped.** TIDOS and the bus-door PCDS set are non-commercial ([PCDS](https://github.com/shijieS/people-counting-dataset)). The Forum, VISAL and DUT terms are unclear. That does not matter here, because the ledger is rule-based and the learned parts above train on simulator logs. The public sets serve only to check that the crossing and order rules behave sensibly on real human walking before the simulator's statistics are trusted.

## Four steps, each with a go or no-go number

**Step 0 takes hours and decides how far replay can go on today's camera path.**

The first check asks what blocked each of the 49 well-seen missed entrants. v233 already has an entry proof, a track followed from outside for at least two frames. For each man, the replay should show what stopped that proof at the crossing: a reported man's track took him, the held rule held him, the fence was ambiguous, or his track was too short.

The second is a gate oracle in replay. It forces a report on each true entrant's first good frame within 3 s after his crossing, and so bounds everything a ledger can do on this camera path. I expect about 20-24, because the 19.3 well-seen misses disappear along with some of the repeats their swaps caused.

The third runs the crossing detector on all 945 reported entrants. Work goes ahead only if false crossings stay below about 0.3% after the existing checks.

The fourth finds when the 14 unseen entries happened: before the drone reached its station, during a second group, or while the camera looked elsewhere. The answer sets what the hole watch must cover.

**The gate-oracle result decides how much the flights must deliver.** If it comes out near 16, under 10 is plausible. If it comes out near 24, flights would have to remove nearly all of the 12.2 poorly seen and unseen entries plus most remaining repeats. That is out of reach without a new idea.

**Four main steps follow, each with its own keep-or-drop rule.**

Step 1 builds the ledger in replay: crossing events, the birth option, inward initiation and deferral around the hole, and reports at the crossing. It is screened on the stage-1 set and confirmed on the v223 and development sets as hold-outs, with a null control. It stays only if it removes at least about 8 mistakes per 2000 without repeats rising.

Step 2 adds the count cap and track-segment association. They stay only if repeats fall by 2 or more while misses do not rise.

Step 3 moves to flights. The drone watches the hole while the count says men remain unreported, which takes at most 36 s per group plus the 30-120 s window for a second group. It flies the nearer, along-fence station that the v241/v242 screens support. The replay set is then re-collected, and steps 1 and 2 are re-tuned on it.

Step 4 applies cost-to-go learning with replay-DAgger to the decisions that remain.

Table 5. Expected path in night mistakes per 2000 seeds; only the starting point is measured.

| After | Range | Central | What must be true at the low end |
|---|---|---|---|
| Today (v233, replay) | 43.4 | 43.4 | — |
| Step 1: gate ledger in replay | 28-36 | 31 | Gate oracle near 20; false crossings under 0.3%; crossings tied to the right box in 80%+ of cases |
| Step 2: count cap and segment association | 24-35 | 28 | Hole watched through most entry windows, so the cap is decisive |
| Step 3: hole watch and nearer, along-fence station (flights) | 16-26 | 21 | Most of the 12.2 poorly seen entries become clear; no hearing penalty at 35-40 m |
| Step 4: cost-to-go learning on what remains | 13-24 | 18 | Learned waits beat the hand-set bar without adding repeats |

**My central estimate is about 18; under 10 needs the low end of every row and a little more.** That is roughly the champion's combined day-and-night total, and it means the decision layer must recover about 90% of what the who-is-who oracle recovers. No published counting or tracking system reports report-once precision at that level for look-alike entrants. Under 10 is reachable in principle, since the views allow 6.2. Nothing in the evidence yet shows it is reachable in practice.

## Conclusion

The research changes the question from "who is this figure?" to "when is that question cheap to answer?". Every rule tested so far answered it late: the count release, the born-at-the-fence filter, the learned unlock and today's motion-model reach. By then the crew has mixed, the agent's record of where reported men are is out of date, and a 95% base rate beats every cue the agent holds. At the hole, during the few seconds of a crossing seen in full, the question nearly answers itself. On this reading a count is worthless as a number and valuable as a timestamped event bound to one box. Doorway counters, tailgating checks and single-source flow trackers all encode that same idea.

Two consequences follow for the patrol's design. First, the hole is part of the identity system, not just a place to wait. The rules make watching it cheap: a crew is inside within 36 s of reaching the fence, and any second group follows 30-120 s later. Second, finding out whether under 10 is attainable costs one afternoon: build the gate-event table and run the gate oracle before building anything else. Its result splits the remaining work between the decision layer, which replay can test in minutes, and the camera path, which only flights can test.
