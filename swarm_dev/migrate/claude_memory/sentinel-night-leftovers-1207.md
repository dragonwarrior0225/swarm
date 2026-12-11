---
name: sentinel-night-leftovers-1207
description: "What is left in the night part after v223 (replay, 882 logged flights): where the 80 remaining mistakes come from, the way-in fix defect, coverage holes map, ideas probed and dropped (closer station, approach, wind), sizes of the small arms left"
metadata:
  node_type: memory
  type: project
  originSessionId: 4f0303d0-78c2-4634-b7c0-66288019697e
  modified: 2026-12-07T12:54:58.239Z
---

Analysis of 2026-12-07 12:15-13:10 UTC on the logged stand-off flights with v223 rules (replay rows
dbg/an1207/rp_rows_nw2.json; all numbers are dev-optimistic). See [[sentinel-night-candidate-1207]],
[[sentinel-replay-identity-1207]].

**Where the 80 replay mistakes are (69 missed men + 11 false alarms: 7 repeats, 3 no_object, 1 wrong_class):**
- Missed men are well seen: median 29 clean frames each (score >= 0.8, inside, box right). Blockers: held (identity) 24,
  wait 9, small 8, short 8, none 7, hits 4, no clean frame 3.
- Every missed man heard the drone before any report; 42 of 69 heard it only in the final loop (lookouts 20, men cutting
  or pulling cable 20), 26 while walking in or to their first table.
- Report success does not depend on range between 45 and 75 m (0.89-0.95 everywhere), so standing closer (wind-aware
  station) has no evidence behind it: DROPPED. Under 16 px at first sight: 25 of 134 men missed.
- **Way-in fix defect:** the watched way-in is fixed once, from the first figure in the fence band. In 58 of 755 flights
  that fix is > 15 m off the true hole (the man had already walked on along the fence, or it was a dog / other place);
  39 flights never correct it, the drone then parks 80-105 m from the hole and those flights make 19 of the 80 mistakes
  (0.5 per flight against 0.08). Placement itself is fine at every range (+-7 m to 140 m).
- Rules probed for it on the logs (dbg/an1207/refit_probe.py, refit_probe2.py): "re-park when the unreported figures near
  the watched point stay > 80 m" fires in 24 flights and could recover at most 5 men (most triggers are reported men
  walking away); "approach a far figure a full look could not report" recovers nobody. Worth <= +0.006: not flown.
- 29 flights find no way-in at all in the lighthouse stage (far holes 130-164 m): 5 mistakes.

**Coverage holes (5 instrumented flights, c40/cov223, dbg/collect202_cov.py + dbg/an1207/cov_cells.py):** 20-63 of ~3210
cells stay unsearched (coverage 0.980-0.994). Two thirds lie 45-60 m from the dock at the park's east edge (x 40-55, y
0-40) and south-east edge (x 10-20, y -40..-70), between the lighthouse disc (37 m) and the loop; the rest in the far SW
lobe. Heights are fine (18 m; only the take-off overshoots 20 m). A mop-up after the loop (agent-side cell bookkeeping,
time to spare 23-44 s) would be worth about +0.002-0.003 of final score: not built.

**Simulator facts confirmed:** reports and coverage need the frame taken <= 20 m above ground (reports.py "too_high",
coverage.py), the flight term penalises max height, HEIGHT_LIMIT_M 45: flying higher to stand closer is not an option.
Thieves' "arrival" stage = the walk from the hole to the first table (inside), not the approach outside.

**State of play:** after v223 every identified night item is worth <= 0.01 each (way-in re-park <= 0.006, coverage mop-up
0.003, new thermal net ext_ft_hb unknown/small) and none can be confirmed alone on 420 paired seeds; a bundle would need
~2000 paired flights. 0.8 overall needs the day part (another person) under ~30 mistakes per 2000 as well.

**Checks done for v223:** day identity PASS 12:49 UTC (c40/k223_day = c40/h3_v215day on all 6 day seeds, verdicts, score,
coverage). Still owed before a swap: the ship rule itself, timing on the quiet machine, flights from the unpacked zip.
