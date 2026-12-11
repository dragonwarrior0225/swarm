---
name: sentinel-thermal-identity-lead
description: "CLOSED 2026-12-04 (no patrol gain, see sentinel-dark-weave-1204): thermal look model thid_a tells a man from a crew mate AUC 0.89 per crop / 0.92-0.95 per burst; passive collector collect_thlook.py"
metadata:
  type: project
---

Night identity has only used the 7x night-vision close-up look (weak, worse on dark nights) plus place. The simulator gives
every garment its own temperature in the thermal camera (intruders.py catalogue): skin 33.5 C, t-shirt 30, hoodie 27,
work jacket 25, puffer 23.5; balaclava 29 / gaiter 28 / hair 29.5 / cap 26 / beanie 26.5; gloves 28 (bare hands 33.5);
trousers 26.5-27.5 (no use); pack and cable coil are passive (cold patch or band on the back/shoulder).
Measured on v100 thermal frames (men 47-60 px tall, 8-bit grey, background ~50): torso mean differs between crew mates
(seed b: 162 / 171 / 184 / 205; seed c: 185 / 189 / 213; seed a: 217-220 for three men, 198 for the one with a coil) with
within-man spread 3-15 grey levels. Mates share the top's temperature class about 31% of the time, so thermal alone cannot
separate every pair; with mask/gloves/pack perhaps ~5% of pairs stay identical. Nothing in the agent uses this yet.

**Why it matters:** thermal-frame reports (v130-v141) are valid boxes but leave a man with NO look, and 14% of them were
reported again later (see [[sentinel-night-arms-1203]]); dark nights have poor close-up looks ([[sentinel-dark-nights]]).
A thermal look stored at report time and compared at later sightings is the missing identity cue for both.

**Data collection (started 2026-12-03 ~00:00 UTC by c40/chain_thid.sh after the arm A run):**
- `dbg/collect_thid.py AGENT SEED OUT_JSON` (v100 flies; every thermal feed frame: crop of each thief with longer box
  side >= 26 px, 112x112 uint8 canvas top-left aligned; rows = man, t, h, w, scale, judge box, inside, stage, ground range,
  hears, reacting, place, crop origin; `men` = outfit per man: garments, colours, build, reaction). THID_STOP_S=110 for a smoke test.
- Queue c40/queue_thid.txt: 720 unused night theft seeds of seedpool/new8000 (640 crews, 80 lone; none in the evaluation
  population) -> data/thid/SEED.json + SEED.npz. Check `ls data/thid | grep -c npz`.

**First result (130 seeds, 3568 crops): AUC 0.75 - DATA-LIMITED, superseded.** (Its "track_N" 0.92-0.98 compared adjacent
frames; the metric was fixed to bursts >= 20 s apart.)

**Full-data result (2026-12-04 01:22 UTC; models/thid_a = thid_train.py --width 32 --iters 8000 on 715 seeds, 20763 crops,
1707 men; validation = seeds with crc32(seed) % 6 == 0, 3308 crops):**
- same man (>= 20 s apart) vs crew mate, crop level: AUC 0.894 (26-40 px 0.825, 40-60 px 0.932, 60+ px 0.983);
- burst level (sightings >= 20 s apart; prototype = mean of first n crops): n=1 0.80, n=3 0.92, n=8 0.95; share of mates
  below the same-man 90% quantile 0.64 / 0.22 / 0.12;
- garment heads: top 87% (5 classes), back item 86%, head 67%, gloves 67%, mask 47%, build 30%.
- Thermal frames are 640x512, 35.8 x 29 deg, ~1 per second when alternating feeds; a man is 40-70 px tall at tilt -45 from
  17 m, i.e. in the good range whenever he is in the thermal frame at all (the 7x close-up has NO thermal mode).
- thid.onnx is 11.2 MB at width 32 (batch 1, input x 1x1x64x64 in [0,1], output e 64-d L2-normalised); the package is
  36.4 of 50 MB, so a shipped version needs width 16-24 or fp16.
- Training crops are JUDGE boxes; the agent would use its own detector boxes (box jitter is in the augmentation, but
  check the AUC on detector-box crops from the passive logs before trusting it).

**Passive collector (2026-12-04): `dbg/collect_thlook.py AGENT SEED OUT_JSON`** = collect132 + `tlooks` (per thermal
frame and track updated in it: track, t, n, box h/w, score, true kind/who by IoU, inside, the track's man, range, box) with
the 64x64 letterboxed crops in OUT[:-5].npz; each close-up read also keeps `n`, `tmap` ([track, man, reporter] before the
read) and `new_man`; plus tracks_end, reopen_log, pair_log. The agent flies unchanged (verdicts must equal the plain
run). Purpose: OFFLINE replay of v100's same-man decisions with a thermal distance added (no re-roll noise), on the
1102 night theft seeds (the model never saw them). Identity mistakes are the largest class: per 2000 seeds about 20 men
lost to wrong holds by day, 17 at night, and ~23 repeats.

**Next steps:** run collect_thlook.py over the night theft seeds; offline: fit the thermal term on half the seeds, count on
the other half the wrong holds / repeats it fixes against right decisions it breaks; only if clearly positive build a
v100-based candidate (smaller net, timing check on idle pinned cores) and test it on fresh hold-out seeds with the
[[sentinel-eval-bias-lesson]] protocol.
**How to apply:** treat as a lead, not a result; expected size if it works is ~10-15 mistakes per 2000 seeds (x5 +0.03).
