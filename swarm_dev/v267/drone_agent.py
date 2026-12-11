"""Swarm Sentinel agent v267 (v266 + follow-up looks of v261/v263) = (v260 + by day a short fence watch: 18 s a watch, 45 s a patrol, watch-crew rule; + far edge rule WITHOUT the depth slope: from 28 m a man placed under 10 m inside needs an earlier look, 0.8-8 s before, that also placed him 1 m inside; no far bystander at the fence line) -- v260 (v246 day schedule: take-off at once, out and back; + by day: the other men in a close-up are read and reported, a look back at a reported man's last place before a far "him again", and the box gate of v251) -- v251 (v250 + by day a report waits for a surer close-up when score < 0.8 and box rating < 0.82) -- v250 (v246 + by day: docked for the first 120 s, then one sweep far end first) -- v151 (v100 + dark nights: when the colour frames show only grain the thermal camera searches alone, the nose swinging side to side along the lane): a full patrol that finds people with the wide cameras, confirms each with a close-up and
reports every man once. v76 = v57 + what a man wears (a garment net on each close-up) folded into the same-man rule.

Flight (as v20): lanes 25 m apart planned from the fence in the site map, flown facing the direction of travel at
17 m over the ground, then cross sweeps while time allows. Colour and thermal frames alternate at night.

What changed against v20 (each behind a switch so it can be measured on its own):
- The ground is known. The park's terrain never moves between seeds, only the dock does, so the agent carries a
  survey of the ground (park.npz, a 1 m grid) and finds the dock in it from the fence corners of the site map. A man
  is placed where the ray through his feet meets that ground, from the camera's pose when the frame was taken, and
  again from his feet in the 7x close-up (about 0.5 m). v20 read the ground from laser points, a third of them on
  panel tables, and placed one sighting in six more than 5 m off: one man became two or three tracks and was
  reported again.
- Every reported man is kept in a ledger: his looks (re-id vectors from several close-ups, more gathered while he is
  near and in view), and where and when he was seen. A track put down as a reported man keeps updating him while it
  is near. A confirmed sighting beyond walking reach of every place he was seen is a new man; otherwise a rule fitted
  on recorded patrols weighs the look against distance and time, set to hold rather than repeat when unsure (a new
  man wrongly held is often judged again later; a repeat is always a false alarm). A probable match is looked at
  once more before it is decided.
- By day a confident detection far up the colour frame is worth a close-up too (v20 dropped the top third, where a
  late crew or a runner is often seen first).
- A track moving faster than a walk is a runner: it is zoomed first and again soon, with the close-up aimed where
  he will be, and he is reported as soon as he is placed inside the fence: he is on his way out.
- At night the colour frames are searched too, with their own detector (the thermal frame covers a narrow band).

v47-v57: a sighting's mean look is compared with each reported man's mean look (several close-ups each, the look
network retrained on rendered close-ups, its distances mapped to the scale the rule was fitted on); the same-man rule
is refitted on the agent's own decisions with how fast he would have had to walk, and holds rather than repeats when
unsure (cut 0.25); a probable match is looked at again 4 s later from a new angle; a track seen apart from a man's own
track in two frames is not him unless the look plainly says so; no report from a close-up showing only head and
shoulders (the judge's box spans the legs seen under the panel table too); a man lying flat that the wide detector
takes for a big dog gets a close-up; at night a near man (within 35 m, well lit by the infrared beam) is confirmed
from 0.45; runners from 0.45; nothing within 8.5 m of the dock.
On 535 seed-checked theft seeds (200 of them never used in development): v57 85 missed + 25 false alarms, v50 95 + 27,
v45 (on 335 of them) 60 + 40. No false alarm on 100 empty seeds.
"""

import math
import os

import numpy as np

ACTION_DIM = 24
MAX_HORIZONTAL_MPS = 5.0


def _flag(name, default):
    return os.environ.get(name, default) == "1"


CRUISE_HEIGHT_M = float(os.environ.get("SP_CRUISE", 17.0))
LANE_SPACING_M = 25.0
TILT_DEG = float(os.environ.get("SP_DTILT", -45.0))
NIGHT_TILT_DEG = float(os.environ.get("SP_NTILT", -45.0))
# Dark nights (v150): the colour frames show only grain, so the thermal camera searches alone.
DARK_LEVEL = float(os.environ.get("SP_DARK_LEVEL", 0.0))   # dark when the colour frames' mean brightness is under this (0: never)
DARK_FRAMES = 6                                             # ... judged once, on this many colour frames taken at patrol height
DARK_RUN = int(os.environ.get("SP_DARK_RUN", 0))            # then: thermal frames per colour frame (0: thermal only)
DARK_WEAVE_DEG = float(os.environ.get("SP_DARK_WEAVE", 30.0))   # ... and the nose swings this far either side of the lane
DARK_WEAVE_S = float(os.environ.get("SP_DARK_WEAVE_T", 4.0))    # ... once in this many seconds (triangle wave)
DARK_WEAVE_GAIN = float(os.environ.get("SP_DARK_WEAVE_K", 1.0))
DARK_TTILT_DEG = float(os.environ.get("SP_DARK_TTILT", -33.0))   # tilt of the thermal frames on a dark night
FENCE_INSET_M = 4.0
LEG_MARGIN_M = 1.5
CORNER_STEP_M = 3.0
SAMPLE_M = 1.0
WAYPOINT_M = 2.0
BRAKE_MPS2 = 1.5
HOME_MARGIN_S = 30.0
SECOND_PASS = True
MAX_PASSES = 8
DAY_TAKEOFF_S = float(os.environ.get("SP_DAY_TAKEOFF", 0.0))   # by day: stay docked (unheard) until this long into the patrol (0: at once)
DAY_PASSES = int(os.environ.get("SP_DAY_PASSES", 8))             # by day: sweeps flown at most
DAY_ROUTE_REV = _flag("SP_DAY_REV", "0")                         # by day: the sweep far end first, so that it ends by the dock
BYSTAND = _flag("SP_BYSTAND", "1")                                # by day: the other men in a close-up are read too
BY_REPORT = _flag("SP_BY_REPORT", "1")                           # ... and a plainly new one is reported on that picture
BY_P = float(os.environ.get("SP_BY_P", 0.7))                    # ... scored at least this by the close-up net
BY_NEW_P = float(os.environ.get("SP_BY_NEW_P", 0.25))            # ... and no reported man this likely to be him
BY_OWN_D = float(os.environ.get("SP_BY_OWN_D", 0.35))            # a look this near a reported man is a claim on him ...
BY_MARGIN = float(os.environ.get("SP_BY_MARGIN", 0.1))           # ... that beats another's in the picture by this much
BY_MIN_H_PX, BY_EDGE_PX, BY_SAME_IOS, BY_RANGE_M, BY_MAX = 30.0, 6.0, 0.3, 25.0, 3
BY_MARGIN2 = float(os.environ.get("SP_BY_MARGIN2", 0.3))         # ... or by this much when the claim is only plausible
BY_RIVAL_MAX = float(os.environ.get("SP_BY_RIVAL", 0.8))         # ... (a look under this)
BY_UNLABEL = _flag("SP_BY_UNLABEL", "1")                         # a labelled track showing someone else is decided afresh
GATHER_KEEP_DAY = float(os.environ.get("SP_GKEEP_DAY", 0.5))     # by day an extra look joins his only this near his others
CLOSE_TRUST_D = float(os.environ.get("SP_CLOSE_TRUST", 0.4))      # by day a plain match needs a trusted look this near
GATHER_OWN = _flag("SP_GOWN", "1")                               # ... and nearer to his than to any other reported man's
LOOKBACK = _flag("SP_LOOKBACK", "1")                             # by day: look at a reported man's last place before a far "him again"
LB_MIN_M = float(os.environ.get("SP_LB_MIN", 16.0))              # ... when that place is this far from the new sighting
LB_NEAR_M, LB_FAR_M = float(os.environ.get("SP_LB_NEAR", 12.0)), float(os.environ.get("SP_LB_FAR", 95.0))   # ... and this far from the drone
LB_MIN_DT_S = float(os.environ.get("SP_LB_DT", 3.0))             # ... and he was last seen this long ago
LB_SAME_D = float(os.environ.get("SP_LB_D", 0.3))                # the man found there is him: a trusted look this near ...
LB_REL_D, LB_REL_MARGIN = float(os.environ.get("SP_LB_REL", 0.6)), float(os.environ.get("SP_LB_RELM", 0.3))  # ... or under this and nearer than the new man's by this
LB_RADIUS_M = float(os.environ.get("SP_LB_R", 10.0))             # ... standing this near the place
LB_TIGHT_M, LB_TIGHT_D = float(os.environ.get("SP_LB_TM", 2.5)), float(os.environ.get("SP_LB_TD", 0.7))   # ... or right on it, looking no less like him than the new man does
LB_SCORE = float(os.environ.get("SP_LB_P", 0.5))                 # ... a person scored this
LB_TOTAL = int(os.environ.get("SP_LB_TOTAL", 5))                 # look-backs a patrol at most
LB_S = float(os.environ.get("SP_LB_S", 6.0))                     # one lasts at most this long
LB_HOLD_S = float(os.environ.get("SP_LB_HOLD", 25.0))            # a track cleared this way stays "not him" this long
LB_P_MAX = float(os.environ.get("SP_LB_PMAX", 0.95))             # only when the look rule is less sure than this of "him"
LB_MIN_ZOOMS = 12
FOLLOWUP = _flag("SP_FOLLOWUP", "1")                             # by day: a second close-up of an open figure the wide picture lost
FU_P = float(os.environ.get("SP_FU_P", 0.35))                    # open = a person scored at least this, not settled
FU_WAIT, FU_SLOW = int(os.environ.get("SP_FU_WAIT", 25)), int(os.environ.get("SP_FU_SLOW", 50))   # decisions after the last look: from nearer / from anywhere
FU_CLOSER = float(os.environ.get("SP_FU_CLOSER", 0.85))          # "nearer" = this share of the last look's range
FU_RANGE_M = float(os.environ.get("SP_FU_RANGE", 40.0))          # never from further than this
FU_MAX, FU_TOTAL = int(os.environ.get("SP_FU_MAX", 3)), int(os.environ.get("SP_FU_TOTAL", 12))    # per figure, per patrol
FU_LIFE_S = float(os.environ.get("SP_FU_LIFE", 45.0))            # a figure is followed up this long after its first open look
FU_MIN_LEFT = 15                                                 # close-ups kept for the rest of the patrol
FU_INSIDE_M = 0.5
FU_LB_WAIT = 5
FU_ACTIVE = _flag("SP_FU_ACTIVE", "1")                           # ... turning to the place when it is out of the picture
FU_ACT_P = float(os.environ.get("SP_FU_ACT_P", 0.45))            # only for a figure with a person score this high on file
FU_ACT_MIN_M, FU_ACT_MAX_M = float(os.environ.get("SP_FU_ACT_MIN", 12.0)), float(os.environ.get("SP_FU_ACT_FAR", 35.0))
FU_ACT_WAIT, FU_ACT_SLOW = int(os.environ.get("SP_FU_ACT_WAIT", 30)), int(os.environ.get("SP_FU_ACT_SLOW", 60))
FU_ACT_EACH, FU_ACT_TOTAL = int(os.environ.get("SP_FU_ACT_EACH", 2)), int(os.environ.get("SP_FU_ACT_TOTAL", 3))
FU_S = float(os.environ.get("SP_FU_S", 3.5))


def _beats(rival, mine):
    """Whether another's look at a reported man (rival) plainly beats this one's (mine) inside one picture."""
    return rival < BY_RIVAL_MAX and rival < mine - (BY_MARGIN if rival < BY_OWN_D else BY_MARGIN2)
QGATE = _flag("SP_QGATE", "1")                                    # by day: no report from a close-up whose box nobody is sure of ...
QG_P = float(os.environ.get("SP_QG_P", 0.8))                     # ... the close-up net scoring the man under this
QG_Q = float(os.environ.get("SP_QG_Q", 0.82))                    # ... and the refiner rating its box under this
QG_LOOKS = int(os.environ.get("SP_QG_LOOKS", 2))                 # ... for this many more close-ups of him
QG_WAIT = int(os.environ.get("SP_QG_WAIT", 20))                  # ... each this many decisions after the last
DOCK_DAY_M = 0.3                                                 # docked, the ground sensor reads 0.5 m by day, 0.1 m at night
PATROL_S = 390.0
PACE_MPS = float(os.environ.get("SP_PACE", 4.3))                 # the pace the rest of the sweep is planned at (stops for close-ups included)
PACE_SLACK_S = float(os.environ.get("SP_PACE_SLACK", 20.0))      # a stay by a reported man only with this much time in hand
SECOND_MIN_S = 15.0
TURN_GAIN = 2.0
GROUND_PCT = 30.0

# the switches
PARK = _flag("SP_PARK", "1")              # surveyed ground for placing and flying
ZPLACE = _flag("SP_ZPLACE", "1")          # place again from the close-up
LEDGER = _flag("SP_LEDGER", "1")          # identity from the ledger of reported men
FAR_DAY = _flag("SP_FAR", "1")            # by day, close-ups on confident detections far up the frame
RUNNERS = _flag("SP_RUN", "1")            # runners first, led, reported on sight inside
NIGHT_COLOUR = _flag("SP_NCOL", "1")      # at night, the colour frames searched too
PROTO = _flag("SP_PROTO", "1")            # the sighting's mean look against each man's mean look
COVIS = _flag("SP_COVIS", "1")            # men seen apart in one frame are different men
REOPEN = _flag("SP_REOPEN", "1")          # ... so a sighting put down as a man seen apart from him is looked at again
VETO_KEEP_D = float(os.environ.get("SP_VETO_D", 0.5))        # seen apart from him, yet this plainly him: him
CLOSE_LOOK_D = float(os.environ.get("SP_CLOSE_D", 0.25))     # a look this close to a man within reach: him
PARTIAL = _flag("SP_PARTIAL", "1")
PRONE = _flag("SP_PRONE", "1")             # a big "dog" in a wide frame is looked at: often a man lying flat
PRONE_SCORE, PRONE_MIN_M = 0.45, 1.3
PARTIAL_P, PARTIAL_H, PARTIAL_ASP, PARTIAL_LOOKS = 0.8, 0.45, (0.6, 1.5), 3
REOPEN_KEEP_D = float(os.environ.get("SP_REOPEN_D", 0.4))
PAIR = _flag("SP_PAIR", "1")               # two tracks put down as one man seen apart: a contest on his report look
PAIR_KEEP_D = float(os.environ.get("SP_PAIR_D", 0.4))      # ... the first to be looked at claims him only this near his looks (not the pair's own)
PAIR_MARGIN = float(os.environ.get("SP_PAIR_M", 0.05))    # ... and a rival takes him over only this much nearer
PAIR_S = float(os.environ.get("SP_PAIR_S", 60.0))          # ... and a claim stands against a rival this long (a loss too)
PAIR_MARGIN = float(os.environ.get("SP_PAIR_M", 0.1))      # ... settled only when one is this much nearer his report look   # ... and stays him if the new look is this close

PAD_M = 0.66                               # the drone's resting point on the pad above the ground under the dock

# detection and confirmation
CLASSES = ("person", "dog", "vehicle", "bird")
STRIDE = 4
DET_THRESH = 0.25
CAND_SCORE = float(os.environ.get("SP_CAND", 0.35))
FAR_CAND = float(os.environ.get("SP_FAR_CAND", 0.5))     # a detection above DAY_MIN_V needs this to earn a close-up
NCOL_CAND = float(os.environ.get("SP_NCOL_CAND", 0.5))
DAY_MIN_V = 0.33
FAR_MIN_V = float(os.environ.get("SP_FAR_V", 0.06))
DAY_GROUND_M = 10.0
DECIDE_HEIGHT_M = 15.0
GATE_M = 3.0
FENCE_SLACK_M = float(os.environ.get("SP_SLACK", 1.5))
REPORT_INSIDE_M = float(os.environ.get("SP_FENCE_IN", 1.0))
RUNNER_ZOOM_SCORE = float(os.environ.get("SP_RUN_ZOOM", 0.45))
RUNNER_INSIDE_M = float(os.environ.get("SP_RUN_IN", 0.3))
DEFER_LOOK_DECISIONS = 60
DEFER_ENTRY = _flag("SP_DEFER_ENTRY", "1")    # a man put off at the fence who is now placed inside: look again at once
DEFER_ENTRY_IN = float(os.environ.get("SP_DEFER_ENTRY_IN", 0.0))      # ... once placed this far inside
DEFER_ENTRY_WAIT = int(os.environ.get("SP_DEFER_ENTRY_WAIT", 10))     # ... this many decisions after the last look
DEFER_ENTRY_EXTRA = int(os.environ.get("SP_DEFER_ENTRY_EXTRA", 3))
DEFER_EXTRA_ZOOMS = 3
MAX_REPORTS = 20
MAX_REPORT_HAG_M = 21.5
FAR_EDGE = _flag("SP_FAR_EDGE", "1")                            # by day: from afar a man near the fence line is placed too loosely
FE_R0, FE_K = float(os.environ.get("SP_FE_R0", 20.0)), float(os.environ.get("SP_FE_K", 0.0))   # v266: no depth slope (it stopped 84 % of true looks from >= 28 m); the two-look rule stays   # depth asked: +K m per metre of range over R0
FE_RANGE_M = float(os.environ.get("SP_FE_RANGE", 28.0))         # from this far ...
FE_DEEP_M = float(os.environ.get("SP_FE_DEEP", 10.0))           # ... a man placed less deep than this needs an earlier look placing him inside
FE_PREV_IN_M = 1.0
FE_AFTER_S, FE_NEAR_M = float(os.environ.get("SP_FE_AFTER", 90.0)), float(os.environ.get("SP_FE_NEAR", 20.0))   # only this long after a watch began, this near its hole
MIN_REPORT_HAG_M = 12.0
ZOOM_SCORE = float(os.environ.get("SP_ZOOM", 0.6))
NIGHT_ZOOM_SCORE = float(os.environ.get("SP_NZOOM", 0.60))
NIGHT_NEAR_SCORE, NIGHT_NEAR_M = float(os.environ.get("SP_NNEAR", 0.45)), 35.0
FUSE_EACH, FUSE_MEAN = 0.45, (0.62, 0.55)
FUSE_APART_DECISIONS = 20
FUSE_INSIDE_M = 1.5
DOG_VETO = 0.5
REZOOM_SCORE = float(os.environ.get("SP_REZOOM", 0.30))
MAX_ZOOMS_SURE = int(os.environ.get("SP_ZSURE", 6))
REZOOM_DECISIONS = 30
RUNNER_REZOOM_DECISIONS = 8
GATHER = _flag("SP_GATHER", "1")          # close-ups of a reported man in view while he has few looks on file
GATHER_VIEWS = int(os.environ.get("SP_GVIEWS", 6))
GATHER_ZOOMS = int(os.environ.get("SP_GZOOMS", 5))
GATHER_WAIT = int(os.environ.get("SP_GWAIT", 25))
GATHER_MIN_LEFT = int(os.environ.get("SP_GLEFT", 20))
GATHER_SCORE = float(os.environ.get("SP_GSCORE", 0.6))
GATHER_KEEP = float(os.environ.get("SP_GKEEP", 1.0))   # a gathered look joins his only this near his others ...
GATHER_TRUST = _flag("SP_GTRUST", "0")   # only the reporting track's own gathered looks join his (no held tracks)
GATE_CLOSE_D = float(os.environ.get("SP_GATE_CLOSE", 0.0))   # a look this close is him even beyond his walking reach (he ran)
GATE_CLOSE_SURE = _flag("SP_GATE_SURE", "0")
# Fence watch: a man only listens for the drone once he has stepped inside the fence. A man close-up'd at the fence
# (not yet a threat) is watched from further than he can hear, facing him with the camera on him, and close-up'd
# again until he is inside: he walks in at work instead of turning back the moment he steps through.
WATCH = _flag("SP_WATCH", "1")
WATCH_BASE_M = float(os.environ.get("SP_WBASE", 34.0))    # the hearing distance planned for, before weather (20-40)
WATCH_MAX_M = float(os.environ.get("SP_WMAX", 52.0))      # never stand off further than this, through the air
WATCH_MARGIN_M = 2.0
WATCH_S = float(os.environ.get("SP_WS", 18.0))            # the longest one watch lasts
WATCH_TOTAL_S = float(os.environ.get("SP_WTOTAL", 45.0)) # and all watches together
WATCH_AFTER_S = float(os.environ.get("SP_WAFTER", 12.0))  # after a report there, waiting for a mate to come through
WATCH_NEAR_M = 9.0                                        # tracks this near the watched spot are watched too
WATCH_OUT_M = float(os.environ.get("SP_WOUT", 8.0))       # a man further outside than this is not watched
WATCH_ZOOM_DECISIONS = int(os.environ.get("SP_WZOOM", 25))
WATCH_MIN_ZOOMS = 20
WATCH_NIGHT = _flag("SP_WNIGHT", "0")
WATCH_CREW = _flag("SP_WCREW", "1")
# Linger: most identity mistakes come within a minute of a report, while the crew is still around him. After a report
# the drone stays off him, camera on him, so that the men about him are seen beside him and close-up'd, and his own
# track is kept instead of being found again later as a stranger.
LINGER = _flag("SP_LINGER", "1")
SAFE_PATH = _flag("SP_SAFE_PATH", "1")   # off-route flights keep a straight path inside the fence, and rejoin round its bends
LINGER_S = float(os.environ.get("SP_LINGER_S", 25.0))     # the longest one stay lasts
LINGER_MIN_S = float(os.environ.get("SP_LINGER_MIN", 8.0)) # ... and the shortest, when nobody unsettled is about
LINGER_MAX_S = float(os.environ.get("SP_LINGER_MAX", 45.0))# a stay renewed by more reports there, at most this long
LINGER_R_M = float(os.environ.get("SP_LINGER_R", 16.0))    # how far off him, over the ground
LINGER_NEAR_M = 15.0                                       # unsettled tracks this near him keep the drone there
LINGER_TOTAL_S = float(os.environ.get("SP_LINGER_TOTAL", 120.0))                         # a man reported while watching the hole, seconds ago, ...
WATCH_CREW_D = float(os.environ.get("SP_WCREW_D", 0.9))      # ... is not a sighting there that looks this unlike him:
WATCH_CREW_S = float(os.environ.get("SP_WCREW_S", 20.0))     # his mates come through the same hole right behind him   # at night too (far night close-ups make poor references: repeats)
WATCH_INSIDE_M = float(os.environ.get("SP_WIN", 2.5))   # placed from afar: this far inside before he is reported
WATCH_TILT = (-70.0, -10.0)
WATCH_NO_COVIS = _flag("SP_WCOVIS", "1")   # from afar and low, tracks swap between mates: no "seen apart" then
HEAR_CAP_M, EAR_M = 60.0, 1.6
WIND_STRONG_MPS = 4.3
WIND_FROM = ((0.0, 1.0), (0.7071, 0.7071), (1.0, 0.0), (0.7071, -0.7071), (0.0, -1.0), (-0.7071, -0.7071), (-1.0, 0.0), (-0.7071, 0.7071))
WIND_EST, WIND_SECTOR, WIND_GAUGE = 11, 12, 13   # ... and counts as a close look (him at once), not one for the odds
HOLD_VIEWS = _flag("SP_HOLDVIEW", "1")   # a held sighting adds its look to his (a wrong hold then makes the mate match him)
GATHER_NEAR_M = 4.0                       # ... and placed this near where he was last seen
DOCK_EXCLUDE_M = 8.5                     # thieves keep 8 m from the dock; the dock itself fools the zoom net
ZOOM_WAIT_DECISIONS = 8
CENTRE_SHARE = 0.25
RUNNER_MPS = 2.8                          # a track this fast over RUNNER_SPAN_S is a man running
RUNNER_SPAN_S = 1.4
ZOOM_LAG_S = 0.12                         # from the decision a zoom is asked on to the frame drawn
DRAW_LEAD_S = 0.09                        # the state is 60-80 ms old and a command lands 20 ms after it is sent

# identity
WALK_MPS = float(os.environ.get("SP_WALK", 2.0))
RUN_MPS = 7.0
REACH_ERR_M = float(os.environ.get("SP_REACH_ERR", 4.0))
REID_TAU = (float(os.environ.get("SP_TAU_N", 0.70)), float(os.environ.get("SP_TAU_D", 0.65)))   # (night, day)
REID_K = 8.0
# P(same man) for a confirmed sighting against a reported man in reach, fitted on v41/v42/v44 close-ups of 179
# training seeds (c40/fit_rule3.py, 1,063 pairs). The intercept is raised by 0.85 so that 0.5 here is 0.3 in the fit:
# a new man wrongly held costs about half a miss (he is often seen and judged again later), a repeat a whole false
# alarm, and on 5-fold held-out sightings that cut repeats + half the holds from 67.6 to 57.6.
# weights on (1, d, log1p(m), log1p(s), night, d * night, log1p(m) - log1p(reach), apart), d the mean look distance over the
# sighting's close-ups, m metres from where he was last seen, s seconds since
SAME_W = tuple(float(v) for v in os.environ.get("SP_SAME_W", "9.448,-5.478,-1.248,0.482,-0.169,1.204,0.728,3.985,-1.359,-0.141").split(","))
SOFT_COVIS = _flag("SP_SOFT_COVIS", "0")                   # seen apart: evidence in the rule, not a veto
GATE_SLACK_M = float(os.environ.get("SP_GSLACK", 6.0))    # beyond his reach by this much: surely not him
P_LO, P_HI = float(os.environ.get("SP_PLO", 0.35)), float(os.environ.get("SP_PHI", 0.85))   # between: look again
P_LO_NIGHT = float(os.environ.get("SP_PLO_N", 0.6))   # at night a first look under this is a new man at once
MAX_UNSURE = int(os.environ.get("SP_UNSURE", 2))
UNSURE_WAIT_DECISIONS = int(os.environ.get("SP_UNSURE_WAIT", 40))   # a second look from 20 m further on sees him anew
LEDGER_RANGE_M = float(os.environ.get("SP_LRANGE", 32.0))   # a wide sighting moves a reported man only this near
REID_KEEP = 0.5                           # a sighting this sure of a man adds its look to his
MAX_VIEWS = 8
COVIS_SCORE, COVIS_M, COVIS_GAP_PX = 0.6, 3.0, 10.0
COVIS_FRAMES = int(os.environ.get("SP_COVIS_N", 2))       # seen apart in this many frames before it counts
REID_H, REID_W = 128, 64
REID_MAP = ((-0.0129, 1.1370), (0.0381, 1.2542))          # (day, night): reid_f-scale distance = a + b * raw
# What a man wears, named by model_attr.onnx from the same close-up crop: top with colour, trousers with colour, head
# with colour, back with colour, mask, build, shoes, gloves, bolt cutters. Crew mates almost never share top, colour,
# back and head, so how unlike two outfits are (minus the sum over slots of the log chance both name the same value)
# is folded into the look distance: d_eq = c0 + c1 * d + c2 * mismatch, fitted by day and by night on held-out
# close-ups so that d_eq means the odds the joint fit gives, on the scale the same-man rule reads.
OUTFIT = _flag("SP_OUTFIT", "1")
OUTFIT_SLOTS = (35, 12, 16, 9, 4, 6, 2, 2, 2)
OUTFIT_MAP = ((-0.7632, 0.3768, 0.0833), (-0.819, 0.5267, 0.092))   # attr_g (width 64, int8), dbg/outfit_calib.py   # (day, night): (c0, c1, c2), dbg/outfit_calib.py
                                          # on crops/tr (held out): AUC day 0.966 -> 0.983, night 0.939 -> 0.955
OUTFIT_CLOSE_VETO = float(os.environ.get("SP_OUTFIT_VETO", 99.0))   # a close look this unlike in dress is no close look
LEGACY_GATE_M = 35.0                      # without the ledger: v20's position gate

THERMAL_VFOV_DEG = 2.0 * math.degrees(math.atan(math.tan(math.radians(22.5)) * 512 / math.hypot(640, 512)))
COLOUR_VFOV_DEG = 2.0 * math.degrees(math.atan(math.tan(math.radians(41.0)) * 480 / math.hypot(640, 480)))
ZOOM7_VFOV_DEG = 2.0 * math.degrees(math.atan(math.tan(math.radians(7.5)) * 480 / math.hypot(640, 480)))

POSITION, HEADING, HEIGHT, TILT, TIME_LEFT = slice(0, 2), 3, 7, 8, 9
VELOCITY = slice(4, 7)
LASER_PT, LASER_STATUS, GROUND, PHASE, FEED, FRAME_AGE = slice(15, 18), 18, 19, 23, 24, 25
LASER_NORMAL, OUT_OF_RANGE_M = 0, 60.0
DOCKED, FLYING = 0, 2
GIMBAL, THERMAL, NIGHT_MODE = 4, 5, 6
REPORT, REPORT_CLASS, REPORT_IMAGE, REPORT_BOX = 14, 15, 16, slice(17, 21)
NIGHT_VISION, ZOOM, ZOOM_LENS, ZOOM_BOX = 7, 8, 9, slice(10, 14)
ZOOM_LENS_STATE, ZOOM_AGE, ZOOMS_LEFT = 28, 29, 30
TAKE_OFF, RETURN_HOME = 21, 22
HERE = os.path.dirname(os.path.abspath(__file__))


# ------------------------------------------------------------------------------------------------ route planning

def _inside(fence, points):
    a, b = fence, np.roll(fence, -1, axis=0)
    x, y = points[:, :1], points[:, 1:]
    with np.errstate(divide="ignore", invalid="ignore"):
        cross = ((a[:, 1] > y) != (b[:, 1] > y)) & (x < a[:, 0] + (y - a[:, 1]) * (b[:, 0] - a[:, 0]) / (b[:, 1] - a[:, 1]))
    return cross.sum(axis=1) % 2 == 1


def _edge_distance(fence, points):
    a = fence
    ab = np.roll(fence, -1, axis=0) - a
    rel = points[:, None, :] - a[None, :, :]
    t = np.clip((rel * ab).sum(axis=2) / (ab * ab).sum(axis=1), 0.0, 1.0)
    return np.min(np.linalg.norm(rel - t[..., None] * ab, axis=2), axis=1)


def _clear(fence, points, margin):
    return _inside(fence, points) & (_edge_distance(fence, points) >= margin)


def _lanes(fence, heading_deg):
    h = math.radians(heading_deg)
    along, across = np.array([math.sin(h), math.cos(h)]), np.array([math.cos(h), -math.sin(h)])
    lo, hi = (fence @ along).min(), (fence @ along).max()
    t = np.arange(lo, hi + SAMPLE_M, SAMPLE_M)
    low, high = (fence @ across).min(), (fence @ across).max()
    count = max(1, math.ceil((high - low) / LANE_SPACING_M))
    waypoints = []
    for k, c in enumerate(low + (np.arange(count) + 0.5) * (high - low) / count):
        points = c * across + t[:, None] * along
        keep = np.concatenate([[False], _clear(fence, points, FENCE_INSET_M), [False]])
        starts, ends = np.flatnonzero(keep[1:] & ~keep[:-1]), np.flatnonzero(~keep[1:] & keep[:-1]) - 1
        runs = [(points[s], points[e]) for s, e in zip(starts, ends) if e > s]
        if k % 2:
            runs = [(e, s) for s, e in reversed(runs)]
        waypoints += [p for run in runs for p in run]
    return np.array(waypoints).reshape(-1, 2)


def _line_clear(fence, a, b):
    a, b = np.asarray(a, dtype=np.float64), np.asarray(b, dtype=np.float64)
    n = max(2, int(np.hypot(*(b - a)) / SAMPLE_M) + 1)
    return bool(np.all(_clear(fence, np.linspace(a, b, n), LEG_MARGIN_M)))


def _legs_clear(fence, route):
    path = np.vstack([[0.0, 0.0], route])
    return all(_line_clear(fence, a, b) for a, b in zip(path[:-1], path[1:]))


def _shortest(routes):
    return min(routes, key=lambda r: float(np.hypot(*np.diff(np.vstack([[0.0, 0.0], r]), axis=0).T).sum()),
               default=np.zeros((0, 2)))


def _inner_corners(fence):
    steps = CORNER_STEP_M * np.array([[math.cos(k * math.pi / 4), math.sin(k * math.pi / 4)] for k in range(8)])
    corners = []
    for corner in fence:
        tries = corner + steps
        tries = tries[_clear(fence, tries, LEG_MARGIN_M)]
        if len(tries):
            corners.append(tries[np.argmax(_edge_distance(fence, tries))])
    return corners


def _way_round(a, b, corners, clear):
    nodes = [a, b, *corners]
    best, came, done = {0: 0.0}, {}, set()
    while True:
        waiting = [i for i in best if i not in done]
        if not waiting:
            return None
        i = min(waiting, key=best.get)
        if i == 1:
            chain = []
            while i:
                chain.append(nodes[i])
                i = came[i]
            return chain[::-1]
        done.add(i)
        for j in range(1, len(nodes)):
            length = best[i] + float(np.hypot(*(nodes[j] - nodes[i])))
            if j not in done and length < best.get(j, math.inf) and clear(nodes[i], nodes[j]):
                best[j], came[j] = length, i


def _joined(route, corners, clear):
    path, here = [], np.zeros(2)
    for point in route:
        if not clear(here, point):
            way = _way_round(here, point, corners, clear)
            if way is None:
                return None
            path += way[:-1]
        path.append(point)
        here = point
    return np.array(path)


def plan_route(fence):
    """The shortest lane sweep over twelve headings from the dock, going round the fence's bends where it must."""
    sweeps = [route for heading in range(0, 180, 15) for lanes in [_lanes(fence, heading)]
              for route in (lanes, lanes[::-1]) if len(route)]
    best = _shortest([route for route in sweeps if _legs_clear(fence, route)])
    if len(best):
        return best
    corners, known = _inner_corners(fence), {}

    def clear(a, b):
        key = (*np.round(a, 3), *np.round(b, 3))
        if key not in known:
            known[key] = _line_clear(fence, a, b)
        return known[key]

    return _shortest([way for way in (_joined(route, corners, clear) for route in sweeps) if way is not None])


# ------------------------------------------------------------------------------------------------ ground

class Terrain:
    """Ground heights above the dock from the laser points met ahead (the fallback when the survey cannot be used)."""

    def __init__(self):
        self.pts = np.zeros((0, 3))
        self.last = 0.0

    def add(self, p):
        self.pts = np.vstack([self.pts, p[None]])[-400:]

    def at(self, xy, radius=6.0, reach=25.0, update=True):
        if not len(self.pts):
            return self.last
        d = np.hypot(*(self.pts[:, :2] - xy).T)
        guesses = []
        near = d < radius
        if near.sum() >= 2:
            guesses.append(float(np.percentile(self.pts[near, 2], GROUND_PCT)))
        around = d < reach
        if around.sum() >= 5:
            p = self.pts[around]
            w = np.exp(-d[around] / 10.0)
            A = np.column_stack([np.ones(len(p)), p[:, 0] - xy[0], p[:, 1] - xy[1]]) * w[:, None]
            coef, *_ = np.linalg.lstsq(A, p[:, 2] * w, rcond=None)
            guesses.append(float(coef[0]))
        value = min(guesses) if guesses else self.last
        if update:
            self.last = value
        return value

    def heights(self, xy):
        return np.array([self.at(q, update=False) for q in np.atleast_2d(xy)])


class Park:
    """The surveyed ground of the park (world heights on a 1 m grid), found under this seed's dock by the fence."""

    def __init__(self):
        self.H = None
        try:
            data = np.load(os.path.join(HERE, "park.npz"))
            self.H = np.asarray(data["H"], dtype=np.float64)
            self.x0, self.y0, self.res = float(data["x0"]), float(data["y0"]), float(data["res"])
            self.corners = np.asarray(data["corners"], dtype=np.float64)
        except Exception:  # noqa: BLE001 - no survey: the laser terrain places
            self.H = None
        self.reset()

    def reset(self):
        self.ok = False
        self.off = None
        self.z0 = 0.0
        self.resid = []

    def align(self, fence):
        if self.H is None or fence is None or len(fence) != len(self.corners):
            return
        off = self.corners - np.asarray(fence, dtype=np.float64)
        if float(np.max(np.abs(off - off.mean(axis=0)))) > 0.25:
            return
        self.off = off.mean(axis=0)
        self.z0 = float(self._world(self.off[None])[0]) + PAD_M
        self.ok = True

    def _world(self, pts):
        fx = (pts[:, 0] - self.x0) / self.res
        fy = (pts[:, 1] - self.y0) / self.res
        ny, nx = self.H.shape
        fx = np.clip(fx, 0.0, nx - 1.001)
        fy = np.clip(fy, 0.0, ny - 1.001)
        i, j = np.floor(fx).astype(int), np.floor(fy).astype(int)
        ax, ay = fx - i, fy - j
        H = self.H
        return ((1 - ax) * (1 - ay) * H[j, i] + ax * (1 - ay) * H[j, i + 1] + (1 - ax) * ay * H[j + 1, i]
                + ax * ay * H[j + 1, i + 1])

    def heights(self, xy):
        """Ground heights above the dock under points east and north of it."""
        return self._world(np.atleast_2d(np.asarray(xy, dtype=np.float64)) + self.off) - self.z0

    def calibrate(self, p, on_object):
        """A laser point on open ground tells how high the pad really stands."""
        if not self.ok or on_object:
            return
        r = float(self.heights(p[None, :2])[0] - p[2])
        if abs(r) < 0.4:
            self.resid.append(r)
            if len(self.resid) in (5, 15, 40):
                self.z0 += float(np.median(self.resid))
                self.resid = [x - float(np.median(self.resid)) for x in self.resid]


# ------------------------------------------------------------------------------------------------ networks

N_SMAP = _flag("SP_N_SMAP", "1")                                 # night net person scores mapped to the old net's scale
N_SMAP_PTS = ((0.25, 0.19), (0.3, 0.24), (0.375, 0.305), (0.4, 0.331), (0.45, 0.37), (0.5, 0.42), (0.55, 0.46), (0.6, 0.51), (0.65, 0.56), (0.7, 0.62), (0.75, 0.68), (0.8, 0.76), (0.9, 0.88), (1.0, 1.0))


def _smap(v, pts=N_SMAP_PTS):
    if v <= pts[0][0] or v >= pts[-1][0]:
        return v
    for (a, fa), (b, fb) in zip(pts, pts[1:]):
        if v <= b:
            return fa + (fb - fa) * (v - a) / (b - a)
    return v


class Detector:
    def __init__(self, name, smap=False):
        self.smap = smap
        self.session = None
        try:
            import onnxruntime as ort
            so = ort.SessionOptions()
            so.intra_op_num_threads = 2
            so.inter_op_num_threads = 1
            self.session = ort.InferenceSession(os.path.join(HERE, name), so, providers=["CPUExecutionProvider"])
        except Exception:  # noqa: BLE001
            self.session = None

    def __call__(self, image):
        if self.session is None:
            return []
        x = np.ascontiguousarray(np.asarray(image, dtype=np.float32).transpose(2, 0, 1)[None])
        out = self.session.run(None, {"x": x})[0][0]
        if self.smap:
            return [(c, _smap(float(sc)) if c == 0 else sc, x0, y0, x1, y1) for c, sc, x0, y0, x1, y1 in decode(out)]
        return decode(out)


REF = _flag("SP_REF", "1")                # a refinement net redraws the reported box (the judge reads the man's tight box)
REF_Q = float(os.environ.get("SP_REF_Q", 1.01))       # ... used when it rates the close-up's own box below this
REF_S = 96


def _ref_crop(img, box):
    """The square crop the refinement net reads: centred on a box, twice its long side (at least 32 px), REF_S
    square, uint8; with where it sits in the image (x0, y0, side)."""
    l, t, r, b = [float(v) for v in box]
    cx, cy = (l + r) / 2.0, (t + b) / 2.0
    side = max(2.0 * max(r - l, b - t), 32.0)
    x0, y0 = int(round(cx - side / 2.0)), int(round(cy - side / 2.0))
    s = int(round(side))
    H, W = img.shape[:2]
    canvas = np.zeros((s, s, 3), dtype=np.float32)
    ax0, ay0, ax1, ay1 = max(0, x0), max(0, y0), min(W, x0 + s), min(H, y0 + s)
    if ax1 > ax0 and ay1 > ay0:
        canvas[ay0 - y0:ay1 - y0, ax0 - x0:ax1 - x0] = img[ay0:ay1, ax0:ax1]
    import cv2
    crop = cv2.resize(canvas, (REF_S, REF_S), interpolation=cv2.INTER_AREA if s > REF_S else cv2.INTER_LINEAR)
    return (crop * 255.0).round().clip(0, 255).astype(np.uint8), (x0, y0, s)


class Refiner:
    def __init__(self, name):
        self.session = None
        try:
            import onnxruntime as ort
            so = ort.SessionOptions()
            so.intra_op_num_threads = 1
            so.inter_op_num_threads = 1
            path = os.path.join(HERE, name)
            if os.path.exists(path):
                self.session = ort.InferenceSession(path, so, providers=["CPUExecutionProvider"])
                self.refine(np.zeros((480, 640, 3), dtype=np.float32), (300.0, 200.0, 340.0, 300.0))
        except Exception:  # noqa: BLE001
            self.session = None

    def refine(self, image, box):
        """(refined box in image pixels, the net's rating of the given box), or None."""
        if self.session is None:
            return None
        try:
            crop, (x0, y0, side) = _ref_crop(image, box)
            d = np.array([[(box[0] - x0) / side, (box[1] - y0) / side, (box[2] - x0) / side, (box[3] - y0) / side]], dtype=np.float32)
            x = np.ascontiguousarray(crop.astype(np.float32).transpose(2, 0, 1)[None] / 255.0)
            out = np.asarray(self.session.run(None, {"x": x, "d": d})[0][0], dtype=np.float64)
            nb = (x0 + out[0] * side, y0 + out[1] * side, x0 + out[2] * side, y0 + out[3] * side)
            if not all(math.isfinite(v) for v in nb) or nb[2] - nb[0] < 2.0 or nb[3] - nb[1] < 2.0:
                return None
            return nb, float(out[4])
        except Exception:  # noqa: BLE001
            return None


class Embedder:
    def __init__(self, name):
        self.session = None
        try:
            import onnxruntime as ort
            so = ort.SessionOptions()
            so.intra_op_num_threads = 1
            so.inter_op_num_threads = 1
            self.session = ort.InferenceSession(os.path.join(HERE, name), so, providers=["CPUExecutionProvider"])
            self.embed(np.zeros((480, 640, 3), dtype=np.float32), (300.0, 200.0, 340.0, 300.0))
        except Exception:  # noqa: BLE001
            self.session = None

    def embed(self, image, box):
        if self.session is None:
            return None
        try:
            h, w = image.shape[:2]
            l, t, r, b = max(0, int(box[0])), max(0, int(box[1])), min(w, int(box[2])), min(h, int(box[3]))
            if r - l < 6 or b - t < 12:
                return None
            crop = (np.asarray(image[t:b, l:r], dtype=np.float32) * 255.0).round().clip(0, 255).astype(np.uint8)
            try:
                import cv2
                small = cv2.resize(crop, (REID_W, REID_H), interpolation=cv2.INTER_AREA)
            except Exception:  # noqa: BLE001
                ys = ((np.arange(REID_H) + 0.5) * (b - t) / REID_H).astype(int)
                xs = ((np.arange(REID_W) + 0.5) * (r - l) / REID_W).astype(int)
                small = crop[ys][:, xs]
            x = np.ascontiguousarray(small.astype(np.float32).transpose(2, 0, 1)[None] / 255.0)
            return np.asarray(self.session.run(None, {"x": x})[0][0], dtype=np.float32)
        except Exception:  # noqa: BLE001
            return None


def decode(out, n_cls=len(CLASSES), thresh=DET_THRESH, topk=20):
    hm = 1.0 / (1.0 + np.exp(-out[:n_cls]))
    pad = np.pad(hm, ((0, 0), (1, 1), (1, 1)))
    mx = np.max(np.stack([pad[:, dy:dy + hm.shape[1], dx:dx + hm.shape[2]] for dy in range(3) for dx in range(3)]), 0)
    cs, ys, xs = np.nonzero((hm == mx) & (hm >= thresh))
    sc = hm[cs, ys, xs]
    res = []
    for i in np.argsort(-sc)[:topk]:
        c, y, x = cs[i], ys[i], xs[i]
        bw, bh = math.exp(out[n_cls, y, x]), math.exp(out[n_cls + 1, y, x])
        ox, oy = 1 / (1 + math.exp(-out[n_cls + 2, y, x])), 1 / (1 + math.exp(-out[n_cls + 3, y, x]))
        cx, cy = (x + ox) * STRIDE, (y + oy) * STRIDE
        res.append((int(c), float(sc[i]), cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2))
    return res


def _iou(a, b):
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    s = w * h
    u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - s
    return s / u if u > 0 else 0.0


def _ios(a, b):
    """Overlap of two boxes over the smaller one's area."""
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    m = min((a[2] - a[0]) * (a[3] - a[1]), (b[2] - b[0]) * (b[3] - b[1]))
    return w * h / m if m > 0 else 0.0


def _box_gap(a, b):
    """Pixels between two boxes (0 when they overlap)."""
    dx = max(0.0, max(a[0], b[0]) - min(a[2], b[2]))
    dy = max(0.0, max(a[1], b[1]) - min(a[3], b[3]))
    return math.hypot(dx, dy)


# ------------------------------------------------------------------------------------------------ camera geometry

class Pose:
    """A camera's eye and axes (east, north, up from the dock)."""

    def __init__(self, eye, heading_deg, tilt_deg):
        h, t = math.radians(heading_deg), math.radians(tilt_deg)
        self.eye = np.asarray(eye, dtype=np.float64)
        self.fwd = np.array([math.sin(h) * math.cos(t), math.cos(h) * math.cos(t), math.sin(t)])
        self.up = np.array([-math.sin(h) * math.sin(t), -math.cos(h) * math.sin(t), math.cos(t)])
        self.right = np.cross(self.fwd, self.up)

    def ray(self, u, v, width, height, vfov_deg):
        f = (height / 2.0) / math.tan(math.radians(vfov_deg) / 2.0)
        r = self.fwd + ((u - width / 2.0) / f) * self.right - ((v - height / 2.0) / f) * self.up
        return r / np.linalg.norm(r)

    def project(self, p, width, height, vfov_deg):
        d = np.asarray(p, dtype=np.float64) - self.eye
        z = float(d @ self.fwd)
        if z <= 0.5:
            return None
        f = (height / 2.0) / math.tan(math.radians(vfov_deg) / 2.0)
        return width / 2.0 + f * float(d @ self.right) / z, height / 2.0 - f * float(d @ self.up) / z


def _ray_axes(fwd, up_hint):
    up = np.asarray(up_hint, dtype=np.float64) - float(np.dot(up_hint, fwd)) * fwd
    n = np.linalg.norm(up)
    if n < 1e-6:
        return None
    up /= n
    return up, np.cross(fwd, up)


# ------------------------------------------------------------------------------------------------ controller

class LegacyController:
    def __init__(self):
        self.detectors = (Detector("model_night.onnx"), Detector("model_day.onnx"))
        self.night_colour = Detector("model_night_colour.onnx") if NIGHT_COLOUR else None
        self.zoom_net = Detector("model_zoom.onnx")
        self.refiner = Refiner("model_ref.onnx") if REF else None
        self.reid = Embedder("model_reid.onnx")
        self.attr = Embedder("model_attr.onnx") if OUTFIT else None
        self.park = Park()
        for net, shape in ((self.detectors[0], (512, 640, 1)), (self.detectors[1], (480, 640, 3)),
                           (self.zoom_net, (480, 640, 3)), (self.night_colour, (480, 640, 3))):
            try:
                if net is not None:
                    net(np.zeros(shape, dtype=np.float32))
            except Exception:  # noqa: BLE001
                pass
        self.reset()

    def reset(self):
        self.rf_now = None
        self.day_docked = None           # known from the first observation: docked by day
        self.fence = None
        self.route = None
        self.waypoint = 0
        self.homing = False
        self.second = 0
        self.terrain = Terrain()
        self.park.reset()
        self.rects = np.zeros((0, 6))
        self.held = np.zeros(ACTION_DIM, dtype=np.float32)
        self.n = 0
        self.last_age = None
        self.frame_id = 0
        self.tracks = []
        self.men = []
        self.reports = 0
        self.day = None
        self.max_ground = 0.0
        self.report_info = []
        self.zoom_log = []
        self.report_queue = []            # reports waiting for the button: (box, log entry), all on the close-up shown
        self.report_entry = None
        self.by_now = None                # the other men in the close-up being read
        self.by_looks = None
        self.by_skipped = []
        self.main_emb = None
        self.lb = None                    # the look-back under way: dict(idx, k, n0, xy, stage, who, emb, sxy)
        self.lb_count = 0
        self.lb_log = []
        self.fu_total = 0
        self.fu_act = 0
        self.last_best = None
        self.feed_wh = (640, 480)
        self.reopen_log = []
        self.pair_log = []
        self.zooms_left = 80
        self.zoom_req = None
        self.zoom_wait = None
        self.last_zoom_age = None
        self.report_req = None
        self.last_zoom_lens = 0.0
        self.last_key = None
        self.last_action = None
        self.prev_heading = None
        self.yaw_rate = 0.0
        self.last_dep = None
        self.park_area = None
        self.watch = None
        self.watch_total = 0
        self.linger = None
        self.linger_total = 0
        self.detoured = False
        self.corners = None
        self.clear_n = -99
        self.reroutes = 0
        self.trail = []
        self.trail_n = -99
        self.watch_log = []
        self.wind_sum, self.wind_cnt, self.air_n = 0.0, 0, 0
        self.wind_est, self.wind_sector, self.gauge_max = 0.0, 0, 0.0
        self.dark = False
        self.dark_stats = []
        self.head_hist = []
        self.weave_log = []

    # -------------------------------------------------------------- main loop

    def act(self, observation):
        try:
            key = np.asarray(observation["state"]).tobytes()
        except Exception:  # noqa: BLE001
            key = None
        if key is not None and key == self.last_key and self.last_action is not None:
            return self.last_action.copy()
        try:
            action = self._act(observation)
        except Exception as exc:  # noqa: BLE001 - never crash a patrol: keep flying as before, press nothing new
            self.act_errors = getattr(self, "act_errors", 0) + 1        # counted, for the flight log
            self.act_error = repr(exc)[:200]
            action = self.held.copy() if self.held is not None else np.zeros(ACTION_DIM, dtype=np.float32)
            action[[ZOOM, REPORT, TAKE_OFF, RETURN_HOME]] = 0.0
            action = np.nan_to_num(action).astype(np.float32)
            self.held = action
        self.last_key, self.last_action = key, action.copy()
        return action

    def _act(self, observation):
        state = np.asarray(observation["state"], dtype=np.float64)
        if self.day_docked is None:
            self.day_docked = bool(int(round(state[PHASE])) == DOCKED and float(state[GROUND]) > DOCK_DAY_M
                                   and float(state[GROUND]) < 1.0)
        if self.route is None:
            self.route = self._read_route(observation.get("site_map"))
        heading = float(state[HEADING])
        if self.prev_heading is not None:
            self.yaw_rate = ((heading - self.prev_heading + 180.0) % 360.0 - 180.0) / 0.1
        self.prev_heading = heading
        action = np.zeros(ACTION_DIM, dtype=np.float32)
        action[GIMBAL] = (NIGHT_TILT_DEG if self.day is False else TILT_DEG) / 90.0
        action[NIGHT_MODE] = 1.0
        action[NIGHT_VISION] = 1.0 if self.day is False else 0.0
        self.head_hist.append((self.n, heading))
        del self.head_hist[:-15]
        if self.day is False and self.dark:
            # dark night: thermal frames, with one colour frame in DARK_RUN + 1 (none when DARK_RUN is 0)
            colour_now = DARK_RUN > 0 and (self.n // 5) % (DARK_RUN + 1) == 0
            action[THERMAL] = 0.0 if colour_now else 1.0
            if not colour_now:
                action[GIMBAL] = DARK_TTILT_DEG / 90.0
        else:
            action[THERMAL] = 0.0 if self.day else (1.0 if (self.day is None or (self.n // 5) % 2) else 0.0)
        self.n += 1
        if int(round(state[LASER_STATUS])) == LASER_NORMAL:
            p = np.asarray(state[LASER_PT], dtype=np.float64)
            self.terrain.add(p)
            self.park.calibrate(p, self._on_object(p[0], p[1]))
        phase = int(round(state[PHASE]))
        self._daylight(state, phase)
        self._wind(state, phase)
        self._look(observation, state, phase)
        self._zoom_back(observation, state)
        if phase == DOCKED:
            if not (self.day_docked and PATROL_S - float(state[TIME_LEFT]) < DAY_TAKEOFF_S):
                self._press(action, TAKE_OFF)
        elif phase == FLYING:
            self._fly(state, action)
        self._buttons(action, state)
        self.held = action
        return action

    # -------------------------------------------------------------- ground

    def _ground(self, xy):
        if PARK and self.park.ok:
            return self.park.heights(xy)
        return self.terrain.heights(xy)

    def _on_object(self, x, y):
        r = self.rects
        if not len(r):
            return False
        dx, dy = x - r[:, 0], y - r[:, 1]
        along = dx * r[:, 2] + dy * r[:, 3]
        across = dx * r[:, 3] - dy * r[:, 2]
        return bool(np.any((np.abs(along) <= r[:, 4]) & (np.abs(across) <= r[:, 5])))

    def _hit(self, eye, ray, lift=0.0, reach=160.0):
        """Where a ray from eye first meets the ground (lifted by lift), east and north; None if it never does."""
        if ray[2] > -1e-3:
            return None
        if not (PARK and self.park.ok):
            z = self.terrain.at(eye[:2], update=False) + lift
            for _ in range(3):
                k = (z - eye[2]) / ray[2]
                xy = eye[:2] + k * ray[:2]
                z = self.terrain.at(xy, update=False) + lift
            return xy
        t = np.arange(0.5, reach, 0.5)
        pts = eye[None, :] + t[:, None] * ray[None, :]
        above = pts[:, 2] - (self.park.heights(pts[:, :2]) + lift)
        below = np.flatnonzero(above <= 0.0)
        if not len(below):
            return None
        k = int(below[0])
        if k == 0:
            return pts[0, :2]
        a0, a1 = above[k - 1], above[k]
        s = a0 / (a0 - a1) if a0 != a1 else 0.0
        return pts[k - 1, :2] + s * (pts[k, :2] - pts[k - 1, :2])

    def _frame_pose(self, state):
        """The main camera's pose when the frame on screen was taken."""
        age = max(0.0, min(0.6, float(state[FRAME_AGE])))
        vel = np.asarray(state[VELOCITY], dtype=np.float64)
        eye = np.array([state[0], state[1], state[HEIGHT]], dtype=np.float64) - vel * age
        heading = float(state[HEADING]) - self.yaw_rate * age
        if self.dark and len(self.head_hist) >= 2:
            k = (self.n - 1) - age * 10.0
            hist = self.head_hist
            if k <= hist[0][0]:
                heading = hist[0][1]
            else:
                for (n0, h0), (n1, h1) in zip(hist[:-1], hist[1:]):
                    if n0 <= k <= n1:
                        dh = (h1 - h0 + 180.0) % 360.0 - 180.0
                        heading = h0 + dh * (k - n0) / max(1e-6, n1 - n0)
                        break
                else:
                    heading = hist[-1][1]
        return Pose(eye, heading, float(state[TILT]))

    # -------------------------------------------------------------- perception

    def _daylight(self, state, phase):
        if self.day is not None:
            return
        g = float(state[GROUND])
        if g < OUT_OF_RANGE_M - 1.0:
            self.max_ground = max(self.max_ground, g)
        if self.max_ground > DAY_GROUND_M:
            self.day = True
        elif phase >= FLYING or float(state[HEIGHT]) > DECIDE_HEIGHT_M:
            self.day = False

    def _hag(self, state):
        xy = np.asarray(state[POSITION], dtype=np.float64)
        return float(state[HEIGHT]) - float(self._ground(xy)[0])

    def _look(self, observation, state, phase):
        age = float(state[FRAME_AGE])
        new = self.last_age is None or age < self.last_age - 1e-6
        self.last_age = age
        if not new:
            return
        self.frame_id += 1
        if phase < 1 or self.day is None:
            return
        feed = int(round(state[FEED]))
        if (self.day is False and feed == 0 and DARK_LEVEL > 0.0 and len(self.dark_stats) < DARK_FRAMES and phase >= FLYING
                and self._hag(state) >= 10.0):
            self.dark_stats.append(float(np.mean(np.asarray(observation["rgb"])[::4, ::4])))
            if len(self.dark_stats) >= DARK_FRAMES:
                self.dark = float(np.median(self.dark_stats)) < DARK_LEVEL
        if self.day:
            if feed != 0:
                return
            image, vfov, net, cand = observation["rgb"], COLOUR_VFOV_DEG, self.detectors[1], CAND_SCORE
        elif feed == 1:
            image, vfov, net, cand = observation["thermal"], THERMAL_VFOV_DEG, self.detectors[0], CAND_SCORE
        elif self.night_colour is not None and self.night_colour.session is not None:
            image, vfov, net, cand = observation["rgb"], COLOUR_VFOV_DEG, self.night_colour, NCOL_CAND
        else:
            return
        colour = feed == 0
        height, width = image.shape[:2]
        if colour:
            self.feed_wh = (width, height)
        kept = []
        dets = net(image)
        for d in sorted(dets, key=lambda q: (q[0] != 0, -q[1])):
            prone = False
            if d[0] != 0:
                # a man lying flat is often taken for a dog: a big "dog" earns a close-up too (checked below)
                if not (PRONE and d[0] == 1 and d[1] >= max(cand, PRONE_SCORE)):
                    continue
                prone = True
            v = (d[3] + d[5]) / 2.0 / height
            far = colour and v < DAY_MIN_V
            if far and not (FAR_DAY and v >= FAR_MIN_V and d[1] >= FAR_CAND):
                continue
            if all(_iou(d[2:], k[0][2:]) < 0.2 for k in kept):
                kept.append(((0,) + tuple(d[1:]) if prone else d, far, prone))
        pose = self._frame_pose(state)
        hag = self._hag(state)
        placed = []
        fpx = (height / 2.0) / math.tan(math.radians(vfov) / 2.0)
        for d, far, prone in kept:
            ray = pose.ray((d[2] + d[4]) / 2.0, d[5], width, height, vfov)
            xy = self._hit(pose.eye, ray, lift=0.05)
            if xy is None or float(np.hypot(*(xy - pose.eye[:2]))) >= 120.0:
                continue
            if prone:
                g = float(self._ground(xy)[0])
                slant = float(np.linalg.norm(np.array([xy[0], xy[1], g]) - pose.eye))
                sin_dep = max(0.2, (pose.eye[2] - g) / max(1.0, slant))
                length = max((d[4] - d[2]) * slant / fpx, (d[5] - d[3]) * slant / fpx / sin_dep)
                if length < PRONE_MIN_M:
                    continue
            placed.append((d, far, xy, prone))
        t_now = self.n
        # every detection-track pair inside its gate, nearest first
        pairs = []
        for j, (_d, _far, xy, _prone) in enumerate(placed):
            for i, tr in enumerate(self.tracks):
                dt = (t_now - tr["last_n"]) / 10.0
                if dt > 30.0:
                    continue
                pred = tr["xy"] + tr["vel"] * min(dt, 3.0)
                dist = float(np.hypot(*(pred - xy)))
                gate = GATE_M + (6.0 if tr.get("runner") else 1.2) * min(dt, 4.0)
                if tr.get("man") is not None:
                    gate = GATE_M + (6.0 if tr.get("runner") else 0.5) * min(dt, 4.0)
                if dist < gate:
                    pairs.append((dist, j, i))
        match = {}
        for dist, j, i in sorted(pairs):
            if j not in match and i not in match.values():
                match[j] = i
        frame_tracks = []
        for j, ((c, score, l, t, r, b), far, xy, prone) in enumerate(placed):
            i = match.get(j)
            if i is None:
                self.tracks.append(dict(xy=np.array(xy, dtype=float), vel=np.zeros(2), hist=[], hits=0, score_sum=0.0,
                                        last_n=t_now, last_frame=self.frame_id, man=None, apart={}, zooms=0))
                i = len(self.tracks) - 1
            tr = self.tracks[i]
            tr["hist"].append((t_now, np.array(xy, dtype=float)))
            tr["hist"] = tr["hist"][-6:]
            self._velocity(tr)
            if tr["last_frame"] != self.frame_id or tr["hits"] == 0:
                tr["hits"] += 1
                tr["score_sum"] += score
            tr["xy"] = np.array(xy, dtype=float) if tr["hits"] <= 1 or tr.get("runner") else 0.5 * tr["xy"] + 0.5 * np.array(xy)
            tr["last_n"], tr["last_frame"] = t_now, self.frame_id
            tr["seen"] = (score, (l + r) / 2.0 / width, (t + b) / 2.0 / height)
            tr["frame"] = dict(pose=pose, width=width, height=height, vfov=vfov, box=(l, t, r, b))
            tr["far"] = far
            frame_tracks.append((i, 0.0 if prone else score, np.array(xy, dtype=float), (l, t, r, b)))
            if prone:
                tr["prone_seen"] = True
            man = tr.get("man")
            near = float(np.hypot(*(np.asarray(xy) - pose.eye[:2]))) <= LEDGER_RANGE_M
            if man is not None and score >= 0.5 and LEDGER and near:
                M = self.men[man]
                self._seen_at(M, np.array(xy, dtype=float), t_now)
                if tr.get("runner"):
                    M["runner"] = True
            need = FAR_CAND if far else cand
            if MIN_REPORT_HAG_M <= hag <= MAX_REPORT_HAG_M and score >= need and self._zoomable(tr):
                prio = (3 if tr.get("lb_go") is not None else 2 if (RUNNERS and tr.get("runner")) else 1,
                        1 if (tr.get("zooms", 0) == 0 or tr.get("unsure")) else 0, score)
                if self.zoom_req is None or prio > self.zoom_req[1]:
                    self.zoom_req = (i, prio)
            elif near and score >= GATHER_SCORE and MIN_REPORT_HAG_M <= hag <= MAX_REPORT_HAG_M and self._gatherable(tr):
                prio = (0, 0, score)
                if self.zoom_req is None or prio > self.zoom_req[1]:
                    self.zoom_req = (i, prio)
        if (FOLLOWUP and self.day and colour and self.fence is not None and MIN_REPORT_HAG_M <= hag <= MAX_REPORT_HAG_M
                and (self.zoom_req is None or self.zoom_req[1] < (1, 1, 0.0)) and self.zoom_wait is None
                and self.report_req is None and not self.report_queue and self.held[ZOOM] <= 0.5
                and self.lb is None and self.watch is None and not self.homing
                and self.zooms_left > FU_MIN_LEFT and self.reports < MAX_REPORTS and self.fu_total < FU_TOTAL):
            pick = None
            for i, tr in enumerate(self.tracks):
                if tr.get("man") is not None or tr.get("dead") or (RUNNERS and tr.get("runner")) or not tr.get("seen"):
                    continue
                lbgo = tr.get("lb_go") is not None and t_now - tr["lb_go"] < 80
                if tr.get("fu_n") is None and not lbgo:
                    continue
                since = t_now - tr.get("zoom_n", -999)
                if since < (FU_LB_WAIT if lbgo else FU_WAIT) or tr.get("fu_count", 0) >= FU_MAX:
                    continue
                if not lbgo and t_now - tr.get("fu_first", t_now) > FU_LIFE_S * 10:
                    continue
                p2 = np.asarray(tr["xy"], dtype=float)
                rng = float(np.hypot(*(p2 - pose.eye[:2])))
                if rng > FU_RANGE_M or self._inside_by(p2) < FU_INSIDE_M or float(np.hypot(*p2)) < DOCK_EXCLUDE_M:
                    continue
                last = tr.get("fu_rng")
                before, tr["fu_r"] = tr.get("fu_r"), (t_now, rng)
                away = before is not None and t_now - before[0] <= 5 and rng > before[1] + 0.05
                px = pose.project(np.array([p2[0], p2[1], float(self._ground(p2)[0]) + 0.9]), width, height, vfov)
                shown = px is not None and 0.08 * width <= px[0] <= 0.92 * width and 0.08 * height <= px[1] <= 0.92 * height
                if shown:
                    if not lbgo and since < FU_SLOW and last is not None and rng > FU_CLOSER * last:
                        continue
                else:
                    if not (FU_ACTIVE and self.fu_act < FU_ACT_TOTAL and tr.get("fu_act", 0) < FU_ACT_EACH
                            and (lbgo or tr.get("best_person", 0.0) >= FU_ACT_P)
                            and FU_ACT_MIN_M <= rng <= FU_ACT_MAX_M and self.linger is None
                            and since >= FU_ACT_WAIT and (away or since >= FU_ACT_SLOW or lbgo)):
                        continue
                    px = None
                key = (1 if lbgo else 0, 1 if shown else 0, -rng)
                if pick is None or key > pick[0]:
                    pick = (key, i, px)
            if pick is not None:
                _key, i, px = pick
                tr = self.tracks[i]
                tr["fu_count"] = tr.get("fu_count", 0) + 1
                self.fu_total += 1
                if px is None:
                    tr["fu_act"] = tr.get("fu_act", 0) + 1
                    self.fu_act += 1
                    self.lb = dict(fu=True, idx=i, k=None, n0=t_now, xy=np.array(tr["xy"], dtype=float), stage="turn")
                    self.zoom_req = None
                else:
                    tr["frame"] = dict(pose=pose, width=width, height=height, vfov=vfov,
                                       box=(px[0] - 8.0, px[1] - 16.0, px[0] + 8.0, px[1] + 16.0))
                    tr["seen"] = (tr["seen"][0], px[0] / width, px[1] / height)
                    tr["fu_go"] = "p"
                    self.zoom_req = (i, (1, 1, 0.0))
        if COVIS and not (WATCH_NO_COVIS and (self.watch is not None or float(state[TILT]) > -30.0)):
            strong = [(i, xy, box) for i, s, xy, box in frame_tracks if s >= COVIS_SCORE]
            for a in range(len(strong)):
                for b2 in range(a + 1, len(strong)):
                    ia, xa, ba = strong[a]
                    ib, xb, bb = strong[b2]
                    if float(np.hypot(*(xa - xb))) >= COVIS_M and _box_gap(ba, bb) >= COVIS_GAP_PX:
                        self.tracks[ia]["apart"][ib] = self.tracks[ia]["apart"].get(ib, 0) + 1
                        self.tracks[ib]["apart"][ia] = self.tracks[ib]["apart"].get(ia, 0) + 1
                        ta, tb = self.tracks[ia], self.tracks[ib]
                        if (REOPEN and ta.get("man") is not None and ta.get("man") == tb.get("man")
                                and ta["apart"][ib] >= COVIS_FRAMES):
                            self.reopen_log.append([round(self.n / 10.0, 1), ia, ib, ta["man"], bool(ta.get("reporter")), bool(tb.get("reporter")),
                                                    [round(float(q), 1) for q in xa], [round(float(q), 1) for q in xb]])
                            for t2 in (ta, tb):
                                if PAIR or not t2.get("reporter"):
                                    t2.setdefault("not_men", set()).add(t2["man"])
                                    t2["man"], t2["zooms"], t2["unsure"] = None, 0, 0
                                    t2.pop("looks", None)
                                    t2["reopened"] = t2.get("reopened", 0) + 1
                                    if PAIR:
                                        t2["reporter"] = False
                                        t2.setdefault("rivals", set()).update({ia, ib})
                                        for key in ("embs", "atts", "att_now"):
                                            t2.pop(key, None)

    def _velocity(self, tr):
        h = tr["hist"]
        if len(h) < 2:
            return
        n0, x0 = h[0]
        n1, x1 = h[-1]
        dt = (n1 - n0) / 10.0
        if dt < 0.9:
            return
        v = (x1 - x0) / dt
        tr["vel"] = v if dt >= 0.9 else tr["vel"]
        speed = float(np.hypot(*v))
        if dt >= RUNNER_SPAN_S and speed >= RUNNER_MPS and float(np.hypot(*(x1 - x0))) >= 4.0:
            tr["runner"] = True

    def _inside_by(self, xy):
        """How far inside the fence a point is (negative outside); a large number with no fence."""
        if self.fence is None:
            return 99.0
        d = float(_edge_distance(self.fence, xy[None])[0])
        return d if bool(_inside(self.fence, xy[None])[0]) else -d

    def _gatherable(self, tr):
        """A reported man's own track, near, worth a close-up for one more look at him."""
        man = tr.get("man")
        if not GATHER or man is None or not LEDGER or self.zoom_wait is not None or self.report_req is not None:
            return False
        M = self.men[man]
        if len(M["views"]) >= GATHER_VIEWS or tr.get("gathers", 0) >= GATHER_ZOOMS or self.zooms_left <= GATHER_MIN_LEFT:
            return False
        if self.n - tr.get("zoom_n", -999) < GATHER_WAIT:
            return False
        return True

    def _fe_on(self, xy):
        """Whether the far edge rule holds for a man placed here: a fence watch began near by not long ago (elsewhere
        the patrol reports nobody from afar at the fence line, and stays as it was)."""
        if not (FAR_EDGE and self.day and self.watch_log):
            return False
        t0, spot = self.watch_log[-1][0], self.watch_log[-1][1]     # (the watch's end time is appended later)
        return self.n / 10.0 - t0 <= FE_AFTER_S and float(np.hypot(*(np.asarray(xy, dtype=float) - np.asarray(spot, dtype=float)))) <= FE_NEAR_M

    def _zoomable(self, tr):
        runner = RUNNERS and tr.get("runner")
        watched = self._watched(tr)
        entering = DEFER_ENTRY and tr.get("deferred") and self._inside_by(tr["xy"]) > DEFER_ENTRY_IN
        cap = (MAX_ZOOMS_SURE + (DEFER_EXTRA_ZOOMS if tr.get("deferred") else 0) + (2 if runner else 0) + (6 if watched else 0)
               + (DEFER_ENTRY_EXTRA if entering else 0))
        if tr.get("man") is not None or tr.get("dead") or tr.get("zooms", 0) >= cap or self.reports >= MAX_REPORTS:
            return False
        if self.zoom_wait is not None or self.report_req is not None or self.zooms_left <= 0:
            return False
        if tr.get("lb_go") is not None and self.n - tr["lb_go"] < 80:
            return self._inside_by(tr["xy"]) >= -FENCE_SLACK_M and float(np.hypot(*tr["xy"])) >= DOCK_EXCLUDE_M
        since = self.n - tr.get("zoom_n", -999)
        if watched and since >= WATCH_ZOOM_DECISIONS and self._inside_by(tr["xy"]) >= -WATCH_OUT_M:
            return True
        if tr.get("deferred") and since < (min(DEFER_ENTRY_WAIT, RUNNER_REZOOM_DECISIONS) if entering
                                           else RUNNER_REZOOM_DECISIONS if runner else DEFER_LOOK_DECISIONS):
            return False
        if self._inside_by(tr["xy"]) < -FENCE_SLACK_M:
            return False
        if float(np.hypot(*tr["xy"])) < DOCK_EXCLUDE_M:
            return False
        if (tr.get("unsure") and since >= (QG_WAIT if tr.get("qwait_now") else UNSURE_WAIT_DECISIONS)
                and tr.get("zooms", 0) < cap + 1 + tr.get("partial", 0) + tr.get("qwait", 0)):
            return self._inside_by(tr["xy"]) >= -FENCE_SLACK_M
        if entering:
            return True
        if tr.get("zooms", 0) >= 1 and since < (RUNNER_REZOOM_DECISIONS if runner else REZOOM_DECISIONS):
            return False
        if tr.get("zooms", 0) >= 2 and tr.get("best_person", 0.0) < REZOOM_SCORE and not runner:
            return False
        return True

    # -------------------------------------------------------------- identity

    def _d(self, a, b):
        """The look distance between two unit vectors, on the scale the same-man rule was fitted on (reid_f's):
        model_reid.onnx is reid_g2 (retrained on rendered close-ups), mapped linearly by day and by night so that a
        distance means the same odds of one man (fitted on the agent's own close-ups, crops/tr)."""
        raw = float(np.sum((a - b) ** 2))
        k = 1 if self.day is False else 0
        return REID_MAP[k][0] + REID_MAP[k][1] * raw

    def _outfit(self, image, box):
        """What the man in a close-up box wears: the garment net's probabilities, one block per slot (None without it)."""
        if self.attr is None or self.attr.session is None:
            return None
        logp = self.attr.embed(image, box)
        return None if logp is None else np.exp(np.asarray(logp, dtype=np.float64))

    @staticmethod
    def _mismatch(pa, pb):
        """How unlike two outfits are: minus the sum over slots of the log chance both name the same value."""
        s, o = 0.0, 0
        for n in OUTFIT_SLOTS:
            s -= math.log(float(np.dot(pa[o:o + n], pb[o:o + n])) + 1e-4)
            o += n
        return s

    def _lose(self, i, k):
        """Track i lost the contest for man k: not him from now on, looked at afresh, and the looks it gave him dropped."""
        t = self.tracks[i]
        t.setdefault("not_men", set()).add(k)
        t.setdefault("lost", {})[k] = self.n
        t["man"], t["zooms"], t["unsure"], t["reporter"] = None, 0, 0, False
        t.pop("dead", None)
        for key in ("looks", "embs", "atts", "att_now"):
            t.pop(key, None)
        M = self.men[k]
        keep = [j for j, src in enumerate(M.get("vtrk", [])) if j == 0 or src != i]
        if len(keep) < len(M["views"]) and len(M.get("vtrk", [])) == len(M["views"]):
            M["views"] = [M["views"][j] for j in keep]
            if len(M.get("deps", [])) == len(M["vtrk"]):
                M["deps"] = [M["deps"][j] for j in keep]
            if len(M.get("vsrc", [])) == len(M["vtrk"]):
                M["vsrc"] = [M["vsrc"][j] for j in keep]
            M["vtrk"] = [M["vtrk"][j] for j in keep]

    def _with_outfit(self, d, tr, M):
        """The look distance with the outfit folded in, when both the sighting and the man have garment readings."""
        self.last_mis = None
        if not OUTFIT or not tr.get("atts") or not M.get("atts"):
            return d
        c0, c1, c2 = OUTFIT_MAP[1 if self.day is False else 0]
        self.last_mis = self._mismatch(np.mean(tr["atts"], axis=0), np.mean(M["atts"], axis=0))
        return c0 + c1 * d + c2 * self.last_mis

    def _d_trusted(self, emb, M):
        """The look distance to a man's trusted looks only: his report look and those his reporting track added."""
        vs = M.get("vsrc", [])
        if len(vs) == len(M["views"]):
            t = [self._d(emb, v) for v, sv in zip(M["views"], vs) if sv[0] in ("rep", "gr")]
            if t:
                return min(t)
        return self._d(emb, M["views"][0]) if M["views"] else 9.0

    def _seen_at(self, M, xy, n):
        """Note where and when a reported man was seen (the newest place, and a short history)."""
        M["last_xy"], M["last_n"] = np.array(xy, dtype=float), n
        hist = M.setdefault("hist", [])
        if not hist or n - hist[-1][0] >= 20:
            hist.append((n, np.array(xy, dtype=float)))
            del hist[:-12]
        else:
            hist[-1] = (n, np.array(xy, dtype=float))

    def _reach_gap(self, M, xy):
        """How far beyond his reach a place is from every place a reported man was seen (negative: in reach)."""
        gaps = []
        for n0, p0 in M.get("hist", []) + [(M["last_n"], M["last_xy"]), (M["rep_n"], M["rep_xy"])]:
            dt = max(0.0, (self.n - n0) / 10.0)
            reach = (RUN_MPS if M.get("runner") else WALK_MPS) * dt + REACH_ERR_M
            gaps.append(float(np.hypot(*(p0 - xy))) - reach)
        return min(gaps)

    def _p_same(self, d, dist, dt, night, runner, apart=0.0):
        reach = (RUN_MPS if runner else WALK_MPS) * dt + REACH_ERR_M
        f = (1.0, d, math.log1p(dist), math.log1p(dt), night, d * night, math.log1p(dist) - math.log1p(reach), apart)
        if len(SAME_W) > len(f):
            sp = dist / (dt + 3.0)                # how fast he would have had to walk: a mate rarely stays that near
            f = f + (min(sp, 3.0), max(sp - 1.0, 0.0))
        z = sum(w * v for w, v in zip(SAME_W, f))
        return 1.0 / (1.0 + math.exp(-max(-50.0, min(50.0, z))))

    def _companions(self, query):
        """Log only: for each reported man, the tracks seen apart from his own tracks (other than the query track):
        [unaccounted (no man), accounted (another man), nearest unaccounted's distance to the query, its age s]."""
        out = {}
        q = self.tracks[query]
        for k in range(len(self.men)):
            mine = [i for i, t in enumerate(self.tracks) if t.get("man") == k]
            comp = set()
            for i in mine:
                for o, cnt in self.tracks[i].get("apart", {}).items():
                    if cnt >= COVIS_FRAMES and o != query and self.tracks[o].get("man") != k:
                        comp.add(o)
            un = [o for o in comp if self.tracks[o].get("man") is None]
            near = min(((float(np.hypot(*(self.tracks[o]["xy"] - q["xy"]))), (self.n - self.tracks[o]["last_n"]) / 10.0)
                        for o in un), default=(None, None))
            out[k] = [len(un), len(comp) - len(un), None if near[0] is None else round(near[0], 1),
                      None if near[1] is None else round(near[1], 1)]
        return out

    def _near_tracks(self, tr):
        """Log only: person tracks seen in the last 60 s within 15 m of this one, by whether they belong to a man."""
        n_man, n_none = 0, 0
        for t in self.tracks:
            if t is tr or (self.n - t["last_n"]) > 600 or t.get("hits", 0) < 2:
                continue
            if float(np.hypot(*(t["xy"] - tr["xy"]))) < 15.0:
                if t.get("man") is not None:
                    n_man += 1
                else:
                    n_none += 1
        return [n_man, n_none]

    def _identity(self, tr, emb, skip=()):
        """Who a confirmed sighting is: (man index, None for a new man, or "unsure" to look again; why)."""
        self.last_cands = []
        self.last_vs = {}
        self.last_best = None
        if not self.men:
            return None, "first"
        if not LEDGER:
            for k, M in enumerate(self.men):
                if float(np.hypot(*(M["last_xy"] - tr["xy"]))) < LEGACY_GATE_M:
                    return k, "gate"
            return None, "far"
        apart_men = {self.tracks[a].get("man") for a, cnt in tr.get("apart", {}).items() if cnt >= COVIS_FRAMES} - {None}
        excluded = apart_men if not SOFT_COVIS else set()
        close = []
        reopened_from = tr.get("not_men", set())
        night = 0.0 if self.day else 1.0
        best, best_p, why = None, 0.0, "out of reach"
        looks = tr.setdefault("looks", {})
        for k, M in enumerate(self.men):
            dt = max(0.0, (self.n - M["last_n"]) / 10.0)
            dist = float(np.hypot(*(M["last_xy"] - tr["xy"])))
            dl = [self._d(emb, v) for v in M["views"]] if emb is not None and M["views"] else []
            d_all = min(dl) if dl else None
            if dl:
                vs = M.get("vsrc", [])
                j = int(np.argmin(dl))
                trusted = [q for q, sv in zip(dl, vs) if sv[0] in ("rep", "gr")]
                self.last_vs[k] = [vs[j][0] if j < len(vs) else None, vs[j][1] if j < len(vs) else None, round(dl[0], 4),
                                   round(min(trusted), 4) if trusted else None, len(dl)]
            deps = M.get("deps", [])
            ang = None
            if dl and self.last_dep is not None and len(deps) == len(dl) and all(q is not None for q in deps):
                j = int(np.argmin(dl))
                ang = (round(abs(self.last_dep - deps[j]), 1), round(min(abs(self.last_dep - q) for q in deps), 1), len(dl))
            self.last_cands.append((k, None if d_all is None else round(d_all, 4), round(dist, 2), round(dt, 1),
                                    round(float(np.hypot(*(M["rep_xy"] - tr["xy"]))), 2), round((self.n - M["rep_n"]) / 10.0, 1),
                                    bool(M.get("runner")), k in apart_men, [round(float(q), 1) for q in M["last_xy"]],
                                    round(self._reach_gap(M, tr["xy"]), 1), ang))
            if k in skip:
                continue
            if LOOKBACK and self.day:
                # looked back: he stood at his own place moments ago, out of reach of here
                if self.n - tr.get("alibi_not", {}).get(k, -10 ** 9) < LB_HOLD_S * 10:
                    continue
                al = M.get("alibi")
                if al is not None and (float(np.hypot(*(al[1] - tr["xy"])))
                                       > (RUN_MPS if M.get("runner") else WALK_MPS) * (self.n - al[0]) / 10.0 + REACH_ERR_M):
                    continue
            if self.by_looks and d_all is not None:
                # another man in this very picture looks plainly more like him: he is that one, not this one
                rival = min((lb.get(k, 9.0) for lb in self.by_looks), default=9.0)
                if _beats(rival, d_all):
                    self.by_skipped.append((k, round(float(rival), 3), round(float(d_all), 3)))
                    continue
            if PAIR and self.n - tr.get("lost", {}).get(k, -10 ** 9) < PAIR_S * 10:
                continue
            if k in excluded and not (d_all is not None and d_all < VETO_KEEP_D):
                continue
            if (WATCH_CREW and M.get("wrep") and self.n - M["rep_n"] < WATCH_CREW_S * 10
                    and d_all is not None and d_all >= WATCH_CREW_D):
                continue
            if k in reopened_from and PAIR:
                # two tracks put down as him were seen apart: at most one is him. Each keeps him on the old test (a
                # plain look); when both do, the one plainly nearer his report look (his own, never a mate's that crept
                # into his looks) keeps him and the other is not him; too close to call, both keep him (as before).
                d0 = self._d(emb, M["views"][0]) if emb is not None and M["views"] else None
                me = next(i for i, t in enumerate(self.tracks) if t is tr)
                claim = M.get("claim")
                live = (claim is not None and claim[0] != me and self.tracks[claim[0]].get("man") == k
                        and self.n - claim[2] < PAIR_S * 10 and claim[1] is not None and d0 is not None)
                if live and d0 < claim[1] - PAIR_MARGIN:
                    self._lose(claim[0], k)
                    M["claim"] = (me, d0, self.n)
                    self.pair_log.append([round(self.n / 10.0, 1), me, k, round(d0, 3), "won", claim[0]])
                    return k, "reopen look"
                if live and d0 > claim[1] + PAIR_MARGIN:
                    tr.setdefault("lost", {})[k] = self.n
                    self.pair_log.append([round(self.n / 10.0, 1), me, k, round(d0, 3), "lost", claim[0]])
                    continue
                if d_all is not None and d_all < REOPEN_KEEP_D:
                    if not live:
                        M["claim"] = (me, d0, self.n)
                    self.pair_log.append([round(self.n / 10.0, 1), me, k, None if d0 is None else round(d0, 3), "kept", live])
                    return k, "reopen look"
                continue
            if k in reopened_from:
                # seen apart from a track put down as him: him only if the look says so plainly
                if d_all is not None and d_all < REOPEN_KEEP_D:
                    return k, "reopen look"
                continue
            gated = self._reach_gap(M, tr["xy"]) > GATE_SLACK_M
            if gated and not (d_all is not None and d_all < GATE_CLOSE_D):
                continue
            if d_all is None:
                return k, "no look"
            if ((d_all < CLOSE_LOOK_D and (self.day is not True or self._d_trusted(emb, M) < CLOSE_TRUST_D))
                    or (gated and GATE_CLOSE_SURE)):
                now = tr.get("att_now")
                if not (OUTFIT and now is not None and M.get("atts")
                        and self._mismatch(now, np.mean(M["atts"], axis=0)) > OUTFIT_CLOSE_VETO):
                    close.append((d_all, k))
            if PROTO and tr.get("embs"):
                q = np.mean(tr["embs"], axis=0)
                q = q / max(1e-6, float(np.linalg.norm(q)))
                proto = np.mean(M["views"], axis=0)
                proto = proto / max(1e-6, float(np.linalg.norm(proto)))
                d_look = self._d(q, proto)
                d = self._with_outfit(d_look, tr, M)
            else:
                looks.setdefault(k, []).append(d_all)
                d = d_look = float(np.mean(looks[k]))
                self.last_mis = None
            p = self._p_same(d, dist, dt, night, bool(M.get("runner")), float(k in apart_men))
            if self.last_cands and self.last_cands[-1][0] == k:
                self.last_cands[-1] = self.last_cands[-1] + (round(d, 4), round(p, 4), round(d_look, 4),
                                                             None if self.last_mis is None else round(self.last_mis, 2))
            why = "look"
            if p > best_p:
                best, best_p = k, p
        self.last_best = best
        if close:
            # this very look plainly matches a man within reach: him, whatever the means and the co-visibility say
            self.last_p = 1.0
            return min(close)[1], "close look"
        if best is None:
            return None, why
        self.last_p = best_p
        lo = P_LO_NIGHT if self.day is False else P_LO
        if lo < best_p < P_HI and tr.get("unsure", 0) < MAX_UNSURE:
            return "unsure", "unsure"
        return (best if best_p > max(0.5, lo) else None), why

    # -------------------------------------------------------------- close-ups

    def _zoom_back(self, observation, state):
        self.zooms_left = int(round(state[ZOOMS_LEFT]))
        age = float(state[ZOOM_AGE])
        lens = float(state[ZOOM_LENS_STATE])
        new = (self.last_zoom_age is not None and age < self.last_zoom_age - 1e-6) or (lens > 0.5 and self.last_zoom_lens <= 0.5)
        self.last_zoom_age, self.last_zoom_lens = age, lens
        if self.zoom_wait is None:
            return
        idx, asked, aim = self.zoom_wait
        if not new:
            if self.n - asked > ZOOM_WAIT_DECISIONS:
                self.zoom_wait = None
                if idx == -1 and self.lb is not None:
                    self._lb_close(None, None, "no picture")
                elif self.lb is not None and self.lb.get("fu"):
                    self.lb = None
            return
        self.zoom_wait = None
        if idx != -1 and self.lb is not None and self.lb.get("fu"):
            self.lb = None                               # the follow-up's picture is here: fly on
        if idx == -1:
            try:
                self._lb_back(observation["zoom"], aim)
            except Exception as exc:  # noqa: BLE001
                if self.lb is not None:
                    self._lb_close(None, None, "error " + str(exc)[:80])
            return
        image = observation["zoom"]
        height, width = image.shape[:2]
        dets = self.zoom_net(image)
        near = [d for d in dets if math.hypot((d[2] + d[4]) / 2 - width / 2, (d[3] + d[5]) / 2 - height / 2)
                < CENTRE_SHARE * width]
        tr = self.tracks[idx]
        tr.pop("lb_go", None)
        best = max(near, key=lambda d: d[1]) if near else None
        person = max((d for d in near if d[0] == 0), key=lambda d: d[1], default=None)
        p = person[1] if person is not None else 0.0
        dog = max((d[1] for d in near if d[0] == 1), default=0.0)
        self.by_now, self.main_emb = None, None
        if BYSTAND and self.day and aim is not None and self.reid.session is not None and len(dets) > 1:
            try:
                self.by_now = self._by_find(image, dets, person, aim, tr, width, height)
            except Exception:  # noqa: BLE001
                self.by_now = None
        info = dict(day=self.day, wide=round(tr["seen"][0], 3), zoom=round(best[1], 3) if best else 0.0,
                    box=None if person is None else [round(float(q), 1) for q in person[2:]],
                    cls=int(best[0]) if best else -1, xy=[round(float(q), 1) for q in tr["xy"]],
                    zooms=tr.get("zooms", 0), p=round(p, 3), dog=round(dog, 3), track=idx,
                    runner=bool(tr.get("runner")), far=bool(tr.get("far")))
        if self.watch is not None:
            info["w"] = 1
        if self.linger is not None:
            info["lg"] = 1
        history = tr.setdefault("zoom_hist", [])
        history.append((self.n, p, dog))
        tr["best_person"] = max(tr.get("best_person", 0.0), p)
        tr["zoom_n"] = self.n
        if person is not None and ZPLACE and aim is not None:
            xy = self._zoom_place(aim, person, width, height)
            if xy is not None and float(np.hypot(*(xy - tr["xy"]))) < 40.0:
                tr["xy"] = xy
                info["zxy"] = [round(float(q), 1) for q in xy]
        thr = ZOOM_SCORE if self.day else NIGHT_ZOOM_SCORE
        if self.day is False and aim is not None and float(np.hypot(*(np.asarray(tr["xy"]) - np.asarray(aim[0][:2])))) < NIGHT_NEAR_M:
            # a near man at night is lit well by the infrared beam: a lower score is still him (535 recorded patrols:
            # 9 men never reported had a near close-up at 0.45-0.6, against 3 boxes on something else)
            thr = min(thr, NIGHT_NEAR_SCORE)
        if RUNNERS and tr.get("runner"):
            thr = min(thr, RUNNER_ZOOM_SCORE)     # a man running out: a running figure scores lower, and he will not be back
        ok = person is not None and best is not None and best[0] == 0 and p >= thr
        if not ok and person is not None and p >= FUSE_EACH and best[0] == 0 and self.fence is not None:
            deep = self._inside_by(tr["xy"]) >= FUSE_INSIDE_M
            earlier = [h for h in history[:-1] if self.n - h[0] >= FUSE_APART_DECISIONS and h[1] >= FUSE_EACH]
            clean = all(h[2] < DOG_VETO for h in history)
            if deep and clean and float(np.hypot(*tr["xy"])) >= DOCK_EXCLUDE_M and earlier:
                mean = 0.5 * (p + max(h[1] for h in earlier))
                if mean >= FUSE_MEAN[int(bool(self.day))]:
                    ok = True
                    info["fused"] = round(mean, 3)
        gathering = bool(tr.get("gather_wait"))
        tr["gather_wait"] = False
        if gathering:
            tr["gathers"] = tr.get("gathers", 0) + 1
        dep = None
        if aim is not None:
            g = float(self._ground(tr["xy"])[0])
            dep = math.degrees(math.atan2(float(aim[0][2]) - g, max(0.5, float(np.hypot(*(np.asarray(tr["xy"]) - aim[0][:2]))))))
            info["dep"] = round(dep, 1)
        self.last_dep = dep
        if BYSTAND and BY_UNLABEL and self.day and ok and tr.get("man") is not None and self.by_now and self.reid.session is not None:
            emb0 = self.reid.embed(image, person[2:])
            M0 = self.men[tr["man"]]
            if emb0 is not None and M0["views"]:
                d0 = min(self._d(emb0, v) for v in M0["views"])
                rival = min((b["looks"].get(tr["man"], 9.0) for b in self.by_now), default=9.0)
                if _beats(rival, d0):
                    info["by_unlabel"] = [tr["man"], round(float(d0), 3), round(float(rival), 3)]
                    tr["man"], tr["reporter"], tr["unsure"] = None, False, 0
                    for key in ("looks", "embs", "atts", "att_now"):
                        tr.pop(key, None)
                    gathering = False
        if ok and tr.get("man") is not None and GATHER and gathering:
            info["gman"] = tr["man"]
            M = self.men[tr["man"]]
            emb = self.reid.embed(image, person[2:]) if self.reid.session is not None else None
            if emb is not None and M["views"]:
                d = min(self._d(emb, v) for v in M["views"])
                info["gather_d"] = round(d, 3)
                other = 9.0
                if GATHER_OWN and self.day:
                    other = min((min(self._d(emb, v) for v in M2["views"]) for k2, M2 in enumerate(self.men)
                                 if k2 != tr["man"] and M2["views"]), default=9.0)
                    info["gather_o"] = round(float(other), 3)
                if ((self._d_trusted(emb, M) < GATHER_KEEP_DAY if self.day else d < GATHER_KEEP)
                        and (other >= d or not (GATHER_OWN and self.day))
                        and len(M["views"]) < MAX_VIEWS and (tr.get("reporter") or not GATHER_TRUST)
                        and float(np.hypot(*(np.asarray(tr["xy"]) - M["last_xy"]))) < GATHER_NEAR_M):
                    info["gadd"] = True
                    M["views"].append(emb)
                    M.setdefault("vsrc", []).append(("gr" if tr.get("reporter") else "gh", len(self.zoom_log)))
                    M.setdefault("vtrk", []).append(idx)
                    M.setdefault("deps", []).append(dep)
                    att = self._outfit(image, person[2:])
                    if att is not None:
                        M.setdefault("atts", []).append(att)
                    self._seen_at(M, np.array(tr["xy"], dtype=float), self.n)
            info["gather"] = True
        elif ok and tr.get("man") is None:
            emb = self.reid.embed(image, person[2:]) if self.reid.session is not None else None
            if emb is not None:
                tr.setdefault("embs", []).append(emb)
                del tr["embs"][:-4]
            att = self._outfit(image, person[2:])
            tr["att_now"] = att
            if att is not None:
                tr.setdefault("atts", []).append(att)
                del tr["atts"][:-4]
            self.last_p = None
            self.by_looks = [b["looks"] for b in self.by_now] if self.by_now else None
            self.by_skipped = []
            who, why = self._identity(tr, emb)
            self.by_looks = None
            self.main_emb = emb
            if LOOKBACK and self.day and emb is not None:
                lb_k = self._lb_want(tr, who, why, state)
                if lb_k is not None:
                    info["lb"] = [lb_k, who, None if self.last_p is None else round(self.last_p, 3)]
                    self.lb = dict(idx=idx, k=lb_k, n0=self.n, xy=np.array(self.men[lb_k]["last_xy"], dtype=float), stage="turn",
                                   who=who, emb=emb, sxy=np.array(tr["xy"], dtype=float), zi=len(self.zoom_log))
                    self.lb_count += 1
                    tr.setdefault("lb_done", set()).add(lb_k)
                    who, why = "pending", "look back"
            if self.by_skipped:
                info["by_skip"] = self.by_skipped
            info["who"], info["why"] = who, why
            info["cands"] = self.last_cands
            info["vs"] = self.last_vs
            info["trk"] = [[i, [round(float(q), 1) for q in t["xy"]], t.get("man"), bool(t.get("reporter")),
                            tr.get("apart", {}).get(i, 0), sorted(t.get("not_men", set())), t.get("zooms", 0),
                            round((self.n - t["last_n"]) / 10.0, 1), round(float(t["seen"][0]), 2)]
                           for i, t in enumerate(self.tracks) if self.n - t["last_n"] <= 20 and i != idx]
            info["p_same"] = None if self.last_p is None else round(self.last_p, 3)
            info["comp"] = self._companions(idx)
            info["ntr"] = self._near_tracks(tr)
            runner = RUNNERS and tr.get("runner")
            inside = self._inside_by(tr["xy"])
            need_in = (WATCH_INSIDE_M if (self._watched(tr) and tr.get("deferred", 0) < 3)
                       else REPORT_INSIDE_M if self._watched(tr) else RUNNER_INSIDE_M if runner else REPORT_INSIDE_M)
            if aim is not None and not runner and self._fe_on(tr["xy"]):
                far_m = float(np.hypot(*(np.asarray(tr["xy"], dtype=float) - np.asarray(aim[0][:2]))))
                before = tr.get("fe_prev")
                tr["fe_prev"] = (self.n, float(inside))
                info["far_m"], info["in_by"] = round(far_m, 1), round(float(inside), 1)
                if far_m > FE_R0:
                    need_in = max(need_in, REPORT_INSIDE_M + FE_K * (far_m - FE_R0))
                    if (far_m >= FE_RANGE_M and need_in <= inside < FE_DEEP_M and who is None
                            and not (before is not None and 8 <= self.n - before[0] <= 80 and before[1] >= FE_PREV_IN_M)):
                        need_in = inside + 1.0            # one look from afar is not enough at the fence line
                        info["fe_wait"] = True
            if who == "pending":
                info["pending"] = True
            elif who == "unsure":
                tr["unsure"] = tr.get("unsure", 0) + 1
                info["unsure"] = True
            elif who is not None:
                tr["man"] = who
                M = self.men[who]
                self._seen_at(M, np.array(tr["xy"], dtype=float), self.n)
                if emb is not None and M["views"]:
                    d = min(self._d(emb, v) for v in M["views"])
                    info["d"] = round(d, 3)
                    if (HOLD_VIEWS and d < REID_KEEP and len(M["views"]) < MAX_VIEWS
                            and (self.day is not True or self._d_trusted(emb, M) < GATHER_KEEP_DAY)):
                        M["views"].append(emb)
                        M.setdefault("vsrc", []).append(("hold", len(self.zoom_log)))
                        M.setdefault("vtrk", []).append(idx)
                        M.setdefault("deps", []).append(self.last_dep)
                        if tr.get("att_now") is not None:
                            M.setdefault("atts", []).append(tr["att_now"])
            elif inside < need_in:
                tr["deferred"] = tr.get("deferred", 0) + 1
                info["deferred"] = True
                if (WATCH and (WATCH_NIGHT or self.day) and not runner and inside > -WATCH_OUT_M and self.watch is None and not self.homing
                        and self.watch_total < WATCH_TOTAL_S * 10 and self.zooms_left > WATCH_MIN_ZOOMS
                        and self.reports < MAX_REPORTS):
                    self.watch = dict(idx=idx, xy=np.array(tr["xy"], dtype=float), n0=self.n, rep_n=None)
                    self.watch_log.append([round(self.n / 10.0, 1), [round(float(q), 1) for q in tr["xy"]]])
                    info["watch"] = True
            elif PARTIAL and not runner and tr.get("partial", 0) < PARTIAL_LOOKS and self._partial(person, aim, tr, p):
                # only his head and shoulders show (a panel table hides the rest, or his legs show below it): a box
                # on them misses the body the judge reads; look again from where the drone is next
                tr["partial"] = tr.get("partial", 0) + 1
                tr["unsure"] = max(tr.get("unsure", 0), 1)
                info["partial"] = True
            elif self._qwait(image, person, tr, info, runner, p):
                pass
            else:
                _c, _s, l, t, r, b = person
                rf = self.rf_now
                if rf is None and self.refiner is not None and self.refiner.session is not None:
                    rf = self.refiner.refine(image, (l, t, r, b))
                if rf is not None:
                    nb, q = rf
                    info["ref"] = [[round(float(v), 1) for v in nb], round(q, 3)]
                    if q < REF_Q:
                        l, t = max(0.0, nb[0]), max(0.0, nb[1])
                        r, b = min(float(width), nb[2]), min(float(height), nb[3])
                        info["refined"] = True
                self.men.append(dict(views=[emb] if emb is not None else [], deps=[self.last_dep] if emb is not None else [],
                                     last_xy=np.array(tr["xy"], dtype=float),
                                     last_n=self.n, rep_xy=np.array(tr["xy"], dtype=float), rep_n=self.n,
                                     runner=bool(tr.get("runner")), hist=[(self.n, np.array(tr["xy"], dtype=float))],
                                     atts=list(tr.get("atts", [])), wrep=self.watch is not None,
                                     vsrc=[("rep", len(self.zoom_log))] if emb is not None else [],
                                     vtrk=[idx] if emb is not None else []))
                tr["man"] = len(self.men) - 1
                tr["reporter"] = True
                self.report_req = (idx, (l / width, t / height, r / width, b / height))
                if LINGER and self.watch is None and not self.homing and self.linger_total < LINGER_TOTAL_S * 10:
                    k = len(self.men) - 1
                    if self.linger is None:
                        self.linger = dict(k=k, n0=self.n, start=self.n)
                    elif self.n - self.linger["start"] < LINGER_MAX_S * 10:
                        self.linger.update(k=k, n0=self.n)
                    info["linger"] = True
                info["report"] = True
        elif not ok and best is not None and best[0] != 0 and best[1] >= ZOOM_SCORE:
            tr["dead"] = True
        if FOLLOWUP and self.day:
            kind = tr.pop("fu_go", None)
            if kind is not None:
                info["fu"] = [tr.get("fu_count", 0), kind]
            if (tr.get("man") is None and not tr.get("dead") and person is not None and best is not None and best[0] == 0
                    and p >= FU_P and dog < DOG_VETO and not (RUNNERS and tr.get("runner"))
                    and not info.get("deferred") and not info.get("report") and not info.get("pending")
                    and self.fence is not None and self._inside_by(tr["xy"]) >= FU_INSIDE_M
                    and float(np.hypot(*tr["xy"])) >= DOCK_EXCLUDE_M):
                tr["fu_n"] = self.n
                tr.setdefault("fu_first", self.n)
                tr["fu_rng"] = None if aim is None else float(np.hypot(*(np.asarray(tr["xy"], dtype=float) - np.asarray(aim[0][:2]))))
                info["open"] = True
            else:
                tr.pop("fu_n", None)
        info["zi"] = len(self.zoom_log)
        self.zoom_log.append(info)
        if self.by_now:
            try:
                self._bystanders(image, person, aim, idx, info, ok, width, height)
            except Exception as exc:  # noqa: BLE001
                info["by_error"] = str(exc)[:200]
        self.by_now = None

    def _by_find(self, image, dets, person, aim, tr, width, height):
        """By day: the other men in a close-up, each with his place, his look, and how near that look is to every
        reported man within his reach."""
        out = []
        for d in sorted((d for d in dets if d[0] == 0 and d is not person and d[1] >= ZOOM_SCORE), key=lambda d: -d[1]):
            box = tuple(float(v) for v in d[2:])
            if box[3] - box[1] < BY_MIN_H_PX or box[2] - box[0] < 8.0:
                continue
            if any(_ios(box, o) > BY_SAME_IOS for o in ([person[2:]] if person is not None else []) + [b["box"] for b in out]):
                continue
            if any(o[0] != 0 and o[1] >= d[1] and _ios(box, o[2:]) > 0.5 for o in dets):
                continue                                  # the net sees a dog there at least as surely
            xy = self._zoom_place(aim, d, width, height)
            if xy is None or float(np.hypot(*(xy - np.asarray(tr["xy"], dtype=float)))) > BY_RANGE_M:
                continue
            emb = self.reid.embed(image, box)
            if emb is None:
                continue
            looks = {}
            for k, M in enumerate(self.men):
                if M["views"] and self._reach_gap(M, xy) <= GATE_SLACK_M:
                    looks[k] = min(self._d(emb, v) for v in M["views"])
            whole = (box[0] >= BY_EDGE_PX and box[1] >= BY_EDGE_PX and box[2] <= width - BY_EDGE_PX
                     and box[3] <= height - BY_EDGE_PX)
            out.append(dict(det=d, box=box, xy=np.array(xy, dtype=float), emb=emb, looks=looks, whole=whole))
            if len(out) >= BY_MAX:
                break
        return out

    def _bystanders(self, image, person, aim, idx, info, ok, width, height):
        """By day: settle the other men in a close-up. A reported man goes to whoever in the picture has the plainly
        better look at him; a whole, surely scored bystander with no reported man left to be is reported on this picture."""
        tr = self.tracks[idx]
        strong = {}                      # reported man -> the look distance of the one in this picture who claims him
        if info.get("report") and tr.get("man") is not None:
            strong[tr["man"]] = 0.0      # the man this close-up was aimed at was reported from it just now
            self.report_entry = info
        elif ok and person is not None:
            emb = self.main_emb if self.main_emb is not None else self.reid.embed(image, person[2:])
            held = info.get("who") if isinstance(info.get("who"), int) else info.get("gman")
            if emb is not None:
                for k, M in enumerate(self.men):
                    if M["views"]:
                        dk = min(self._d(emb, v) for v in M["views"])
                        if dk < BY_OWN_D or k == held:
                            strong[k] = dk
        for b in sorted(self.by_now, key=lambda b: min(b["looks"].values(), default=9.0)):
            skip = {k for k, dk in strong.items() if dk == 0.0 or _beats(dk, b["looks"].get(k, 9.0))}
            for o in self.by_now:
                if o is not b:
                    skip |= {k for k, dk in o["looks"].items() if _beats(dk, b["looks"].get(k, 9.0))}
            d = b["det"]
            att = None
            ptr = dict(xy=b["xy"], embs=[b["emb"]], att_now=None, atts=[], apart={}, unsure=MAX_UNSURE)
            self.last_p = None
            who, why = self._identity(ptr, b["emb"], skip=skip)
            ps = self.last_p
            inside = self._inside_by(b["xy"])
            by_need = REPORT_INSIDE_M
            if aim is not None and self._fe_on(b["xy"]):
                far_b = float(np.hypot(*(np.asarray(b["xy"], dtype=float) - np.asarray(aim[0][:2]))))
                if far_b > FE_R0:
                    by_need = REPORT_INSIDE_M + FE_K * (far_b - FE_R0)
                if far_b >= FE_RANGE_M and inside < FE_DEEP_M:
                    by_need = 1e9                         # at the fence line from afar: he gets looks of his own
            e = dict(by=1, main=info.get("zi"), box=[round(float(v), 1) for v in b["box"]], p=round(float(d[1]), 3), cls=0,
                     xy=[round(float(q), 1) for q in b["xy"]], who=who, why=why, p_same=None if ps is None else round(float(ps), 3),
                     cands=self.last_cands, skip=sorted(skip), whole=bool(b["whole"]), track=-1, zooms=0, runner=False,
                     looks={str(k): round(float(v), 3) for k, v in b["looks"].items()}, inside_by=round(float(inside), 1))
            rf = None
            if isinstance(who, int):
                if why == "close look" or (ps is not None and ps >= P_HI):
                    self._seen_at(self.men[who], b["xy"], self.n)
                    if b["looks"].get(who, 9.0) < BY_OWN_D:
                        strong[who] = min(strong.get(who, 9.0), b["looks"][who])
            elif (who is None and BY_REPORT and (why in ("first", "out of reach") or (ps is not None and ps < BY_NEW_P))
                    and b["whole"] and d[1] >= BY_P and inside >= by_need
                    and float(np.hypot(*b["xy"])) >= DOCK_EXCLUDE_M
                    and not (PARTIAL and self._partial(d, aim, ptr, d[1]))
                    and self.reports + len(self.report_queue) + (1 if self.report_req is not None else 0) < MAX_REPORTS):
                if self.refiner is not None and self.refiner.session is not None:
                    rf = self.refiner.refine(image, b["box"])
                    if rf is not None:
                        e["ref"] = [[round(float(v), 1) for v in rf[0]], round(float(rf[1]), 3)]
                att = self._outfit(image, b["box"])
                l, t, r, bb = b["box"]
                if rf is not None and rf[1] < REF_Q:
                    nb = rf[0]
                    l, t = max(0.0, nb[0]), max(0.0, nb[1])
                    r, bb = min(float(width), nb[2]), min(float(height), nb[3])
                    e["refined"] = True
                self.men.append(dict(views=[b["emb"]], deps=[self.last_dep], last_xy=np.array(b["xy"], dtype=float),
                                     last_n=self.n, rep_xy=np.array(b["xy"], dtype=float), rep_n=self.n, runner=False,
                                     hist=[(self.n, np.array(b["xy"], dtype=float))], atts=[att] if att is not None else [],
                                     wrep=self.watch is not None, vsrc=[("rep", len(self.zoom_log))], vtrk=[-1]))
                k = len(self.men) - 1
                strong[k] = 0.0
                self.report_queue.append(((l / width, t / height, r / width, bb / height), e))
                e["report"] = True
                if LINGER and self.watch is None and not self.homing and self.linger_total < LINGER_TOTAL_S * 10:
                    if self.linger is None:
                        self.linger = dict(k=k, n0=self.n, start=self.n)
                    elif self.n - self.linger["start"] < LINGER_MAX_S * 10:
                        self.linger.update(k=k, n0=self.n)
            e["zi"] = len(self.zoom_log)
            self.zoom_log.append(e)

    def _qwait(self, image, person, tr, info, runner, p):
        """By day: whether this report waits for another close-up, the box being one nobody is sure of."""
        self.rf_now = None
        tr["qwait_now"] = False
        if not (QGATE and self.day and not runner and self.refiner is not None and self.refiner.session is not None):
            return False
        self.rf_now = self.refiner.refine(image, tuple(person[2:]))
        if self.rf_now is None or p >= QG_P or self.rf_now[1] >= QG_Q:
            return False
        if tr.get("qwait", 0) >= QG_LOOKS or self.homing or self.zooms_left <= 10 or self._watched(tr):
            return False
        tr["qwait"] = tr.get("qwait", 0) + 1
        tr["qwait_now"] = True
        tr["unsure"] = max(tr.get("unsure", 0), 1)
        info["qwait"] = [round(float(p), 3), round(float(self.rf_now[1]), 3)]
        return True

    def _partial(self, person, aim, tr, p):
        """Whether a close-up's person box looks like a man only partly seen: a squarish box much shorter than a
        standing man at that range, not scored surely."""
        if p >= PARTIAL_P or aim is None:
            return False
        l, t, r, b = person[2:]
        h, w = b - t, max(1.0, r - l)
        g = float(self._ground(tr["xy"])[0])
        slant = float(np.linalg.norm(np.array([tr["xy"][0], tr["xy"][1], g + 0.9]) - np.asarray(aim[0])))
        f = 240.0 / math.tan(math.radians(ZOOM7_VFOV_DEG) / 2.0)
        expected = f * 1.75 / max(5.0, slant)
        return h < PARTIAL_H * expected and PARTIAL_ASP[0] < h / w < PARTIAL_ASP[1]

    def _zoom_place(self, aim, person, width, height):
        """Where the man in a 7x close-up stands: the ray through his feet, from the close-up's own axis."""
        eye, fwd, up_hint = aim
        axes = _ray_axes(fwd, up_hint)
        if axes is None:
            return None
        up, right = axes
        f = (height / 2.0) / math.tan(math.radians(ZOOM7_VFOV_DEG) / 2.0)
        u, v = (person[2] + person[4]) / 2.0, person[5]
        ray = fwd + ((u - width / 2.0) / f) * right - ((v - height / 2.0) / f) * up
        ray = ray / np.linalg.norm(ray)
        return self._hit(eye, ray, lift=0.05)

    def _buttons(self, action, state):
        if self.report_req is None and self.report_queue:
            box, self.report_entry = self.report_queue.pop(0)     # the next man of the close-up still shown
            self.report_req = (-1, box)
        if self.report_req is not None:
            if self.held[REPORT] > 0.5:
                return
            idx, (l, t, r, b) = self.report_req
            self.report_req = None
            l, t, r, b = max(0.0, l), max(0.0, t), min(1.0, r), min(1.0, b)
            action[REPORT] = 1.0
            action[REPORT_CLASS] = 0.0
            action[REPORT_IMAGE] = 1.0
            action[REPORT_BOX] = ((l + r) / 2.0, (t + b) / 2.0, r - l, b - t)
            self.reports += 1
            self.report_info.append(self.report_entry if self.report_entry is not None else self.zoom_log[-1])
            self.report_entry = None
            return
        if self.lb is not None and self.lb["stage"] in ("turn", "wait"):
            self.zoom_req = None                         # no other close-up while looking back
            g = self.lb
            if g["stage"] == "wait" or self.zoom_wait is not None or self.held[ZOOM] > 0.5 or abs(self.yaw_rate) > 50.0:
                return
            w, h = self.feed_wh
            pose = self._frame_pose(state)
            z = float(self._ground(g["xy"])[0]) + 0.9
            px = pose.project(np.array([g["xy"][0], g["xy"][1], z]), w, h, COLOUR_VFOV_DEG)
            if px is None or not (0.12 * w <= px[0] <= 0.88 * w and 0.08 * h <= px[1] <= 0.92 * h):
                return
            ray = pose.ray(px[0], px[1], w, h, COLOUR_VFOV_DEG)
            spot = self._hit(pose.eye, ray, lift=0.9)
            if spot is not None:
                target = np.array([spot[0], spot[1], float(self._ground(spot)[0]) + 0.9])
            else:
                target = pose.eye + 50.0 * ray
            eye = (np.array([state[0], state[1], state[HEIGHT]], dtype=np.float64)
                   + np.asarray(state[VELOCITY], dtype=np.float64) * DRAW_LEAD_S)
            fwd = target - eye
            fwd = fwd / max(1e-6, float(np.linalg.norm(fwd)))
            action[ZOOM] = 1.0
            action[ZOOM_LENS] = 1.0
            action[ZOOM_BOX] = (float(px[0] / w), float(px[1] / h), 0.1, 0.1)
            if g.get("fu"):
                tr = self.tracks[g["idx"]]
                tr["zooms"] = tr.get("zooms", 0) + 1
                tr["fu_go"] = "a"
                self.zoom_wait = (g["idx"], self.n, (eye, fwd, pose.up))
            else:
                self.zoom_wait = (-1, self.n, (eye, fwd, pose.up))
            g["stage"] = "wait"
            return
        req, self.zoom_req = self.zoom_req, None
        if req is None or self.zoom_wait is not None or self.held[ZOOM] > 0.5:
            return
        idx = req[0]
        tr = self.tracks[idx]
        fr = tr.get("frame")
        if fr is None:
            return
        cx, cy = tr["seen"][1], tr["seen"][2]
        pose = fr["pose"]
        speed = float(np.hypot(*tr["vel"]))
        if RUNNERS and speed > 1.2:
            # aim where he will be when the close-up is drawn: his body a metre up, moved on by his speed
            lag = max(0.0, float(state[FRAME_AGE])) + ZOOM_LAG_S
            ahead = tr["xy"] + tr["vel"] * lag
            z = float(self._ground(ahead)[0]) + 0.9
            px = pose.project(np.array([ahead[0], ahead[1], z]), fr["width"], fr["height"], fr["vfov"])
            if px is not None and 0 <= px[0] < fr["width"] and 0 <= px[1] < fr["height"]:
                cx, cy = px[0] / fr["width"], px[1] / fr["height"]
        cx, cy = float(np.clip(cx, 0.0, 1.0)), float(np.clip(cy, 0.0, 1.0))
        # the close-up is drawn from where the camera is when the request reaches it, pointed at the first thing the
        # frame's ray meets: here taken as his body, a metre over the ground
        ray = pose.ray(cx * fr["width"], cy * fr["height"], fr["width"], fr["height"], fr["vfov"])
        spot = self._hit(pose.eye, ray, lift=0.9)
        if spot is not None:
            target = np.array([spot[0], spot[1], float(self._ground(spot)[0]) + 0.9])
        else:
            target = pose.eye + 50.0 * ray
        eye = (np.array([state[0], state[1], state[HEIGHT]], dtype=np.float64)
               + np.asarray(state[VELOCITY], dtype=np.float64) * DRAW_LEAD_S)
        fwd = target - eye
        fwd = fwd / max(1e-6, float(np.linalg.norm(fwd)))
        tr["zooms"] = tr.get("zooms", 0) + 1
        if tr.get("man") is not None:
            tr["gather_wait"] = True
        action[ZOOM] = 1.0
        action[ZOOM_LENS] = 1.0
        action[ZOOM_BOX] = (cx, cy, 0.1, 0.1)
        self.zoom_wait = (idx, self.n, (eye, fwd, pose.up))

    # -------------------------------------------------------------- flight

    def _read_route(self, site_map):
        if site_map is None:
            return np.zeros((0, 2))
        site_map = np.asarray(site_map, dtype=np.float64)
        count = int(round(site_map[0]))
        if count < 3:
            return np.zeros((0, 2))
        self.fence = site_map[1:1 + 2 * count].reshape(count, 2)
        self.park.align(self.fence)
        try:
            off = 1 + 2 * 64 + 1 + 2 * 64
            rects = []
            for start, cap in ((off, 64), (off + 1 + 5 * 64, 16)):
                n = min(cap, int(round(site_map[start])))
                for cx, cy, length, width, heading in site_map[start + 1:start + 1 + 5 * n].reshape(n, 5):
                    h = math.radians(heading)
                    rects.append((cx, cy, math.sin(h), math.cos(h), length / 2 + 0.5, width / 2 + 0.5))
            self.rects = np.array(rects, dtype=np.float64).reshape(-1, 6)
        except Exception:  # noqa: BLE001
            self.rects = np.zeros((0, 6))
        route = plan_route(self.fence)
        if DAY_ROUTE_REV and self.day_docked and len(route) > 1:
            rev = route[::-1].copy()
            if not _legs_clear(self.fence, rev):
                corners, known = _inner_corners(self.fence), {}

                def clear(a, b):
                    key = (*np.round(a, 3), *np.round(b, 3))
                    if key not in known:
                        known[key] = _line_clear(self.fence, a, b)
                    return known[key]
                rev = _joined(rev, corners, clear)
            if rev is not None and len(rev):
                route = np.asarray(rev, dtype=np.float64)
        return route

    def _day_slack_s(self, state):
        """Time in hand: what is left, less the rest of the sweep at the planned pace and the way home from its end."""
        if self.route is None or not len(self.route) or self.homing:
            return 0.0
        xy = np.asarray(state[POSITION], dtype=np.float64)
        rest = self.route[min(self.waypoint, len(self.route) - 1):]
        length = float(np.hypot(*(rest[0] - xy))) + float(np.hypot(*np.diff(rest, axis=0).T).sum())
        home = float(np.hypot(*rest[-1])) / MAX_HORIZONTAL_MPS + HOME_MARGIN_S
        return float(state[TIME_LEFT]) - length / PACE_MPS - home

    def _press(self, action, index):
        action[index] = 0.0 if self.held[index] > 0.5 else 1.0

    def _second_route(self, xy):
        if self.fence is None or not len(self.route):
            return np.zeros((0, 2))
        first = self.route
        legs = np.diff(first, axis=0) if len(first) > 1 else np.array([[0.0, 1.0]])
        d = legs[int(np.argmax(np.hypot(legs[:, 0], legs[:, 1])))]
        options = []
        base = math.degrees(math.atan2(d[0], d[1]))
        for turn, cost in ((90.0, 0.0), (60.0, 20.0), (120.0, 20.0), (45.0, 35.0), (135.0, 35.0), (0.0, 80.0)):
            lanes = _lanes(self.fence, (base + turn) % 180.0)
            for route in (lanes, lanes[::-1]):
                if len(route) and _legs_clear(self.fence, route) and _line_clear(self.fence, xy, route[0]):
                    options.append((float(np.hypot(*(route[0] - xy))) + cost, turn, route))
        if not options:
            return first[::-1].copy()
        return min(options, key=lambda o: o[0])[2]

    # -------------------------------------------------------------- fence watch

    def _watched(self, tr):
        """An unsettled track near the spot being watched."""
        w = self.watch
        if w is None or tr.get("man") is not None:
            return False
        return float(np.hypot(*(np.asarray(tr["xy"]) - w["xy"]))) < WATCH_NEAR_M

    def _wind(self, state, phase):
        self.wind_est, self.wind_sector = float(state[WIND_EST]), int(round(state[WIND_SECTOR])) % 8
        self.gauge_max = max(self.gauge_max, float(state[WIND_GAUGE]))
        if phase == FLYING:
            self.air_n += 1
            if self.air_n > 180:                     # the estimate is smoothed over some 15 s
                self.wind_sum += self.wind_est
                self.wind_cnt += 1

    def _wind_scale(self):
        """How the seed's wind scales hearing: 1.25 in still air, 0.65 in strong wind, else 1 (and when unsure)."""
        if self.gauge_max < 0.05 and self.wind_est < 0.05 and self.wind_sum < 0.05:
            return 1.25
        if self.wind_cnt >= 30 and self.wind_sum / self.wind_cnt >= WIND_STRONG_MPS:
            return 0.65
        return 1.0

    def _silent_m(self, drone_xy, man_xy):
        """The distance through the air planned as out of his earshot (most men's), with a margin."""
        scale = self._wind_scale()
        gain = 1.0
        if scale < 1.2:
            gain = 1.25
            if self.wind_est > 0.05:
                frm = np.asarray(WIND_FROM[self.wind_sector])
                to = np.asarray(man_xy, dtype=float) - np.asarray(drone_xy, dtype=float)
                gap = float(np.hypot(*to))
                if gap > 1e-6:
                    ang = math.acos(float(np.clip(-(frm @ to) / gap, -1.0, 1.0)))
                    gain = 1.0 + 0.25 * math.cos(max(0.0, ang - math.radians(48.0)))
        night = 1.2 if self.day is False else 1.0
        return min(WATCH_MAX_M, min(HEAR_CAP_M, WATCH_BASE_M * scale * night * gain) + WATCH_MARGIN_M)

    def _watch_step(self, state):
        """Follow, keep or end the watch; True while the drone flies for it."""
        w = self.watch
        if w is None:
            return False
        self.watch_total += 1
        best = None
        for i, t in enumerate(self.tracks):
            if (t.get("man") is None and not t.get("dead") and self.n - t["last_n"] <= 15
                    and float(np.hypot(*(np.asarray(t["xy"]) - w["xy"]))) < WATCH_NEAR_M):
                if best is None or t["last_n"] > self.tracks[best]["last_n"]:
                    best = i
        if best is not None:
            w["idx"] = best
            w["xy"] = np.array(self.tracks[best]["xy"], dtype=float)
            w["seen_n"] = self.n
        if w["rep_n"] is None and any(M["rep_n"] >= w["n0"] and float(np.hypot(*(M["rep_xy"] - w["xy"]))) < WATCH_NEAR_M
                                      for M in self.men):
            w["rep_n"] = self.n
        settled = self.tracks[w["idx"]].get("man") is not None
        home_s = float(np.hypot(*state[POSITION])) / MAX_HORIZONTAL_MPS + HOME_MARGIN_S
        done = (self.n - w["n0"] > WATCH_S * 10
                or (w["rep_n"] is not None and self.n - w["rep_n"] > WATCH_AFTER_S * 10)
                or (settled and best is None and self.n - w.get("seen_n", w["n0"]) > 50)
                or self.watch_total > WATCH_TOTAL_S * 10
                or self.zooms_left <= WATCH_MIN_ZOOMS // 2
                or self.reports >= MAX_REPORTS
                or state[TIME_LEFT] < home_s + 20.0)
        if done:
            self.watch_log[-1].append(round(self.n / 10.0, 1))
            self.watch = None
            return False
        return True

    def _watch_fly(self, state, action):
        """Stand off out of his earshot on this side of him, face him and keep the camera on him."""
        w = self.watch
        xy = np.asarray(state[POSITION], dtype=np.float64)
        W = np.asarray(w["xy"], dtype=np.float64)
        g = float(np.hypot(*(xy - W)))
        gz = float(self._ground(W)[0])
        eye_h = float(state[HEIGHT])
        dz = eye_h - (gz + EAR_M)
        D = self._silent_m(xy, W)
        R = math.sqrt(max(0.0, D * D - dz * dz))
        h = math.radians(state[HEADING])
        base = math.atan2(*(xy - W)) if g > 1.0 else h + math.pi
        target = None
        for da in (0, 20, -20, 40, -40, 60, -60, 90, -90, 120, -120):
            a = base + math.radians(da)
            P = W + R * np.array([math.sin(a), math.cos(a)])
            if self._inside_by(P) >= FENCE_INSET_M and (not SAFE_PATH or self.fence is None or _line_clear(self.fence, xy, P)):
                target = P
                break
        if target is None:
            target = xy
        to_go = target - xy
        distance = float(np.hypot(*to_go))
        aim = W - xy
        err = (math.atan2(aim[0], aim[1]) - h + math.pi) % (2 * math.pi) - math.pi
        action[3] = np.clip(TURN_GAIN * math.degrees(err) / 90.0, -1.0, 1.0)
        speed = 0.0 if distance < 1.0 else min(MAX_HORIZONTAL_MPS, distance, math.sqrt(2.0 * BRAKE_MPS2 * distance))
        east, north = to_go / max(distance, 1e-6) * speed
        action[0] = np.clip((east * math.sin(h) + north * math.cos(h)) / MAX_HORIZONTAL_MPS, -1.0, 1.0)
        action[1] = np.clip((east * math.cos(h) - north * math.sin(h)) / MAX_HORIZONTAL_MPS, -1.0, 1.0)
        tilt = -math.degrees(math.atan2(eye_h - (gz + 1.0), max(g, 1.0)))
        action[GIMBAL] = float(np.clip(tilt, *WATCH_TILT)) / 90.0
        self._hold_height(state, action, xy)

    def _linger_step(self, state):
        """Keep or end the stay by the last man reported; True while the drone flies for it."""
        g = self.linger
        if g is None:
            return False
        self.linger_total += 1
        M = self.men[g["k"]]
        W = np.asarray(M["last_xy"], dtype=float)
        busy = any(t.get("man") is None and not t.get("dead") and self.n - t["last_n"] <= 30
                   and float(np.hypot(*(np.asarray(t["xy"]) - W))) < LINGER_NEAR_M for t in self.tracks)
        home_s = float(np.hypot(*state[POSITION])) / MAX_HORIZONTAL_MPS + HOME_MARGIN_S
        age = self.n - g["n0"]
        done = (age > LINGER_S * 10 or (age > LINGER_MIN_S * 10 and not busy)
                or (self.day_docked and DAY_PASSES <= 1 and self._day_slack_s(state) < PACE_SLACK_S)
                or self.linger_total > LINGER_TOTAL_S * 10 or self.reports >= MAX_REPORTS
                or self.zooms_left <= 5 or state[TIME_LEFT] < home_s + 20.0)
        if done:
            self.linger = None
            return False
        return True

    def _linger_fly(self, state, action):
        """Stand off the reported man on this side of him, face him and keep the camera on him."""
        M = self.men[self.linger["k"]]
        xy = np.asarray(state[POSITION], dtype=np.float64)
        W = np.asarray(M["last_xy"], dtype=np.float64)
        g = float(np.hypot(*(xy - W)))
        gz = float(self._ground(W)[0])
        eye_h = float(state[HEIGHT])
        h = math.radians(state[HEADING])
        base = math.atan2(*(xy - W)) if g > 1.0 else h + math.pi
        target = None
        for da in (0, 20, -20, 40, -40, 60, -60, 90, -90, 120, -120):
            a = base + math.radians(da)
            P = W + LINGER_R_M * np.array([math.sin(a), math.cos(a)])
            if self._inside_by(P) >= FENCE_INSET_M and (not SAFE_PATH or self.fence is None or _line_clear(self.fence, xy, P)):
                target = P
                break
        if target is None:
            target = xy
        to_go = target - xy
        distance = float(np.hypot(*to_go))
        aim = W - xy
        err = (math.atan2(aim[0], aim[1]) - h + math.pi) % (2 * math.pi) - math.pi
        action[3] = np.clip(TURN_GAIN * math.degrees(err) / 90.0, -1.0, 1.0)
        speed = 0.0 if distance < 1.0 else min(MAX_HORIZONTAL_MPS, distance, math.sqrt(2.0 * BRAKE_MPS2 * distance))
        east, north = to_go / max(distance, 1e-6) * speed
        action[0] = np.clip((east * math.sin(h) + north * math.cos(h)) / MAX_HORIZONTAL_MPS, -1.0, 1.0)
        action[1] = np.clip((east * math.cos(h) - north * math.sin(h)) / MAX_HORIZONTAL_MPS, -1.0, 1.0)
        tilt = -math.degrees(math.atan2(eye_h - (gz + 1.0), max(g, 1.0)))
        action[GIMBAL] = float(np.clip(tilt, -60.0, -30.0)) / 90.0
        self._hold_height(state, action, xy)

    def _path_out(self, a, b, skip=2.0):
        """Whether the straight path a -> b (past its first metres) comes within 0.5 m of the fence or leaves it."""
        a, b = np.asarray(a, dtype=np.float64), np.asarray(b, dtype=np.float64)
        length = float(np.hypot(*(b - a)))
        if length <= skip:
            return False
        n = max(2, int(length / SAMPLE_M) + 1)
        pts = np.linspace(a, b, n)[np.linspace(0.0, length, n) >= skip]
        return not bool(np.all(_clear(self.fence, pts, 0.5)))

    def _keep_inside(self, xy):
        """Fly no straight leg that leaves the fence (after a stay off the route the next point may lie round a bend):
        go round the fence's bends, else back to the last route point in plain sight, else towards the dock."""
        if self.fence is None or self.route is None or self.waypoint >= len(self.route) or self.reroutes > 40:
            return
        goal = np.asarray(self.route[self.waypoint], dtype=np.float64)
        if not self._path_out(xy, goal):
            return
        if self.corners is None:
            self.corners = _inner_corners(self.fence)
        clear = lambda a, b: not self._path_out(a, b, skip=2.0 if np.allclose(a, xy) else 0.0)
        way = _way_round(xy, goal, self.corners, clear)
        if way is not None and len(way) >= 3:
            mid = np.asarray(way[1:-1], dtype=np.float64)
        else:
            # back the way it came (every point of the trail was flown inside), to where the goal is in plain sight
            # or a way round starts; else the last route point in plain sight; else stay
            steps, here = [], xy
            for p in reversed(self.trail):
                if float(np.hypot(*(p - here))) < 3.0:
                    continue
                steps.append(p)
                here = p
                if clear(p, goal):
                    break
                w2 = _way_round(p, goal, self.corners, clear)
                if w2 is not None and len(w2) >= 3:
                    steps += list(w2[1:-1])
                    break
            if steps and clear(xy, steps[0]):
                mid = np.asarray(steps, dtype=np.float64)
            else:
                back = [j for j in range(self.waypoint - 1, -1, -1) if clear(xy, self.route[j])]
                if not back:
                    self.reroutes += 1
                    return
                mid = np.asarray([self.route[back[0]]], dtype=np.float64)
        self.route = np.concatenate([self.route[:self.waypoint], mid, self.route[self.waypoint:]], axis=0)
        self.reroutes += 1

    def _rejoin(self, xy):
        """After a detour: if the way straight back to the next route point leaves the fence, go round its bends."""
        if self.fence is None or self.route is None or self.waypoint >= len(self.route):
            return
        goal = np.asarray(self.route[self.waypoint], dtype=np.float64)
        if _line_clear(self.fence, xy, goal):
            return
        if self.corners is None:
            self.corners = _inner_corners(self.fence)
        fence = self.fence
        way = _way_round(xy, goal, self.corners, lambda a, b: _line_clear(fence, a, b))
        if way is None or len(way) < 3:
            return
        mid = np.asarray(way[1:-1], dtype=np.float64)
        self.route = np.concatenate([self.route[:self.waypoint], mid, self.route[self.waypoint:]], axis=0)

    def _hold_height(self, state, action, xy):
        if PARK and self.park.ok:
            below = float(self.park.heights(np.asarray(xy, dtype=np.float64))[0])
            self.terrain.at(xy)
        else:
            below = self.terrain.at(xy)
        if state[GROUND] < OUT_OF_RANGE_M:
            below = max(below, float(state[HEIGHT] - state[GROUND]))
        rise = below + CRUISE_HEIGHT_M - state[HEIGHT]
        action[2] = np.clip(rise / (3.0 if rise >= 0.0 else 2.0), -1.0, 1.0)

    def _lb_want(self, tr, who, why, state):
        """The reported man whose last place is worth a look before this close-up is put down as him (or None)."""
        if self.lb is not None or self.homing or self.watch is not None or self.lb_count >= LB_TOTAL:
            return None
        if self.zooms_left < LB_MIN_ZOOMS or (RUNNERS and tr.get("runner")) or self.reid.session is None:
            return None
        if isinstance(who, str):
            k = self.last_best if who == "unsure" else None
        elif who is not None and why == "look":
            k = int(who)
        else:
            k = None
        if k is None or k in tr.get("lb_done", ()) or self.last_p is None or self.last_p >= LB_P_MAX:
            return None
        M = self.men[k]
        if M.get("runner") or self.n - M["last_n"] < LB_MIN_DT_S * 10 or self.n - M.get("lb_n", -10 ** 9) < 100:
            return None
        A = np.asarray(M["last_xy"], dtype=float)
        if float(np.hypot(*(A - tr["xy"]))) < LB_MIN_M:
            return None
        here = np.asarray(state[POSITION], dtype=float)
        if not (LB_NEAR_M <= float(np.hypot(*(A - here))) <= LB_FAR_M):
            return None
        home_s = float(np.hypot(*here)) / MAX_HORIZONTAL_MPS + HOME_MARGIN_S
        if state[TIME_LEFT] < home_s + 30.0:
            return None
        if self.day_docked and DAY_PASSES <= 1 and self._day_slack_s(state) < LB_S + 2.0:
            return None
        return k

    def _lb_back(self, image, aim):
        """The close-up of his last place: is a man plainly him standing there?"""
        g = self.lb
        if g is None:
            return
        height, width = image.shape[:2]
        M = self.men[g["k"]]
        d_new = self._d_trusted(g["emb"], M) if M["views"] else 9.0
        found, seen, shown = None, [], None
        for d in self.zoom_net(image):
            if d[0] != 0 or d[1] < LB_SCORE or (d[5] - d[3]) < 24.0:
                continue
            emb = self.reid.embed(image, d[2:])
            if emb is None:
                continue
            dm = self._d_trusted(emb, M)
            xy = self._zoom_place(aim, d, width, height) if aim is not None else None
            off = None if xy is None else float(np.hypot(*(xy - g["xy"])))
            seen.append([round(float(d[1]), 3), round(float(dm), 3), round(float(self._d(emb, g["emb"])), 3),
                         None if off is None else round(off, 1)])
            him = (dm < LB_SAME_D or (dm < LB_REL_D and dm < d_new - LB_REL_MARGIN)
                   or (off is not None and off <= LB_TIGHT_M and dm < LB_TIGHT_D and dm <= d_new))
            if shown is None or dm < shown[0]:
                shown = (dm, d)
            if him and (off is None or off <= LB_RADIUS_M) and (found is None or dm < found[0]):
                found = (dm, xy, emb, d)
        self._lb_close(found, seen, "alibi" if found is not None else "nobody him", width, height, shown, d_new)

    def _lb_close(self, found, seen, res, width=None, height=None, shown=None, d_new=None):
        """End the look back: an alibi clears the waiting track of him; without one the first call stands."""
        g = self.lb
        k = g["k"]
        M = self.men[k]
        tr = self.tracks[g["idx"]]
        M["lb_n"] = self.n
        if found is not None:
            dm, xy, emb, _d = found
            place = np.array(xy if xy is not None else g["xy"], dtype=float)
            self._seen_at(M, place, self.n)
            M["alibi"] = (self.n, place)
            tr.setdefault("alibi_not", {})[k] = self.n
            tr["lb_go"] = self.n
            g["stage"] = "back"
            g["n1"], g["err"] = self.n, 180.0
        else:
            who = g["who"]
            if tr.get("man") is None:
                if isinstance(who, str):
                    tr["unsure"] = tr.get("unsure", 0) + 1
                elif who is not None:
                    tr["man"] = int(who)
                    self._seen_at(M, np.array(tr["xy"], dtype=float), self.n)
            g["stage"] = "done"
        box = shown[1] if shown is not None else None
        entry = dict(day=True, by=2, lb=1, main=g.get("zi"), k=k, track=g["idx"], res=res,
                     xy=[round(float(q), 1) for q in g["xy"]], sxy=[round(float(q), 1) for q in g["sxy"]],
                     box=None if box is None else [round(float(q), 1) for q in box[2:]],
                     p=0.0 if box is None else round(float(box[1]), 3), seen=seen,
                     d_new=None if d_new is None else round(float(d_new), 3), took=round((self.n - g["n0"]) / 10.0, 1),
                     first=g["who"], zi=len(self.zoom_log))
        self.zoom_log.append(entry)
        self.lb_log.append(entry)

    def _lb_step(self, state):
        """Keep or end the look back; True while the drone holds still for it."""
        g = self.lb
        if g is None:
            return False
        if g.get("fu"):
            if self.homing or self.n - g["n0"] > FU_S * 10:
                self.lb = None
                return False
            return True
        if g["stage"] in ("turn", "wait") and (self.homing or self.n - g["n0"] > LB_S * 10):
            if self.zoom_wait is not None and self.zoom_wait[0] == -1:
                self.zoom_wait = None
            self._lb_close(None, None, "timed out")
        if g["stage"] == "back" and (self.n - g["n1"] > 25 or g.get("err", 180.0) < 12.0
                                     or self.tracks[g["idx"]].get("lb_go") is None):
            g["stage"] = "done"
        if g["stage"] == "done":
            self.lb = None
            return False
        return True

    def _lb_fly(self, state, action):
        """Hold still, nose on his last place (then back on the man who waits)."""
        g = self.lb
        xy = np.asarray(state[POSITION], dtype=np.float64)
        aim = (g["sxy"] if g["stage"] == "back" else g["xy"]) - xy
        h = math.radians(state[HEADING])
        err = (math.atan2(aim[0], aim[1]) - h + math.pi) % (2 * math.pi) - math.pi
        g["err"] = abs(math.degrees(err))
        action[3] = np.clip(TURN_GAIN * math.degrees(err) / 90.0, -1.0, 1.0)
        action[0] = action[1] = 0.0
        if g["stage"] != "back":
            # the place in the middle of the frame, top to bottom (the sweep's tilt shows only 5-54 m ahead)
            gz = float(self._ground(g["xy"])[0])
            tilt = -math.degrees(math.atan2(float(state[HEIGHT]) - (gz + 1.0), max(float(np.hypot(*aim)), 1.0)))
            action[GIMBAL] = float(np.clip(tilt, -70.0, -10.0)) / 90.0
        self._hold_height(state, action, xy)

    def _fly(self, state, action):
        xy = state[POSITION]
        if LOOKBACK and self.lb is not None and self._lb_step(state):
            self._lb_fly(state, action)
            self.detoured = True
            return
        if WATCH and not self.homing and self._watch_step(state):
            self._watch_fly(state, action)
            self.detoured = True
            return
        if LINGER and not self.homing and self._linger_step(state):
            self._linger_fly(state, action)
            self.detoured = True
            return
        if SAFE_PATH and self.n - self.trail_n >= 20 and self._inside_by(np.asarray(xy, dtype=np.float64)) >= 2.0:
            self.trail_n = self.n
            self.trail.append(np.array(xy, dtype=np.float64))
            del self.trail[:-120]
        if SAFE_PATH and not self.homing and self.n - self.clear_n >= 5:
            self.clear_n = self.n
            self._keep_inside(np.asarray(xy, dtype=np.float64))
        if not self.homing:
            while self.waypoint < len(self.route) and np.hypot(*(self.route[self.waypoint] - xy)) < WAYPOINT_M:
                self.waypoint += 1
            home_s = np.hypot(*xy) / MAX_HORIZONTAL_MPS + HOME_MARGIN_S
            if (self.waypoint >= len(self.route) and SECOND_PASS
                    and self.second + 1 < (DAY_PASSES if self.day_docked else MAX_PASSES)
                    and state[TIME_LEFT] > home_s + SECOND_MIN_S):
                self.second += 1
                route = self._second_route(xy)
                if len(route):
                    self.route, self.waypoint = route, 0
            if self.waypoint >= len(self.route) or state[TIME_LEFT] < home_s:
                self.homing, self.waypoint = True, min(self.waypoint, len(self.route)) - 1
        if self.homing:
            if self.fence is None or self.waypoint < 0 or _line_clear(self.fence, xy, (0.0, 0.0)):
                self._press(action, RETURN_HOME)
                return
            while self.waypoint > 0 and np.hypot(*(self.route[self.waypoint] - xy)) < WAYPOINT_M:
                self.waypoint -= 1
        to_go = self.route[self.waypoint] - xy
        distance = float(np.hypot(*to_go))
        h = math.radians(state[HEADING])
        want = math.atan2(to_go[0], to_go[1])
        err = (want - h + math.pi) % (2 * math.pi) - math.pi
        if self.day is False and self.dark and DARK_WEAVE_DEG > 0.0 and not self.homing and distance > 1.0:
            # dark night: the nose swings about the way along the lane; the drone flies the lane whatever its heading
            ph = (self.n / 10.0) / DARK_WEAVE_S % 1.0
            tri = 4.0 * ph - 1.0 if ph < 0.5 else 3.0 - 4.0 * ph
            rate = (4.0 * DARK_WEAVE_DEG / DARK_WEAVE_S) * (1.0 if ph < 0.5 else -1.0)
            target = want + math.radians(DARK_WEAVE_DEG * tri)
            terr = (target - h + math.pi) % (2 * math.pi) - math.pi
            action[3] = np.clip((rate + DARK_WEAVE_GAIN * math.degrees(terr)) / 90.0, -1.0, 1.0)
            if len(self.weave_log) < 4000:
                self.weave_log.append((self.n, round(math.degrees(err), 1)))
            # slow down only when the nose is well off the swing (turning onto a new lane)
            err = math.copysign(max(0.0, abs(err) - math.radians(DARK_WEAVE_DEG + 10.0)), err)
        elif distance > 1.0:
            action[3] = np.clip(TURN_GAIN * math.degrees(err) / 90.0, -1.0, 1.0)
        speed = min(MAX_HORIZONTAL_MPS, distance, math.sqrt(2.0 * BRAKE_MPS2 * distance))
        speed *= max(0.2, math.cos(err)) if abs(err) < math.pi / 2 else 0.2
        east, north = to_go / max(distance, 1e-6) * speed
        action[0] = np.clip((east * math.sin(h) + north * math.cos(h)) / MAX_HORIZONTAL_MPS, -1.0, 1.0)
        action[1] = np.clip((east * math.cos(h) - north * math.sin(h)) / MAX_HORIZONTAL_MPS, -1.0, 1.0)
        if PARK and self.park.ok:
            below = float(self.park.heights(np.asarray(xy, dtype=np.float64))[0])
            self.terrain.at(xy)
        else:
            below = self.terrain.at(xy)
        if state[GROUND] < OUT_OF_RANGE_M:
            below = max(below, float(state[HEIGHT] - state[GROUND]))
        rise = below + CRUISE_HEIGHT_M - state[HEIGHT]
        action[2] = np.clip(rise / (3.0 if rise >= 0.0 else 2.0), -1.0, 1.0)


# ================================================================================================ v208: the night patrol
# At night the old patrol flew over the men: they heard the drone, hid or ran, and were then hard to find, to tell
# apart and to report once. This patrol never needs a close-up. The thermal camera shows a man at work from 100 m,
# far further than he hears the drone (60 m at most), so every man is reported on the thermal frame itself before the
# drone comes near him:
#   1. take off at once, while nobody is inside yet, and stay over the dock, turning: a lighthouse that reports every
#      man who comes within sight, long before he is near enough to hear it;
#   2. once every crew is inside (all are by 236 s), fly one loop round the park, nose swinging, looking far ahead;
#   3. land.
# Men are kept as tracks on the surveyed ground, so each is reported once.
N200 = _flag("SP_N200", "1")
N_HEIGHT_M = float(os.environ.get("SP_N_HEIGHT", 18.0))        # over the ground under the drone
N_LOOP_T = float(os.environ.get("SP_N_LOOP_T", 228.0))         # the loop starts at this patrol second
N_SPEED = float(os.environ.get("SP_N_SPEED", 5.0))
N_TILT = float(os.environ.get("SP_N_TILT", -25.0))             # looking ahead on the loop
N_WEAVE = float(os.environ.get("SP_N_WEAVE", 30.0))            # the nose swings this far either side of the track ...
N_WEAVE_S = float(os.environ.get("SP_N_WEAVE_S", 4.0))         # ... once in this many seconds
N_LH_RATE = float(os.environ.get("SP_N_LH_RATE", 45.0))        # lighthouse: degrees a second
N_LH_TILTS = tuple(float(v) for v in os.environ.get("SP_N_LH_TILTS", "-20,-20,-48").split(","))   # one per turn
N_OVERLAP_M = float(os.environ.get("SP_N_OVERLAP", 12.0))      # the loop goes on this far past its start
N_DIR = int(os.environ.get("SP_N_DIR", 1))
N_CAND = float(os.environ.get("SP_N_CAND", 0.3))               # a detection this sure is tracked
N_REP = float(os.environ.get("SP_N_REP", 0.8))                 # ... and this sure, on the frame itself, is reported
N_REP_LO = float(os.environ.get("SP_N_REP_LO", 0.75))          # ... or this sure, once N_REP_LO_HITS earlier frames found him nearly as sure
N_REP_LO_HITS = int(os.environ.get("SP_N_REP_LO_HITS", 3))
N_HITS = int(os.environ.get("SP_N_HITS", 2))                   # after this many frames found him a person
N_MIN_PX = float(os.environ.get("SP_N_MIN_PX", 20.0))          # box height on the reported frame
N_MIN_MAN_M = float(os.environ.get("SP_N_MIN_MAN", 0.9))       # ... and his height there in metres (a dog is 0.6)
N_INSIDE_M = float(os.environ.get("SP_N_INSIDE", 0.5))         # inside the fence by this much, wherever along the sight line he stands
# v208: a figure's place is sure to 0.2 m across the line of sight and only to a few metres along it (measured: p90
# 1.4 m, p99 5 m at any range). So inside and outside are judged on the whole stretch of the sight line he can stand
# on, and the way in is watched from the side, along the fence, where that stretch runs beside the fence, not over it.
N_ALONG_M = float(os.environ.get("SP_N_ALONG", 1.5))
N_ALONG_R = float(os.environ.get("SP_N_ALONG_R", 0.02))
N_SIDE_DEG = float(os.environ.get("SP_N_SIDE_DEG", 70.0))       # a view this far off the way in is as good as any
N_SIDE_COST = float(os.environ.get("SP_N_SIDE_COST", 0.3))      # degrees of view a metre of flying is worth
N_EAR_COST = float(os.environ.get("SP_N_EAR_COST", 40.0))       # passing within earshot once a man may be inside
N_SIDE_GATE_M, N_SIDE_GATE_R = 0.8, 0.006                       # a figure is followed this near across the sight line
N_REPORT_AGE = 0.33                                            # a report is pressed only while its frame is this fresh
N_SYNC = _flag("SP_N_SYNC", "1")                               # v209: men standing together are reported on one frame
N_GROUP_M = float(os.environ.get("SP_N_GROUP", 7.0))           # ... figures this near each other (in a chain) are together
N_SYNC_WAIT_S = float(os.environ.get("SP_N_SYNC_WAIT", 14.0))  # ... and one of them waits this long for such a frame
N_SYNC_GAP_S = 1.6                                             # a figure of the group not in this frame, seen this lately, is still there
N_GATE_M, N_GATE_R, N_GATE_V, N_GATE_MAX = 2.0, 0.03, 2.5, float(os.environ.get("SP_N_GATE_MAX", 18.0))
N_WALK_MPS, N_REACH_M, N_REACH_MAX = 1.2, 3.0, float(os.environ.get("SP_N_REACH_MAX", 45.0))
N_RUN_MPS, N_RUN_S = 5.5, 15.0
N_GONE_FRAMES = int(os.environ.get("SP_N_GONE", 4))            # a reported man not found where he was in this many frames has moved
N_HOME_MARGIN_S = float(os.environ.get("SP_N_HOME_S", 8.0))       # spare seconds over the time home
N_SAFE_M = float(os.environ.get("SP_N_SAFE", 63.0))             # nobody hears the drone from further than 60 m
N_RETREAT = _flag("SP_N_RETREAT", "1")                         # lighthouse: keep this far from men at the fence, so they step in unalarmed
N_HOLD = _flag("SP_N_HOLD", "1")                               # loop: stop short of a man not yet reported, while the time lasts
N_HOLD_S = float(os.environ.get("SP_N_HOLD_S", 30.0))
N_GATE = float(os.environ.get("SP_N_GATE", 0.0))                # fly this patrol only on nights darker than this (0: every night)
N_GATE_FRAMES = 6
N_WATCH_M = float(os.environ.get("SP_N_WATCH_M", 18.0))         # over the ground while standing off (dock turn, watching point)
N_DEP_GAIN = float(os.environ.get("SP_N_DEP_GAIN", 0.0))        # a watching point's worth per degree it looks down on the way in
N_DEP_CAP = 24.0
N_COVIS = int(os.environ.get("SP_N_COVIS", 1))                  # 1: a figure seen beside a reported man is not him, while followed; 2: also beside one taken up again
N_COVIS_GAP_PX = float(os.environ.get("SP_N_COVIS_PX", 6.0))    # ... their boxes this far apart in the picture
N_REARM = _flag("SP_N_REARM", "1")                             # "followed in from outside" starts again at any frame surely outside
N_TRK = int(os.environ.get("SP_N_TRK", 1))                      # 1: the joint, speed-aware tracker
N_COAST_S = float(os.environ.get("SP_N_COAST_S", 2.5))          # a track goes on at its own speed this long unseen
N_VEL_S = float(os.environ.get("SP_N_VEL_S", 2.5))              # its speed is taken over this much of its trail
N_VEL_MAX = float(os.environ.get("SP_N_VEL_MAX", 2.2))          # a walking man; a faster figure is followed without a forecast
N_JOIN_B = float(os.environ.get("SP_N_JOINB", 0.0))             # > 0: join a figure to a track only when bonus - cost pays (0: most joined first)
N_JOIN_B_REP = float(os.environ.get("SP_N_JOINB_REP", -1.0))     # ... the bonus for a reported man's track (< 0: the same)
N_MIX_MARGIN = float(os.environ.get("SP_N_MIX_MARGIN", 1.0))    # two tracks out of one detection: this much between the two ways of joining them
N_MIX_KEEP_S = float(os.environ.get("SP_N_MIX_KEEP", 4.0))      # a track hidden behind another man lives this long
N_MIXED_HOLD = _flag("SP_N_MIXED_HOLD", "1")                   # a box two tracks fall into is not reported
N_MIXED_HITS = int(os.environ.get("SP_N_MIXED_HITS", 2))        # ... the other track having been found a person this often
N_MIXED_S = float(os.environ.get("SP_N_MIXED_S", 2.0))          # ... and seen this lately
N_AGREF = int(os.environ.get("SP_N_AGREF", 0))                  # 1: a man taken up again is followed in the ledger from there
N_AGREF_M = float(os.environ.get("SP_N_AGREF_M", 99.0))         # ... if he stands within this of where the ledger had him
N_ONEM = int(os.environ.get("SP_N_ONEM", 0))                    # 1: a reported man's figure counts as a figure whatever its height
N_OUT_MID = float(os.environ.get("SP_N_OUT_MID", 0.0))          # > 0: outside the fence = the middle estimate this far outside
N_IN_MID = float(os.environ.get("SP_N_IN_MID", 0.0))            # > 0: inside = the middle estimate this far inside (and the frame before, half of it)
N_COUNT = int(os.environ.get("SP_N_COUNT", 0))                  # 1: more figures in one frame than reported men who can be among them: the furthest from those men are new
N_COUNT_M = float(os.environ.get("SP_N_COUNT_M", 4.0))          # ... further by this much than the first figure left to them
N_NOWAIT = int(os.environ.get("SP_N_NOWAIT", 2))                # 1: a man followed in, beside the reported men of his group, does not wait; 2: any free man
N_MOP = _flag("SP_N_MOP", "1")                                # after the loop: search the cells no frame has held closely
N_MOP_VIEW_M = float(os.environ.get("SP_N_MOP_VIEW", 22.0))     # look at a patch from this far over the ground
N_MOP_MIN = int(os.environ.get("SP_N_MOP_MIN", 4))              # a patch worth a visit has at least this many cells
N_MOP_PATCH_M = float(os.environ.get("SP_N_MOP_PATCH", 9.0))    # cells this near each other make one patch
N_MOP_SPARE_S = float(os.environ.get("SP_N_MOP_SPARE", 6.0))    # seconds kept in hand over the time home
N_MOP_LOOK_S = float(os.environ.get("SP_N_MOP_LOOK", 7.0))      # at most this long on one patch once there
N_MOP_PIXEL_M = float(os.environ.get("SP_N_MOP_PIXEL", 0.079))  # the rule says 0.0833 m of ground per pixel
N_MOP_HOME0 = float(os.environ.get("SP_N_MOP_HOME0", 25.0))     # time home from a place with a clear line to the dock: this ...
N_MOP_HOME1 = float(os.environ.get("SP_N_MOP_HOME1", 0.34))     # ... plus this per metre (logged: 11 + 0.32 d, at most 7 s more)
N_MOP_REACH_M = float(os.environ.get("SP_N_MOP_REACH", 48.0))   # look from no further from the dock than this
N_CREW = int(os.environ.get("SP_N_CREW", 2))                   # 1: keep the crew in the picture; 2: and hold the loop for it
N_CREW_FOV = float(os.environ.get("SP_N_CREW_FOV", 38.0))       # degrees of the picture's width used for the crew
N_CREW_R_M = float(os.environ.get("SP_N_CREW_R", 45.0))         # a figure this near the way in or a reported man is the crew's
N_CREW_MEM_S = float(os.environ.get("SP_N_CREW_MEM", 60.0))     # a reported man's last place is kept in the picture this long
N_CREW_OPEN_S = float(os.environ.get("SP_N_CREW_OPEN", 20.0))   # an unreported figure seen this recently keeps the crew open
N_CREW_SPARE_S = float(os.environ.get("SP_N_CREW_SPARE", 12.0)) # the hold ends this many seconds before the time home
N_CREW_NEAR_M = float(os.environ.get("SP_N_CREW_NEAR", 50.0))    # stand this near the crew's middle (0 = keep the station)
N_CREW_NEAR_EAR = _flag("SP_N_CREW_NEAR_EAR", "0")              # ... but not within the hearing distance
N_DEBUG = _flag("SP_N_DEBUG", "0")
N_ALWAYS = _flag("SP_N_ALWAYS", "0")                           # test: fly this patrol by day too
# v202: who is who. A track is only a few seconds of one figure followed frame to frame. The men already reported are
# kept in a ledger: where each was last surely seen, and when. A figure is a new man only if no reported man can have
# walked to where it stands, or if it was followed in from outside the fence.
N_EAR_M = 1.6
N_REACH_R = 0.03                                               # a far figure's place is this much less sure, per metre
N_V_WALK = float(os.environ.get("SP_N_V_WALK", 1.9))           # no thief walks faster (1.8 m/s)
N_V_RUN = float(os.environ.get("SP_N_V_RUN", 6.5))
N_SLOW_S = 2.0                                                 # a figure followed this long, no faster than ...
N_SLOW_MPS = 2.4                                               # ... this, is walking
N_CHAIN_S = float(os.environ.get("SP_N_CHAIN_S", 1.2))         # a reported man is followed only frame to frame
N_TRACK_GAP_S = float(os.environ.get("SP_N_TRACK_GAP", 3.0))   # a track not found again in this long is over
N_SURE_P = 0.6
N_TALL_M = float(os.environ.get("SP_N_TALL", 1.3))             # a standing figure (a dog is under 1 m from afar)
N_TALL_HITS = int(os.environ.get("SP_N_TALL_HITS", 2))
N_MAX_MAN_M = float(os.environ.get("SP_N_MAX_MAN", 2.15))       # a taller or wider box holds more than one man
N_MAX_WIDE_M = float(os.environ.get("SP_N_MAX_WIDE", 1.1))
N_DOG_SHARE = 0.15
N_OUT_M = float(os.environ.get("SP_N_OUT", 0.5))                # clearly outside the fence, wherever along the sight line
N_ENTRY_GAP_S = 1.6
N_FIX = _flag("SP_N_FIX", "1")                                 # stop turning to look at a figure
N_FIX_S = float(os.environ.get("SP_N_FIX_S", 6.0))
N_FIX_COOL_S = 30.0
N_FIX_COOL_M = 8.0
N_FENCE_LO, N_FENCE_HI = -30.0, 4.0                            # a figure this near the fence line is on its way in
N_STARE_S = float(os.environ.get("SP_N_STARE_S", 160.0))       # a split crew's second group comes within 156 s
N_LOOP_LATEST = float(os.environ.get("SP_N_LOOP_LATEST", 236.0))
N_STATION_MAX_M = float(os.environ.get("SP_N_STATION_MAX", 71.5))  # watch a way in from no further than this: a short man is 20 px
N_STATION_GO_M = float(os.environ.get("SP_N_STATION_GO", 130.0))    # ... and go no further than this along the loop for it
N_W, N_H = 640, 512
N_PIX = 2.0 * math.tan(math.radians(THERMAL_VFOV_DEG) / 2.0) / N_H


def _n_speeds(path, cruise):
    """The fastest each point of a path is passed so the sharp turns ahead are still made."""
    n = len(path)
    speeds = np.full(n, cruise)
    for i in range(2, n - 2):
        a, b = path[i] - path[i - 2], path[i + 2] - path[i]
        na, nb = float(np.hypot(*a)), float(np.hypot(*b))
        if na > 0 and nb > 0 and float(a @ b) < na * nb * math.cos(math.radians(35.0)):
            speeds[i] = min(speeds[i], 2.0)
    for i in range(n - 2, -1, -1):
        speeds[i] = min(speeds[i], math.sqrt(speeds[i + 1] ** 2 + 2.0 * 1.2 * 2.0))
    return speeds


class NightPatrol:
    def __init__(self, legacy):
        self.L = legacy
        self.net = Detector("model_night200.onnx", smap=N_SMAP)
        try:
            self.net(np.zeros((N_H, N_W, 1), dtype=np.float32))
        except Exception:  # noqa: BLE001
            pass
        try:
            self.ring_world = np.asarray(np.load(os.path.join(HERE, "loop200.npy")), dtype=np.float64)
        except Exception:  # noqa: BLE001
            self.ring_world = None
        self.reset()

    def reset(self):
        self.on = False
        self.n = 0
        self.hist = []
        self.tracks = []
        self.next_id = 0
        self.men = []                 # the ledger: one entry per man reported
        self.crew_held = False        # the loop was held for the crew
        self.xy_now = None
        self.reports = 0
        self.held = np.zeros(ACTION_DIM, dtype=np.float32)
        self.last_age = None
        self.frame_id = 0
        self.queue = []
        self.stage = "lighthouse"
        self.path = None
        self.speeds = None
        self.idx = 0
        self.home_dir = -1
        self.tilt_cmd = N_LH_TILTS[0]
        self.turned = 0.0
        self.prev_heading = None
        self.fence = None
        self.ring = None
        self.log = []
        self.frame_log = []
        self.anchor = None
        self.anchor_idx = None
        self.anchor_dir = 0
        self.rest = None              # a group half reported: (frame id, how many done, how many figures, where)
        self.hold_used = 0.0
        self.tf = 0.0
        self.gate = None if N_GATE > 0.0 else True     # None: the night's darkness is still being measured
        self.gate_stats = []
        self.handback = False
        self.focus = None             # the figure the camera is held on
        self.hole = None              # the way in the crew uses, once men were seen at the fence
        self.cool = []                # places looked at and found nothing: (xy, until)
        self.eye = np.zeros(3)
        self.cells = None             # the park's cells, east, north, height over the dock ...
        self.cell_up = None           # ... the ground's upward normal at each ...
        self.cov = None               # ... and whether a frame has held it closely
        self.mop = None               # the patch being looked at after the loop

    def start(self):
        L = self.L
        if self.net.session is None or self.ring_world is None or L.fence is None or not L.park.ok:
            return False
        self.fence = np.asarray(L.fence, dtype=np.float64)
        self.ring = self.ring_world - np.asarray(L.park.off, dtype=np.float64)[None, :]
        if not bool(np.all(_clear(self.fence, self.ring, 8.0))):
            return False
        self.k_dock = int(np.argmin(np.hypot(*self.ring.T)))
        self.on = True
        return True

    # -------------------------------------------------------------- main loop

    def act(self, observation):
        L = self.L
        state = np.asarray(observation["state"], dtype=np.float64)
        self.n += 1
        heading = float(state[HEADING])
        if self.prev_heading is not None:
            self.turned += (heading - self.prev_heading + 180.0) % 360.0 - 180.0
        self.prev_heading = heading
        self.hist.append((self.n, heading, float(state[TILT])))
        del self.hist[:-25]
        phase = int(round(state[PHASE]))
        t = 390.0 - float(state[TIME_LEFT])
        action = np.zeros(ACTION_DIM, dtype=np.float32)
        action[THERMAL] = 1.0
        action[NIGHT_MODE] = 1.0
        if int(round(state[LASER_STATUS])) == LASER_NORMAL:
            p = np.asarray(state[LASER_PT], dtype=np.float64)
            L.park.calibrate(p, L._on_object(p[0], p[1]))
        try:
            self._see(observation, state, t)
        except Exception:  # noqa: BLE001 - a frame that cannot be read reports nothing
            self.queue = []
            if N_DEBUG:
                raise
        if phase == DOCKED:
            action[TAKE_OFF] = 0.0 if self.held[TAKE_OFF] > 0.5 else 1.0
        elif phase == FLYING:
            try:
                self._fly(state, action, t)
            except Exception:  # noqa: BLE001 - hover, and come home in time
                if N_DEBUG:
                    raise
                action[0:4] = 0.0
                if float(state[TIME_LEFT]) < 70.0:
                    action[RETURN_HOME] = 0.0 if self.held[RETURN_HOME] > 0.5 else 1.0
        if self.gate is None:
            action[THERMAL] = 0.0
            action[3] = 0.0
            self.tilt_cmd = -45.0
        action[GIMBAL] = float(np.clip(self.tilt_cmd / 90.0, -1.0, 1.0))
        self._report(action, state, t)
        self.held = action
        return action

    # -------------------------------------------------------------- flight

    def _move(self, action, h, to_go, speed):
        distance = float(np.hypot(*to_go))
        if distance < 1e-6:
            return
        east, north = to_go / distance * min(speed, distance)
        action[0] = np.clip((east * math.sin(h) + north * math.cos(h)) / MAX_HORIZONTAL_MPS, -1.0, 1.0)
        action[1] = np.clip((east * math.cos(h) - north * math.sin(h)) / MAX_HORIZONTAL_MPS, -1.0, 1.0)

    def _height(self, state, action, xy):
        vel = np.asarray(state[VELOCITY], dtype=np.float64)[:2]
        below = 0.5 * (float(self.L._ground(xy)[0]) + float(self.L._ground(xy + vel * 1.0)[0]))
        want = N_WATCH_M if (self.stage == "lighthouse" and self.gate is not None) else N_HEIGHT_M
        rise = below + want - float(state[HEIGHT])
        action[2] = np.clip(rise / (3.0 if rise >= 0.0 else 2.0), -1.0, 1.0)

    def _enter_loop(self, xy):
        ring = self.ring
        n = len(ring)
        k0 = int(np.argmin(np.hypot(*(ring - xy).T)))
        step = 1 if N_DIR >= 0 else -1
        order = [(k0 + step * i) % n for i in range(n + int(N_OVERLAP_M // 2.0) + 1)]
        self.path = ring[order]
        self.speeds = _n_speeds(self.path, N_SPEED)
        self.idx = 0
        self.stage = "loop"
        self.focus = None
        self.hole = None

    def _aim(self, state, action, h, target):
        """Turn the nose and the camera onto a point on the ground."""
        xy = np.asarray(state[POSITION], dtype=np.float64)
        d = np.asarray(target, dtype=np.float64)[:2] - xy
        want = math.atan2(d[0], d[1])
        err = (want - h + math.pi) % (2 * math.pi) - math.pi
        action[3] = float(np.clip(2.5 * math.degrees(err) / 90.0, -1.0, 1.0))
        z = float(self.L._ground(np.asarray(target, dtype=np.float64)[:2])[0]) + 0.9
        dep = math.degrees(math.atan2(float(state[HEIGHT]) - z, max(1.0, float(np.hypot(*d)))))
        self.tilt_cmd = float(np.clip(-dep, -60.0, -8.0))

    def _aim_point(self):
        """Where the camera is held: on the way in while it is watched, else on the figure looked at."""
        if N_CREW and self.men and self.stage == "lighthouse" and getattr(self, "xy_now", None) is not None:
            pts = self._crew_points()
            if pts:
                return self._crew_aim(self.xy_now, pts)
        if self.hole is not None:
            near = [tr["xy"] for tr in self.tracks if not tr["dead"] and self.tf - tr["t"] <= 1.5 and tr["sum_p"] > tr["sum_d"]
                    and float(np.hypot(*(tr["xy"] - self.hole["xy"]))) <= 22.0 and not tr["reported"]]
            if near:
                return 0.5 * (np.mean(np.asarray(near), axis=0) + self.hole["in"])
            return self.hole["in"]
        if self.focus is not None:
            tr = self._track(self.focus["tid"])
            if tr is not None:
                return tr["xy"]
        return None

    def _crew_base(self):
        """The crew's places: the way in while it is watched, and where each reported man was last seen."""
        base = [M["xy"] for M in self.men]
        if self.hole is not None:
            base.append(self.hole["xy"])
        return np.asarray(base, dtype=np.float64)

    def _crew_points(self):
        """What the camera keeps in view while a crew is about, most needed first: (rank, ground point)."""
        tf = self.tf
        base = self._crew_base()
        pts = []
        if self.focus is not None:
            tr = self._track(self.focus["tid"])
            if tr is not None:
                pts.append((0, tr["xy"]))
        for tr in self.tracks:
            if tr["dead"] or tf - tr["t"] > 4.0 or tr["sum_p"] <= tr["sum_d"] or tr["best"] < 0.5:
                continue
            if float(np.min(np.hypot(*(base - tr["xy"]).T))) > N_CREW_R_M:
                continue
            pts.append((1 if not tr["reported"] else 3, tr["xy"]))
        if self.hole is not None:
            pts.append((2, self.hole["in"]))
        for M in self.men:
            if M["tid"] is None and tf - M["t"] <= N_CREW_MEM_S:
                pts.append((4, M["xy"]))
        return pts

    def _crew_aim(self, xy, pts):
        """A ground point to aim at that keeps as many of the points in the picture as fit, the most needed first."""
        pts = sorted(pts, key=lambda q: q[0])
        width = math.radians(N_CREW_FOV)
        lo = hi = None
        ds = []
        for _rank, p in pts:
            d = float(np.hypot(*(p - xy)))
            if d < 3.0:
                continue
            b = math.atan2(float(p[0] - xy[0]), float(p[1] - xy[1]))
            if lo is None:
                lo = hi = b
                ds.append(d)
                continue
            rel = (b - lo + math.pi) % (2 * math.pi) - math.pi
            new_lo, new_hi = min(0.0, rel), max(hi - lo, rel)
            if new_hi - new_lo <= width:
                lo, hi = lo + new_lo, lo + new_hi
                ds.append(d)
        if lo is None:
            return None
        mid = 0.5 * (lo + hi)
        r = float(np.median(ds))
        return xy + r * np.array([math.sin(mid), math.cos(mid)])

    def _crew_open(self, xy, left):
        """An unreported man-like figure near the crew seen lately, and time to wait for it."""
        if not self.men or left < self._home_s(xy) + N_CREW_SPARE_S:
            return False
        tf = self.tf
        base = self._crew_base()
        for tr in self.tracks:
            if tr["reported"] or tf - tr["t"] > N_CREW_OPEN_S or tr["sum_p"] <= tr["sum_d"] or tr["best"] < 0.6 or tr["hits"] < 3:
                continue
            if float(np.min(np.hypot(*(base - tr["xy"]).T))) <= N_CREW_R_M:
                return True
        return False

    def _crew_station(self, xy):
        """Move the lighthouse station towards the crew when its middle is further than N_CREW_NEAR_M."""
        if N_CREW_NEAR_M <= 0.0 or self.anchor is None:
            return
        tf = self.tf
        pts = [tr["xy"] for tr in self.tracks if not tr["dead"] and tf - tr["t"] <= 4.0 and tr["sum_p"] > tr["sum_d"] and tr["best"] >= 0.5]
        base = self._crew_base()
        pts = [p for p in pts if float(np.min(np.hypot(*(base - p).T))) <= N_CREW_R_M]
        if not pts:
            return
        mid = np.mean(np.asarray(pts), axis=0)
        gap = float(np.hypot(*(mid - self.anchor)))
        if gap <= N_CREW_NEAR_M + 3.0:
            return
        want = N_CREW_NEAR_M
        if N_CREW_NEAR_EAR:
            want = max(want, self._safe_ground_m() + 1.0)
        if gap <= want + 3.0:
            return
        to = mid + (self.anchor - mid) / gap * want
        if not (bool(_inside(self.fence, to[None])[0]) and _line_clear(self.fence, xy, to)):
            return
        self.anchor = to
        self.anchor_idx = None
        self.anchor_dir = 0
        self.log.append(dict(t=round(tf, 1), what="crew near", to=[round(float(v), 1) for v in to], gap=round(gap, 1), want=round(want, 1)))

    def _track(self, tid):
        for tr in reversed(self.tracks):
            if tr["id"] == tid:
                return None if tr["dead"] else tr
        return None

    def _fly(self, state, action, t):
        xy = np.asarray(state[POSITION], dtype=np.float64)
        h = math.radians(float(state[HEADING]))
        left = float(state[TIME_LEFT])
        self.xy_now = xy
        if self.stage == "lighthouse" and N_CREW and self.men:
            self._crew_station(xy)
        if self.stage == "lighthouse":
            busy = self.hole is not None and self.tf - self.hole["fresh"] <= 3.0
            hold = N_CREW >= 2 and t >= N_LOOP_T and self._crew_open(xy, left)
            if hold and not self.crew_held:
                self.crew_held = True
                self.log.append(dict(t=round(self.tf, 1), what="crew hold", men=len(self.men)))
            if t >= N_LOOP_T and not (busy and t < N_LOOP_LATEST) and not hold:
                if self.crew_held:
                    self.log.append(dict(t=round(self.tf, 1), what="crew hold end", men=len(self.men), left=round(left, 1)))
                self._enter_loop(xy)
            else:
                # over the dock, turning; the camera looks far on most turns and near on the others. A figure found
                # is looked at until it is settled. A crew at the fence within earshot is given room: the lighthouse
                # moves along the loop until it is out of it, the camera still on them.
                if self.anchor is None:
                    self.anchor = np.zeros(2)
                aim = self._aim_point() if N_FIX else None
                if N_RETREAT:
                    pts = []
                    if self.hole is not None and not self.hole.get("stationed"):
                        pts.append(self.hole["xy"])
                        self.hole["stationed"] = True
                    if pts:
                        self._retreat(xy, np.asarray(pts, dtype=np.float64))
                to_go = self.anchor - xy
                dist = float(np.hypot(*to_go))
                if self.anchor_idx is not None and dist > 4.0:
                    # along the loop towards the new place
                    k = int(np.argmin(np.hypot(*(self.ring - xy).T)))
                    n = len(self.ring)
                    fwd = (self.anchor_idx - k) % n
                    step = self.anchor_dir if self.anchor_dir else (1 if fwd <= n - fwd else -1)
                    if 2 < (fwd if step > 0 else n - fwd) < n - 4:
                        to_go = self.ring[(k + 3 * step) % n] - xy
                        dist = max(dist, 6.0)
                self._move(action, h, to_go, min(MAX_HORIZONTAL_MPS, 0.8 * dist))
                self._height(state, action, xy)
                if aim is not None:
                    self._aim(state, action, h, aim)
                else:
                    action[3] = float(np.clip(N_LH_RATE / 90.0, -1.0, 1.0))
                    self.tilt_cmd = N_LH_TILTS[int(abs(self.turned) // 360.0) % len(N_LH_TILTS)]
                return
        last = len(self.path) - 1
        if self.stage == "loop":
            window = self.path[self.idx:self.idx + 12]
            self.idx += int(np.argmin(np.hypot(*(window - xy).T)))
            if self.idx >= last - 1 or left < self._home_s(xy):
                self.stage = "mop" if (N_MOP and self.idx >= last - 1 and self.cov is not None) else "home"
                if self.stage == "mop":
                    self.log.append(dict(t=round(self.tf, 1), what="mop start", left=int((~self.cov).sum()), cells=int(len(self.cov))))
            else:
                carrot = self.path[min(last, self.idx + 3)]
                d = self.path[min(last, self.idx + 4)] - self.path[max(0, self.idx - 1)]
                track = math.atan2(d[0], d[1])
                ph = (t / N_WEAVE_S) % 1.0
                tri = 4.0 * ph - 1.0 if ph < 0.5 else 3.0 - 4.0 * ph
                rate = (4.0 * N_WEAVE / N_WEAVE_S) * (1.0 if ph < 0.5 else -1.0)
                terr = (track + math.radians(N_WEAVE * tri) - h + math.pi) % (2 * math.pi) - math.pi
                action[3] = float(np.clip((rate + math.degrees(terr)) / 90.0, -1.0, 1.0))
                self.tilt_cmd = N_TILT
                aim = self._aim_point() if N_FIX else None
                if aim is not None:
                    self._aim(state, action, h, aim)
                speed = float(self.speeds[self.idx])
                if N_HOLD and self.hold_used < N_HOLD_S and self._slack_s(xy, left) > 15.0 and self._unsettled_ahead(xy):
                    speed = 0.0
                    self.hold_used += 0.1
                self._move(action, h, carrot - xy, speed)
                self._height(state, action, xy)
                return
        if self.stage == "mop":
            if self._mop(state, action, xy, h, left):
                return
            self.stage = "home"
            self.log.append(dict(t=round(self.tf, 1), what="mop end", left=int((~self.cov).sum())))
        # home: press return once the straight line to the dock stays inside the fence, else follow the loop round the
        # shorter way to its point nearest the dock
        if _line_clear(self.fence, xy, (0.0, 0.0)):
            action[RETURN_HOME] = 0.0 if self.held[RETURN_HOME] > 0.5 else 1.0
            return
        ring = self.ring
        n = len(ring)
        k = int(np.argmin(np.hypot(*(ring - xy).T)))
        fwd = (self.k_dock - k) % n
        step = 1 if fwd <= n - fwd else -1
        to_go = ring[(k + 3 * step) % n] - xy
        want = math.atan2(to_go[0], to_go[1])
        err = (want - h + math.pi) % (2 * math.pi) - math.pi
        action[3] = float(np.clip(TURN_GAIN * math.degrees(err) / 90.0, -1.0, 1.0))
        self._move(action, h, to_go, MAX_HORIZONTAL_MPS)
        self._height(state, action, xy)
        self.tilt_cmd = N_TILT

    def _lay_cells(self):
        """The park in 2 m cells inside the fence, each on the surveyed ground, with the ground's normal there."""
        f = self.fence
        gx = np.arange(float(f[:, 0].min()) + 1.0, float(f[:, 0].max()), 2.0)
        gy = np.arange(float(f[:, 1].min()) + 1.0, float(f[:, 1].max()), 2.0)
        u, v = np.meshgrid(gx, gy)
        pts = np.column_stack([u.ravel(), v.ravel()])
        pts = pts[np.asarray(_inside(f, pts), dtype=bool)]
        hgt = self.L.park.heights
        z = np.asarray(hgt(pts), dtype=np.float64)
        dx = (np.asarray(hgt(pts + [1.0, 0.0]), dtype=np.float64) - np.asarray(hgt(pts - [1.0, 0.0]), dtype=np.float64)) / 2.0
        dy = (np.asarray(hgt(pts + [0.0, 1.0]), dtype=np.float64) - np.asarray(hgt(pts - [0.0, 1.0]), dtype=np.float64)) / 2.0
        up = np.column_stack([-dx, -dy, np.ones(len(pts))])
        self.cells = np.column_stack([pts, z])
        self.cell_up = up / np.linalg.norm(up, axis=1)[:, None]
        self.cov = np.zeros(len(pts), dtype=bool)

    def _mark(self, pose, hag):
        """Keep the book of searched cells as the simulator does (coverage.py), a little stricter: the frame's edge
        strip does not count, nor a frame from above 19.8 m, and a pixel may span N_MOP_PIXEL_M of ground."""
        if self.cells is None:
            self._lay_cells()
        if not 2.0 < hag <= 19.8:
            return
        off = self.cells - pose.eye
        depth = off @ pose.fwd
        half_up = math.tan(math.radians(THERMAL_VFOV_DEG) / 2.0)
        half_across = half_up * N_W / N_H
        ahead = depth > 0.5
        safe = np.where(ahead, depth, 1.0)
        held = ahead & (np.abs(off @ pose.right) <= 0.94 * half_across * safe) & (np.abs(off @ pose.up) <= 0.94 * half_up * safe)
        dist = np.sqrt(np.einsum("ij,ij->i", off, off))
        facing = -np.einsum("ij,ij->i", off, self.cell_up) / np.maximum(dist, 1e-9)
        pitch = 2.0 * half_up / N_H
        area = (safe * pitch) ** 2 * (safe / np.maximum(dist, 1e-9)) / np.maximum(facing, 1e-9)
        self.cov |= held & (facing > 0.0) & (np.sqrt(area) <= N_MOP_PIXEL_M)

    def _mop_home_s(self, xy):
        """Seconds to keep for the way home from a place during the mop-up."""
        if float(np.hypot(*xy)) <= N_MOP_REACH_M + 6.0 and _line_clear(self.fence, xy, (0.0, 0.0)):
            return N_MOP_HOME0 + N_MOP_HOME1 * float(np.hypot(*xy))
        return self._home_s(xy) + N_MOP_SPARE_S

    def _mop_pick(self, xy, left):
        """The patch of unsearched cells worth the most for the time it takes, among those the time allows: its cells,
        where to look at it from, and until when."""
        todo = np.flatnonzero(~self.cov)
        if len(todo) < N_MOP_MIN:
            return None
        P = self.cells[todo, :2]
        best = None
        for i in range(0, len(todo), max(1, len(todo) // 60)):
            near = np.hypot(*(P - P[i]).T) <= N_MOP_PATCH_M
            n = int(near.sum())
            if n < N_MOP_MIN:
                continue
            c = P[near].mean(axis=0)
            gap = float(np.hypot(*(c - xy)))
            at = xy.copy() if gap <= N_MOP_VIEW_M + 3.0 else c + (xy - c) / gap * N_MOP_VIEW_M
            go = float(np.hypot(*(at - xy)))
            if go > 1.0 and not (_line_clear(self.fence, xy, at) and bool(_inside(self.fence, at[None])[0])):
                continue
            if float(np.hypot(*at)) > N_MOP_REACH_M:
                continue
            need = go / 4.2 + 4.0
            if left - need < self._mop_home_s(at):
                continue
            worth = n / (need + 3.0)
            if best is None or worth > best[0]:
                best = (worth, todo[near], at, need, n)
        if best is None:
            return None
        self.log.append(dict(t=round(self.tf, 1), what="mop", cells=best[4], at=[round(float(v), 1) for v in best[2]], need=round(best[3], 1)))
        return dict(idx=best[1], at=best[2], until=self.tf + best[3] + N_MOP_LOOK_S, n=best[4])

    def _mop(self, state, action, xy, h, left):
        """After the loop: fly to a patch of cells no frame has held closely and look at what is left of it; True while
        there is a patch and the time for it."""
        M = self.mop
        if M is not None:
            rest = M["idx"][~self.cov[M["idx"]]]
            if self.tf > M["until"] or len(rest) < max(1, N_MOP_MIN // 2):
                M = self.mop = None
        if left < self._mop_home_s(xy):
            self.mop = None
            return False
        if M is None:
            M = self.mop = self._mop_pick(xy, left)
            if M is None:
                return False
            rest = M["idx"]
        to_go = M["at"] - xy
        dist = float(np.hypot(*to_go))
        if dist > 1.0:
            self._move(action, h, to_go, min(MAX_HORIZONTAL_MPS, 0.8 * dist))
        self._height(state, action, xy)
        self._aim(state, action, h, self.cells[rest, :2].mean(axis=0))
        return True

    def _slack_s(self, xy, left):
        """Seconds to spare if the rest of the loop is flown at its usual pace and the drone then goes home."""
        last = len(self.path) - 1
        rest = 2.0 * max(0, last - self.idx)
        return left - rest / 3.8 - self._home_s(self.path[last])

    def _home_s(self, xy):
        """Seconds to be back in the dock from here: round the loop the shorter way to its point nearest the dock (the
        return is pressed sooner, wherever the straight line home is clear), then the dock's own return and landing,
        which takes 13 s and a third of a second per metre."""
        ring = self.ring
        n = len(ring)
        k = int(np.argmin(np.hypot(*(ring - xy).T)))
        fwd = (self.k_dock - k) % n
        along = 2.0 * min(fwd, n - fwd) + float(np.hypot(*(ring[k] - xy)))
        return along / 4.3 + 20.0 + 0.33 * float(np.hypot(*ring[self.k_dock])) + N_HOME_MARGIN_S

    def _safe_ground_m(self):
        """Ground distance beyond which no man hears the drone at its height."""
        return math.sqrt(max(1.0, N_SAFE_M ** 2 - (N_HEIGHT_M - N_EAR_M) ** 2))

    def _fence_dir(self, xy):
        """The fence line nearest a place: the point on it and the unit direction into the park there."""
        f = self.fence
        best = None
        for p, q in zip(f, np.roll(f, -1, axis=0)):
            pq = q - p
            u = min(1.0, max(0.0, float((xy - p) @ pq) / max(1e-9, float(pq @ pq))))
            at = p + pq * u
            d = float(np.hypot(*(at - xy)))
            if best is None or d < best[0]:
                best = (d, at, pq / max(1e-9, float(np.hypot(*pq))))
        _d, at, along = best
        inward = np.array([-along[1], along[0]])
        if float(self.L._inside_by(at + inward * 3.0)) < 0.0:
            inward = -inward
        return at, inward

    def _retreat(self, xy, men):
        """Men at the fence: watch their way in from where they cannot hear the drone, near enough for a man to be
        reported, and from the side: looking along the fence, a man's place across the fence line is sure to a few
        decimetres and the men of a crew come through apart in the picture. Men still outside hear nothing, so the
        way there may pass them, straight if that stays inside the fence, else along the loop; once the first man may
        be through, a way that passes within earshot costs."""
        safe = self._safe_ground_m()
        H = np.asarray(men[0], dtype=np.float64)
        _at, inward = self._fence_dir(H)
        ring = self.ring
        n = len(ring)
        k0 = int(np.argmin(np.hypot(*(ring - xy).T)))
        gap = np.hypot(*(ring - H).T)
        t_free = max(17.0, self.hole["t0"] + 8.0) if self.hole is not None else 17.0

        def worth(p, g, route):
            los = H - p
            los = los / max(1e-6, float(np.hypot(*los)))
            ang = math.degrees(math.acos(min(1.0, abs(float(los @ inward)))))
            d = np.hypot(*np.diff(route, axis=0).T) if len(route) > 1 else np.zeros(0)
            cost = float(d.sum())
            u = min(ang, N_SIDE_DEG) - N_SIDE_COST * cost - 1.0 * max(0.0, g - 64.0)
            if N_DEP_GAIN > 0.0:
                u += N_DEP_GAIN * min(N_DEP_CAP, self._look_down(p, H, g))
            if len(route) > 1:
                near = np.flatnonzero(np.hypot(*(route - H).T) < safe - 1.0)
                if len(near) and self.tf + float(d[:near[-1]].sum()) / MAX_HORIZONTAL_MPS > t_free:
                    u -= N_EAR_COST
            return u, ang, cost

        here = float(np.hypot(*(xy - H)))
        best = None
        if safe + 1.0 <= here <= N_STATION_MAX_M:
            u, ang, cost = worth(xy, here, xy[None])
            best = (u, None, None, 0, ang, cost)
        for k in np.flatnonzero((gap >= safe + 1.5) & (gap <= N_STATION_MAX_M - 1.5)):
            k = int(k)
            fwd = (k - k0) % n
            routes = []
            if _line_clear(self.fence, xy, ring[k]):
                m = max(2, int(float(np.hypot(*(ring[k] - xy))) / 3.0) + 1)
                routes.append((None, 0, np.linspace(xy, ring[k], m)))
            routes.append((k, 1, np.vstack([xy[None], ring[[(k0 + i) % n for i in range(fwd + 1)]]])))
            routes.append((k, -1, np.vstack([xy[None], ring[[(k0 - i) % n for i in range(n - fwd + 1)]]])))
            for idx, way, route in routes:
                u, ang, cost = worth(ring[k], float(gap[k]), route)
                if cost <= N_STATION_GO_M and (best is None or u > best[0]):
                    best = (u, k, idx, way, ang, cost)
        if best is None or best[1] is None:
            if best is not None:
                self.log.append(dict(t=round(self.tf, 1), what="stay", gap=round(here, 1), angle=round(best[4]),
                                     down=round(self._look_down(xy, H, here), 1)))
            return
        self.anchor = ring[best[1]].copy()
        self.anchor_idx = best[2]
        self.anchor_dir = best[3]
        self.log.append(dict(t=round(self.tf, 1), what="retreat", to=[round(float(v), 1) for v in self.anchor], near=round(here, 1),
                             go=round(best[5], 1), straight=best[2] is None, gap=round(float(gap[best[1]]), 1),
                             angle=round(best[4]), way=best[3], down=round(self._look_down(self.anchor, H, float(gap[best[1]])), 1)))

    def _look_down(self, p, H, g):
        """Degrees a camera at the watching height over p looks down on a man standing at H, g metres away over the ground."""
        return math.degrees(math.atan2(float(self.L._ground(np.asarray(p, dtype=np.float64))[0]) + N_WATCH_M
                                       - float(self.L._ground(np.asarray(H, dtype=np.float64))[0]) - 0.9, max(1.0, g)))

    def _unsettled_ahead(self, xy):
        """A man not yet reported, inside (or about to be), near enough to hear the drone soon."""
        safe = self._safe_ground_m()
        for tr in self.tracks:
            if tr["dead"] or tr["reported"] or self.tf - tr["t"] > 4.0 or tr["hits"] < 1 or tr["sum_p"] <= 2.0 * tr["sum_d"]:
                continue
            d = float(np.hypot(*(tr["xy"] - xy)))
            if 12.0 < d < safe and tr["inb"] > -3.0 and ((tr["entry"] and tr["out_n"] >= 2) or not self._explained(tr, tr["xy"], d, self.tf)):
                return True
        return False

    # -------------------------------------------------------------- perception

    def _pose(self, state, age):
        age = max(0.0, min(0.6, age))
        vel = np.asarray(state[VELOCITY], dtype=np.float64)
        eye = np.array([state[0], state[1], state[HEIGHT]], dtype=np.float64) - vel * age
        k = self.n - age * 10.0
        hist = self.hist
        heading, tilt = hist[-1][1], hist[-1][2]
        if k <= hist[0][0]:
            heading, tilt = hist[0][1], hist[0][2]
        else:
            for (n0, h0, t0), (n1, h1, t1) in zip(hist[:-1], hist[1:]):
                if n0 <= k <= n1:
                    f = (k - n0) / max(1e-6, n1 - n0)
                    heading = h0 + ((h1 - h0 + 180.0) % 360.0 - 180.0) * f
                    tilt = t0 + (t1 - t0) * f
                    break
        return Pose(eye, heading, tilt)

    def _see(self, observation, state, t):
        age = float(state[FRAME_AGE])
        new = self.last_age is None or age < self.last_age - 1e-6
        self.last_age = age
        if (new and self.gate is None and int(round(state[FEED])) == 0 and int(round(state[PHASE])) >= 1
                and float(state[HEIGHT]) - float(self.L._ground(np.asarray(state[POSITION], dtype=np.float64))[0]) >= 12.0):
            self.gate_stats.append(float(np.mean(np.asarray(observation["rgb"])[::4, ::4])))
            if len(self.gate_stats) >= N_GATE_FRAMES:
                self.gate = float(np.median(self.gate_stats)) < N_GATE
                self.handback = not self.gate
                self.log.append(dict(t=round(t, 1), what="gate", level=round(float(np.median(self.gate_stats)), 4), dark=bool(self.gate)))
        if not new or int(round(state[FEED])) != 1:
            return
        self.frame_id += 1
        self.queue = []
        L = self.L
        pose = self._pose(state, age)
        tf = t - age
        self.tf = tf
        self.eye = pose.eye
        hag = float(pose.eye[2]) - float(L._ground(pose.eye[:2])[0])
        if N_MOP:
            self._mark(pose, hag)
        seen = []
        for c, s, x0, y0, x1, y1 in self.net(observation["thermal"]):
            if c > 1 or s < N_CAND:
                continue
            lift = 0.9 if c == 0 else 0.3
            ray = pose.ray((x0 + x1) / 2.0, (y0 + y1) / 2.0, N_W, N_H, THERMAL_VFOV_DEG)
            xy = L._hit(pose.eye, ray, lift=lift, reach=180.0)
            if xy is None:
                continue
            xy = np.asarray(xy, dtype=np.float64)
            r = float(np.linalg.norm(np.array([xy[0], xy[1], float(L._ground(xy)[0]) + lift]) - pose.eye))
            dep = math.asin(min(1.0, max(0.0, -float(ray[2]))))
            hm = (float(y1) - float(y0)) * N_PIX * r / max(0.3, math.cos(dep))
            inb = float(L._inside_by(xy))
            g = xy - pose.eye[:2]
            rg = float(np.hypot(*g))
            g = g / max(1e-6, rg)
            dl = N_ALONG_M + N_ALONG_R * rg
            ends = (inb, float(L._inside_by(xy - g * dl)), float(L._inside_by(xy + g * dl)))
            lo, hi = min(ends), max(ends)
            if c == 0:
                # the same figure placed by its feet: right for a man crouching or stooping, whose middle is lower
                # than a standing man's, and too far for one whose legs are hidden. The two places bound where he is.
                foot = L._hit(pose.eye, pose.ray((x0 + x1) / 2.0, float(y1), N_W, N_H, THERMAL_VFOV_DEG), lift=0.05, reach=180.0)
                if foot is not None:
                    foot = np.asarray(foot, dtype=np.float64)
                    fin = float(L._inside_by(foot))
                    lo, hi = min(lo, fin), max(hi, fin)
                    if hm < N_TALL_M:
                        xy, inb = foot, fin
                        r = float(np.linalg.norm(np.array([xy[0], xy[1], float(L._ground(xy)[0]) + 0.5]) - pose.eye))
            seen.append(dict(c=int(c), s=float(s), box=(float(x0), float(y0), float(x1), float(y1)), xy=xy, r=r, dep=dep,
                             tr=None, other=0.0, hm=hm, inb=inb, in_lo=lo, in_hi=hi, why=None, g=g))
        # one object found as both a person and a dog: keep the surer, remember the other's score
        seen.sort(key=lambda o: -o["s"])
        kept = []
        for o in seen:
            twin = next((q for q in kept if _iou(q["box"], o["box"]) > 0.45), None)
            if twin is None:
                kept.append(o)
            elif twin["c"] != o["c"]:
                twin["other"] = max(twin["other"], o["s"])
        for o in kept:
            o["p"], o["d"] = (o["s"], o["other"]) if o["c"] == 0 else (o["other"], o["s"])
        self._associate(kept, tf)
        self._ledger(kept, tf)
        self._choose(kept, tf, hag)
        if N_FIX:
            self._attend(kept, tf)
        if N_DEBUG and len(self.frame_log) < 1600:
            self.frame_log.append(dict(t=round(tf, 2), eye=[round(float(v), 2) for v in pose.eye], hag=round(hag, 1),
                                       heading=round(float(math.degrees(math.atan2(pose.fwd[0], pose.fwd[1]))), 1),
                                       tilt=round(float(math.degrees(math.asin(pose.fwd[2]))), 1), stage=self.stage,
                                       focus=None if self.focus is None else self.focus["tid"], hole=self.hole is not None,
                                       dets=[[o["c"], round(o["s"], 2)] + [round(v, 1) for v in o["box"]]
                                             + [round(float(o["xy"][0]), 1), round(float(o["xy"][1]), 1), round(o["r"], 1),
                                                o["tr"]["id"] if o["tr"] else -1, round(o["other"], 2), o["why"],
                                                round(o["hm"], 2), round(o["inb"], 1), round(o["in_lo"], 1), round(o["in_hi"], 1)] for o in kept]))

    def _associate(self, seen, tf):
        """Follow each figure from frame to frame: a track is one figure seen again within a few seconds, a step away."""
        if N_TRK:
            return self._associate2(seen, tf)
        live = [tr for tr in self.tracks if not tr["dead"]]
        pairs = []
        for i, o in enumerate(seen):
            for k, tr in enumerate(live):
                dt = max(0.0, tf - tr["t"])
                at = tr["xy"] + tr["vel"] * dt if dt <= N_CHAIN_S else tr["xy"]
                gate = min(N_GATE_MAX, N_GATE_M + N_GATE_R * o["r"] + N_GATE_V * dt)
                e = o["xy"] - at
                al = abs(float(e @ o["g"]))
                ac = abs(float(e[0] * o["g"][1] - e[1] * o["g"][0]))
                if al <= gate and ac <= N_SIDE_GATE_M + N_SIDE_GATE_R * o["r"] + N_GATE_V * dt:
                    pairs.append((math.hypot(ac / (0.3 + 0.004 * o["r"]), al / (1.0 + 0.015 * o["r"])), i, k))
        pairs.sort()
        used_o, used_t = set(), set()
        for d, i, k in pairs:
            if i in used_o or k in used_t:
                continue
            used_o.add(i)
            used_t.add(k)
            tr, o = live[k], seen[i]
            dt = tf - tr["t"]
            step = float(np.hypot(*(o["xy"] - tr["xy"])))
            if dt > N_CHAIN_S:
                tr["trail"] = []
                tr["vel"] = np.zeros(2)
            elif dt > 0.2:
                v = (o["xy"] - tr["xy"]) / dt
                sp = float(np.hypot(*v))
                if sp > 7.0:
                    v = v * (7.0 / sp)
                tr["vel"] = 0.5 * (tr["vel"] + v)
            e = o["xy"] - tr["xy"]
            if (dt > N_ENTRY_GAP_S or step > 1.5 + N_GATE_R * o["r"] + 2.5 * dt
                    or abs(float(e[0] * o["g"][1] - e[1] * o["g"][0])) > N_SIDE_GATE_M + N_SIDE_GATE_R * o["r"] + 2.2 * dt):
                tr["entry"] = False                 # not followed without a break: no longer known to have come in
                if tr.get("notmen"):
                    tr["notmen"] = set()
                if N_REARM:
                    tr["out_n"] = 0
            tr["xy"] = o["xy"].copy()
            tr["t"] = tf
            tr["trail"].append((tf, o["xy"].copy()))
            del tr["trail"][:-12]
            self._evidence(tr, o)
            o["tr"] = tr
        for i, o in enumerate(seen):
            if i in used_o:
                continue
            tr = dict(id=self.next_id, xy=o["xy"].copy(), t=tf, born=tf, trail=[(tf, o["xy"].copy())], vel=np.zeros(2), hits=0,
                      tall=0, sum_p=0.0, sum_d=0.0, best=0.0, reported=False, rep_t=None, dead=False, man=None,
                      inb=o["inb"], born_in=o["inb"], out_n=0, entry=True, cool=0.0, rec=[], lo_now=-9.0, lo_prev=-9.0)
            self.next_id += 1
            self._evidence(tr, o)
            self.tracks.append(tr)
            o["tr"] = tr
        for tr in self.tracks:
            if not tr["dead"] and tf - tr["t"] > (N_CHAIN_S if tr["reported"] else N_TRACK_GAP_S):
                tr["dead"] = True
        if len(self.tracks) > 400:
            self.tracks = [tr for tr in self.tracks if not tr["dead"]]

    @staticmethod
    def _best_joining(cost, dets, trks):
        """The cheapest joining of some detections to some tracks (each at most once), most joined first. Worked out
        over the sets of tracks already taken, so a knot of six figures and seven tracks costs a few milliseconds."""
        bit = {k: 1 << j for j, k in enumerate(trks)}
        dp = {0: (0, 0.0, ())}
        for i in dets:
            nxt = {}
            for mask, (n, neg, got) in dp.items():
                old = nxt.get(mask)
                if old is None or (n, neg) > old[:2]:
                    nxt[mask] = (n, neg, got)
                for k in trks:
                    c = cost.get((i, k))
                    if c is None or mask & bit[k]:
                        continue
                    m2 = mask | bit[k]
                    old = nxt.get(m2)
                    if old is None or (n + 1, neg - c) > old[:2]:
                        nxt[m2] = (n + 1, neg - c, got + ((i, k),))
            dp = nxt
        return dict(max(dp.values(), key=lambda v: v[:2])[2])

    @staticmethod
    def _best_joining_b(cost, dets, trks, bonus):
        """The joining of some detections to some tracks (each at most once) with the highest sum of bonus - cost."""
        bit = {k: 1 << j for j, k in enumerate(trks)}
        dp = {0: (0.0, ())}
        for i in dets:
            nxt = {}
            for mask, (val, got) in dp.items():
                old = nxt.get(mask)
                if old is None or val > old[0]:
                    nxt[mask] = (val, got)
                for k in trks:
                    c = cost.get((i, k))
                    if c is None or mask & bit[k] or c >= bonus[k]:
                        continue
                    m2 = mask | bit[k]
                    v2 = val + bonus[k] - c
                    old = nxt.get(m2)
                    if old is None or v2 > old[0]:
                        nxt[m2] = (v2, got + ((i, k),))
            dp = nxt
        return dict(max(dp.values(), key=lambda v: v[0])[1])

    def _forecast(self, tr, tf):
        dt = max(0.0, tf - tr["t"])
        return tr["xy"] + tr["vel"] * min(dt, N_COAST_S)

    def _associate2(self, seen, tf):
        """The joint tracker: every track is looked for where its own speed would have taken it, and the frame's
        figures are joined to the tracks all at once, the cheapest way."""
        live = [tr for tr in self.tracks if not tr["dead"]]
        cost = {}
        for i, o in enumerate(seen):
            for k, tr in enumerate(live):
                dt = max(0.0, tf - tr["t"])
                gate = min(N_GATE_MAX, N_GATE_M + N_GATE_R * o["r"] + N_GATE_V * dt)
                e = o["xy"] - self._forecast(tr, tf)
                al = abs(float(e @ o["g"]))
                ac = abs(float(e[0] * o["g"][1] - e[1] * o["g"][0]))
                if al <= gate and ac <= N_SIDE_GATE_M + N_SIDE_GATE_R * o["r"] + N_GATE_V * dt:
                    cost[(i, k)] = math.hypot(ac / (0.3 + 0.004 * o["r"]), al / (1.0 + 0.015 * o["r"]))
        # the joining is worked out one knot of figures and tracks at a time
        join = {}
        todo_o = set(i for i, _k in cost)
        while todo_o:
            dets, trks, edge = [todo_o.pop()], [], None
            grew = True
            while grew:
                grew = False
                for (i, k) in cost:
                    if i in dets and k not in trks:
                        trks.append(k)
                        grew = True
                    if k in trks and i not in dets:
                        dets.append(i)
                        todo_o.discard(i)
                        grew = True
            if N_JOIN_B > 0.0:
                bonus = {k: (N_JOIN_B_REP if (N_JOIN_B_REP >= 0.0 and live[k]["reported"]) else N_JOIN_B) for k in trks}
            if len(dets) <= 6 and len(trks) <= 7:
                if N_JOIN_B > 0.0:
                    join.update(self._best_joining_b(cost, sorted(dets), sorted(trks), bonus))
                else:
                    join.update(self._best_joining(cost, sorted(dets), sorted(trks)))
            else:
                used = set()
                for c, i, k in sorted((c, i, k) for (i, k), c in cost.items() if i in dets):
                    if N_JOIN_B > 0.0 and c >= bonus[k]:
                        continue
                    if i not in join and k not in used:
                        join[i] = k
                        used.add(k)
        taken = set(join.values())
        for i, k in join.items():
            tr, o = live[k], seen[i]
            # another track that would have had this figure, and has none: one man behind the other
            rivals = [k2 for k2 in range(len(live)) if k2 != k and k2 not in taken and (i, k2) in cost
                      and tf - live[k2]["t"] <= N_MIX_KEEP_S]
            dt = tf - tr["t"]
            step = float(np.hypot(*(o["xy"] - tr["xy"])))
            e = o["xy"] - tr["xy"]
            broken = (dt > N_ENTRY_GAP_S or step > 1.5 + N_GATE_R * o["r"] + 2.5 * dt
                      or abs(float(e[0] * o["g"][1] - e[1] * o["g"][0])) > N_SIDE_GATE_M + N_SIDE_GATE_R * o["r"] + 2.2 * dt)
            if rivals:
                for k2 in rivals:
                    live[k2]["mix"] = tf
                    live[k2]["mix_with"] = tr["id"]
                tr["mix"] = tf
                if any(live[k2]["hits"] >= N_MIXED_HITS and live[k2]["sum_p"] > 2.0 * live[k2]["sum_d"]
                       and tf - live[k2]["t"] <= N_MIXED_S for k2 in rivals):
                    o["mixed"] = True              # two men in one box: whom a report of it would count for is not known
            # out of a meeting: was there enough to choose between the two ways of joining?
            was = tr.get("mix")
            if was is not None and not rivals and tf - was <= N_MIX_KEEP_S and tr.get("mix_open", True):
                other = [(i2, k2) for i2, k2 in join.items() if k2 != k and live[k2].get("mix") is not None
                         and tf - live[k2]["mix"] <= N_MIX_KEEP_S and (i, k2) in cost and (i2, k) in cost]
                if other:
                    i2, k2 = other[0]
                    margin = cost[(i, k2)] + cost[(i2, k)] - cost[(i, k)] - cost[(i2, k2)]
                    for t2 in (tr, live[k2]):
                        t2["mix_open"] = False
                        t2["mix_n"] = t2.get("mix_n", 0) + 1
                        if margin < N_MIX_MARGIN:
                            t2["unsure"] = tf
                            if not t2["reported"]:
                                t2["entry"] = False
                                t2["notmen"] = set()
                                if N_REARM:
                                    t2["out_n"] = 0
            if rivals:
                tr["mix_open"] = True
            if broken and not rivals and (was is None or tf - was > N_MIX_KEEP_S):
                tr["entry"] = False
                if tr.get("notmen"):
                    tr["notmen"] = set()
                if N_REARM:
                    tr["out_n"] = 0
            tr["xy"] = o["xy"].copy()
            tr["t"] = tf
            if dt > N_COAST_S:
                tr["trail"] = []
            tr["trail"].append((tf, o["xy"].copy()))
            del tr["trail"][:-12]
            if not rivals:
                # its speed: the straight line through the last seconds of its trail
                pts = [(t0, p) for t0, p in tr["trail"] if tf - t0 <= N_VEL_S]
                if len(pts) >= 3 and pts[-1][0] - pts[0][0] >= 0.9:
                    ts = np.array([t0 for t0, _p in pts]) - tf
                    ps = np.asarray([p for _t0, p in pts])
                    tm = ts - ts.mean()
                    v = (tm[:, None] * (ps - ps.mean(axis=0))).sum(axis=0) / max(1e-6, float((tm * tm).sum()))
                    sp = float(np.hypot(*v))
                    tr["vel"] = v if sp <= N_VEL_MAX else np.zeros(2)
                else:
                    tr["vel"] = np.zeros(2)
            self._evidence(tr, o)
            o["tr"] = tr
        for i, o in enumerate(seen):
            if i in join:
                continue
            tr = dict(id=self.next_id, xy=o["xy"].copy(), t=tf, born=tf, trail=[(tf, o["xy"].copy())], vel=np.zeros(2), hits=0,
                      tall=0, sum_p=0.0, sum_d=0.0, best=0.0, reported=False, rep_t=None, dead=False, man=None,
                      inb=o["inb"], born_in=o["inb"], out_n=0, entry=True, cool=0.0, rec=[], lo_now=-9.0, lo_prev=-9.0)
            self.next_id += 1
            self._evidence(tr, o)
            self.tracks.append(tr)
            o["tr"] = tr
        for tr in self.tracks:
            if tr["dead"]:
                continue
            keep = N_CHAIN_S if tr["reported"] else N_TRACK_GAP_S
            if tr.get("mix") is not None and tf - tr["mix"] <= 1.1:
                keep = max(keep, N_MIX_KEEP_S)
            if tf - tr["t"] > keep:
                tr["dead"] = True
        if len(self.tracks) > 400:
            self.tracks = [tr for tr in self.tracks if not tr["dead"]]

    @staticmethod
    def _evidence(tr, o):
        p, d = o["p"], o["d"]
        tr["sum_p"] += p
        tr["sum_d"] += d
        tr["inb"] = o["inb"]
        if p >= 0.5 and p > d:
            tr["hits"] += 1
        if p >= N_SURE_P and d <= 0.1 and o["hm"] >= N_TALL_M:
            tr["tall"] += 1
        if p >= 0.4 and p > d and (o["inb"] <= -N_OUT_MID if N_OUT_MID > 0.0 else o["in_hi"] <= -N_OUT_M):
            tr["out_n"] += 1
            if N_REARM and not tr["entry"] and not tr["reported"]:
                tr["entry"], tr["out_n"], tr["born_in"] = True, 1, o["inb"]
        if o["c"] == 0 and o["s"] >= N_REP_LO - 0.05:
            tr["near_sure"] = tr.get("near_sure", 0) + 1
        tr["rec"].append((p, d))
        del tr["rec"][:-6]
        tr["lo_prev"], tr["lo_now"] = tr["lo_now"], o["in_lo"]
        tr["mid_prev"], tr["mid_now"] = tr.get("mid_now", -9.0), o["inb"]
        tr["best"] = max(tr["best"], p)

    @staticmethod
    def _slow(tr):
        """Followed long enough to know this figure is walking, not running."""
        trail = tr["trail"]
        if len(trail) < 3 or trail[-1][0] - trail[0][0] < N_SLOW_S:
            return False
        k = 0
        while trail[-1][0] - trail[k + 1][0] >= N_SLOW_S:
            k += 1
        return float(np.hypot(*(trail[-1][1] - trail[k][1]))) / (trail[-1][0] - trail[k][0]) < N_SLOW_MPS

    def _ledger(self, seen, tf):
        """Keep each reported man's place while he is followed frame to frame; take him up again where he stood."""
        for o in seen:
            tr = o["tr"]
            if tr is None or tr["man"] is None or o["p"] < 0.3 or o["p"] <= o["d"]:
                continue
            M = self.men[tr["man"]]
            dt = tf - M["t"]
            if dt <= N_CHAIN_S and float(np.hypot(*(o["xy"] - M["xy"]))) <= N_GATE_M + N_GATE_R * o["r"] + 2.5 * dt:
                M["xy"], M["t"] = o["xy"].copy(), tf
                if o["p"] >= N_SURE_P and o["p"] > 2.0 * o["d"]:
                    M["seen"] = self.frame_id
        for M in self.men:
            if M["tid"] is not None and self._track(M["tid"]) is None:
                M["tid"] = None
        if N_COVIS:
            known = [o for o in seen if o["tr"] is not None and o["tr"]["reported"] and o["tr"]["man"] is not None
                     and o["p"] >= 0.5 and o["p"] > 2.0 * o["d"] and (N_COVIS >= 2 or not o["tr"].get("again"))]
            for q in seen:
                tr = q["tr"]
                if tr is None or tr["reported"] or q["p"] < 0.4 or q["p"] <= q["d"]:
                    continue
                for o in known:
                    a, b = o["box"], q["box"]
                    if max(a[0], b[0]) - min(a[2], b[2]) >= N_COVIS_GAP_PX or max(a[1], b[1]) - min(a[3], b[3]) >= N_COVIS_GAP_PX:
                        tr.setdefault("notmen", set()).add(o["tr"]["man"])
        # a reported man lost from sight, and a sure figure standing where he stood with nobody else about: him
        for o in seen:
            tr = o["tr"]
            if tr is None or tr["reported"] or o["p"] < 0.7 or o["d"] > 0.1 or tr["out_n"] > 0:
                continue
            near = [M for M in self.men if M["tid"] is None
                    and float(np.hypot(*(o["xy"] - M["xy"]))) <= 2.5 + 0.02 * o["r"] + 0.3 * min(20.0, tf - M["t"])]
            if len(near) != 1:
                continue
            if any(q is not o and q["p"] >= 0.3 and float(np.hypot(*(q["xy"] - o["xy"]))) <= 8.0 for q in seen):
                continue
            M = near[0]
            tr["reported"], tr["rep_t"], tr["man"] = True, M["rep_t"], M["id"]
            tr["again"] = True
            M["tid"] = tr["id"]
            if N_AGREF and float(np.hypot(*(o["xy"] - M["xy"]))) <= N_AGREF_M:
                M["xy"], M["t"] = o["xy"].copy(), tf
                M["seen"] = self.frame_id
            self.log.append(dict(t=round(tf, 1), what="again", man=M["id"], track=tr["id"]))

    def _explained(self, tr, xy, r, tf):
        """Whether a reported man can be the figure at xy: one not in this frame elsewhere, near enough to have walked
        here (or run, unless the figure has been followed walking)."""
        v = N_V_WALK if self._slow(tr) else N_V_RUN
        notmen = tr.get("notmen") or ()
        for M in self.men:
            if M["tid"] == tr["id"]:
                return True
            if M["seen"] == self.frame_id or M["id"] in notmen:
                continue
            if float(np.hypot(*(xy - M["xy"]))) <= N_REACH_M + N_REACH_R * r + v * max(0.0, tf - M["t"]):
                return True
        return False

    def _one_more(self, o, seen, tf):
        """More sure standing figures in this frame than reported men who can be among them, and this one came in at
        the fence: a new man."""
        tr = o["tr"]
        if not (tr["entry"] and tr["born_in"] <= 3.0):
            return False
        figs = [q for q in seen if q["tr"] is not None
                and ((q["p"] >= N_SURE_P and q["p"] > 2.0 * q["d"] and q["hm"] >= 1.0)
                     or (N_ONEM and q["tr"]["reported"] and q["tr"]["man"] is not None and max(q["p"], q["d"]) >= 0.4))
                and not any(z is not q and _iou(z["box"], q["box"]) > 0.15 for z in seen)]
        if o not in figs:
            return False
        can = set()
        for q in figs:
            for M in self.men:
                if float(np.hypot(*(q["xy"] - M["xy"]))) <= N_REACH_M + N_REACH_R * q["r"] + N_V_RUN * max(0.0, tf - M["t"]):
                    can.add(M["id"])
        if len(figs) <= len(can):
            return False
        # the others must not be likelier the new one: none of them fence-born and unreported
        return not any(q is not o and not q["tr"]["reported"] and q["tr"]["entry"] and q["tr"]["born_in"] <= 3.0
                       and q["tr"]["born"] > tr["born"] for q in figs)

    def _count_pick(self, o, seen, tf):
        """More clean sure figures in this frame than reported men who can be among them: that many of the figures
        not yet reported are new men, and they are the ones furthest from where those reported men last stood."""
        figs = [q for q in seen if q["tr"] is not None
                and ((q["p"] >= N_SURE_P and q["p"] > 2.0 * q["d"] and q["hm"] >= 1.0)
                     or (q["tr"]["reported"] and q["tr"]["man"] is not None and max(q["p"], q["d"]) >= 0.4))
                and not any(z is not q and _iou(z["box"], q["box"]) > 0.15 for z in seen)]
        if not any(q is o for q in figs):
            return False
        unrep = [q for q in figs if not q["tr"]["reported"]]
        here = set(q["tr"]["man"] for q in figs if q["tr"]["reported"] and q["tr"]["man"] is not None)
        can = [M for M in self.men if M["id"] not in here and M["seen"] != self.frame_id
               and any(float(np.hypot(*(q["xy"] - M["xy"]))) <= N_REACH_M + N_REACH_R * q["r"] + N_V_RUN * max(0.0, tf - M["t"])
                       for q in unrep)]
        extra = len(unrep) - len(can)
        if extra <= 0 or not can:
            return False

        def near(q):
            return min(float(np.hypot(*(q["xy"] - M["xy"]))) for M in can)

        order = sorted(unrep, key=near, reverse=True)
        k = next(i for i, q in enumerate(order) if q is o)
        if k >= extra:
            return False
        return extra >= len(order) or near(o) - near(order[extra]) >= N_COUNT_M

    @staticmethod
    def _doglike(tr):
        """Too often found a dog. A figure followed in from outside the fence is judged on its last few frames only:
        a man waiting his turn outside crouches, and a crouching man is often taken for a dog."""
        if tr["entry"] and tr["out_n"] >= 2:
            return sum(d for _p, d in tr["rec"]) > N_DOG_SHARE * sum(p for p, _d in tr["rec"])
        return tr["sum_d"] > N_DOG_SHARE * tr["sum_p"]

    def _choose(self, seen, tf, hag):
        cands = []
        for o in seen:
            tr = o["tr"]
            if tr is None or tr["reported"] or o["c"] != 0:
                continue
            x0, y0, x1, y1 = o["box"]
            if o["s"] < N_REP and not (o["s"] >= N_REP_LO and tr.get("near_sure", 0) > N_REP_LO_HITS):
                why = "score"
            elif y1 - y0 < N_MIN_PX:
                why = "small"
            elif x0 < 3 or y0 < 3 or x1 > N_W - 3 or y1 > N_H - 3:
                why = "edge"
            elif tr["hits"] < N_HITS:
                why = "hits"
            elif self._doglike(tr) or o["d"] > 0.1:
                why = "dog"
            elif o["hm"] < N_TALL_M or tr["tall"] < N_TALL_HITS:
                why = "short"
            elif o["hm"] > N_MAX_MAN_M or (x1 - x0) * N_PIX * o["r"] > N_MAX_WIDE_M:
                why = "big"
            elif ((o["inb"] < N_IN_MID or tr.get("mid_prev", -9.0) < 0.5 * N_IN_MID) if N_IN_MID > 0.0
                  else (o["in_lo"] < N_INSIDE_M or tr["lo_prev"] < 0.0)):
                why = "fence"                       # not surely inside, on this frame and the one before
            elif float(np.hypot(*o["xy"])) < DOCK_EXCLUDE_M:
                why = "dock"
            elif not 8.0 <= hag <= 23.0:
                why = "height"
            elif any(q is not o and _iou(q["box"], o["box"]) > 0.15 for q in seen):
                why = "crowded"
            elif o.get("mixed") and N_TRK >= 1 and N_MIXED_HOLD:
                why = "mixed"
            elif tr["entry"] and tr["out_n"] >= 2:
                why = None                          # followed in from outside the fence: a new man
                o["proof"] = "entry"
            elif self._explained(tr, o["xy"], o["r"], tf) and not self._one_more(o, seen, tf):
                why = "held"
                if N_COUNT and self._count_pick(o, seen, tf):
                    why = None
                    o["proof"] = "count"
            else:
                why = None
                o["proof"] = "apart"
            o["why"] = why
            if why is None:
                cands.append((o["r"], id(o), o))
                if tr.get("ready") is None:
                    tr["ready"] = tf
        cands.sort()
        if not N_SYNC:
            self.queue = [(self.frame_id, o) for _r, _i, o in cands[:2]]
            return
        # v209. Every figure of this frame that is a man, reported or not, and the groups they stand in.
        men = [o for o in seen if o["tr"] is not None and o["c"] == 0 and o["p"] >= 0.35 and o["p"] > o["d"]
               and not self._doglike(o["tr"])]
        lately = [tr for tr in self.tracks if not tr["dead"] and not tr["reported"] and tr["hits"] >= 2 and tr["sum_p"] > 2.0 * tr["sum_d"]
                  and 0.0 < tf - tr["t"] <= N_SYNC_GAP_S and not any(o["tr"] is tr for o in seen)]

        def group(o):
            grp, edge = [o], [o]
            while edge:
                e = edge.pop()
                for q in men:
                    if not any(q is z for z in grp) and float(np.hypot(*(q["xy"] - e["xy"]))) <= N_GROUP_M:
                        grp.append(q)
                        edge.append(q)
            return grp

        queue, rest = [], None
        if self.rest is not None:
            # the rest of a group begun on the last frame: as many figures as then, taken in their order across the
            # picture (which the tracks' swapping does not change); the ones further along are not yet reported
            fid, n_done, size, where = self.rest
            self.rest = None
            if fid == self.frame_id - 1:
                seed = next((o for o in men if float(np.hypot(*(o["xy"] - where))) <= N_GROUP_M), None)
                grp = sorted(group(seed), key=lambda q: q["box"][0]) if seed is not None else []
                todo = grp[n_done:]
                if len(grp) == size and todo and all(self._fit(q, seen, hag) for q in todo):
                    for q in todo[:2]:
                        q["why"], q["proof"], q["force"] = None, "together", True
                    queue = todo[:2]
                    for q in grp[:n_done]:
                        q["tr"]["reported"] = True      # whatever the tracks did, the first ones are reported
                    if len(todo) > 2:
                        rest = (self.frame_id, n_done + 2, size, where)
        if not queue:
            for _r, _i, o in cands:
                grp = group(o)
                hidden = any(float(np.hypot(*(tr["xy"] - q["xy"]))) <= N_GROUP_M for tr in lately for q in grp)
                if len(grp) == 1 and not hidden:
                    queue = [o]                              # a man alone: as before
                    break
                mixed = any(q["tr"]["reported"] for q in grp)
                if not mixed and not hidden and all(q.get("why") is None for q in grp):
                    grp.sort(key=lambda q: q["box"][0])
                    for q in grp[:2]:
                        q["proof"] = "together"
                    queue = grp[:2]
                    if len(grp) > 2:
                        rest = (self.frame_id, 2, len(grp), np.mean(np.asarray([q["xy"] for q in grp]), axis=0))
                    break
                if tf - o["tr"]["ready"] > N_SYNC_WAIT_S:
                    queue = [o]                              # waited long enough for the others
                    o["proof"] = (o.get("proof") or "") + "+late"
                    break
                if N_NOWAIT and mixed and not hidden and self._beside(o, grp):
                    queue = [o]                              # none of the reported men he stands with: no frame to wait for
                    o["proof"] = (o.get("proof") or "") + "+beside"
                    break
                o["why"] = "wait"
        self.rest = rest
        self.queue = [(self.frame_id, o) for o in queue]

    def _beside(self, o, grp):
        """Every reported man of the group is a followed, sure figure of this frame and stands apart from this one in
        the picture, and nobody else of the group is still to come: he is none of them."""
        if N_NOWAIT < 2 and not (o.get("proof") or "").startswith("entry"):
            return False
        a = o["box"]
        for q in grp:
            if q is o:
                continue
            tr = q["tr"]
            if not tr["reported"]:
                continue
            b = q["box"]
            if tr["man"] is None or tr.get("again") or q["p"] < 0.5 or q["p"] <= 2.0 * q["d"]:
                return False
            if max(a[0], b[0]) - min(a[2], b[2]) < N_COVIS_GAP_PX and max(a[1], b[1]) - min(a[3], b[3]) < N_COVIS_GAP_PX:
                return False
        return True

    def _fit(self, o, seen, hag):
        """A box fit to report as it stands on this frame (what the track behind it has shown aside)."""
        x0, y0, x1, y1 = o["box"]
        return (o["s"] >= N_REP_LO and y1 - y0 >= N_MIN_PX and not (x0 < 3 or y0 < 3 or x1 > N_W - 3 or y1 > N_H - 3)
                and o["d"] <= 0.1 and N_TALL_M <= o["hm"] <= N_MAX_MAN_M and (x1 - x0) * N_PIX * o["r"] <= N_MAX_WIDE_M
                and (o["inb"] >= N_IN_MID if N_IN_MID > 0.0 else o["in_lo"] >= N_INSIDE_M)
                and float(np.hypot(*o["xy"])) >= DOCK_EXCLUDE_M and 8.0 <= hag <= 23.0
                and not any(q is not o and _iou(q["box"], o["box"]) > 0.15 for q in seen)
                and not (o.get("mixed") and N_TRK >= 1 and N_MIXED_HOLD))

    def _attend(self, seen, tf):
        """Choose what the camera is held on: men at the fence first (the way in is then watched until the whole crew
        is through), else a figure that may be a man not yet reported, for a few seconds."""
        self.cool = [(xy, until) for xy, until in self.cool if until > tf]
        if self.hole is not None:
            H = self.hole
            if any(o["p"] >= 0.5 and o["p"] > o["d"] and float(np.hypot(*(o["xy"] - H["xy"]))) <= 25.0 and o["inb"] <= N_FENCE_HI
                   for o in seen):
                H["fresh"] = tf
            if H["entered"] == 0 and tf - H["fresh"] > 25.0:
                self.cool.append((H["xy"].copy(), tf + 60.0))
                self.log.append(dict(t=round(tf, 1), what="hole dropped"))
                self.hole = None
            elif tf > H["until"] and tf - H["fresh"] > 3.0:
                self.log.append(dict(t=round(tf, 1), what="hole done", entered=H["entered"]))
                self.hole = None
            return
        F = self.focus
        if F is not None:
            tr = self._track(F["tid"])
            o = next((q for q in seen if q["tr"] is tr), None) if tr is not None else None
            done = None
            if tr is None or tf - tr["t"] > 2.5:
                done = "lost"
            elif tr["reported"]:
                if F.get("linger") is None:
                    F["linger"] = tf + 2.0
                if tf > F["linger"]:
                    done = "reported"
            elif o is not None and o["d"] > o["p"]:
                done = "dog"
            elif tr["sum_d"] > 0.5 * tr["sum_p"] and tr["hits"] < 2:
                done = "dog"
            elif F["kind"] == "man" and tf - F["since"] > N_FIX_S:
                done = "time"
            elif F["kind"] == "fence" and tf - F["since"] > 50.0:
                done = "time"
            elif F["kind"] == "man" and not tr["entry"] and self._explained(tr, tr["xy"], 0.0, tf) and tf - F["since"] > 1.5:
                done = "held"
            if done is None and self.stage == "lighthouse" and F["kind"] == "fence" and tr["hits"] >= 3 and tr["sum_p"] > 3.0 * tr["sum_d"]:
                # men at the fence: watch their way in until the whole crew, and a second group, is through
                k = int(np.argmin(np.hypot(*(self.ring - tr["xy"]).T)))
                at = self._fence_point(tr["xy"])
                inward = self.ring[k] - at
                inward = inward / max(1e-6, float(np.hypot(*inward)))
                self.hole = dict(xy=at, t0=tr["born"], fresh=tf, until=min(tr["born"] + N_STARE_S, N_LOOP_T), entered=0)
                self.hole["in"] = at + inward * 4.0
                self.focus = None
                self.log.append(dict(t=round(tf, 1), what="hole", xy=[round(float(v), 1) for v in at], track=tr["id"]))
                return
            if done is not None:
                if done in ("dog", "time", "held") and tr is not None:
                    tr["cool"] = tf + N_FIX_COOL_S
                    self.cool.append((tr["xy"].copy(), tf + N_FIX_COOL_S))
                if N_DEBUG:
                    self.log.append(dict(t=round(tf, 1), what="look end", why=done, track=F["tid"], s=round(tf - F["since"], 1)))
                self.focus = None
            else:
                return
        best = None
        for o in seen:
            tr = o["tr"]
            if tr is None or tr["reported"] or tr["cool"] > tf or o["p"] <= o["d"]:
                continue
            fence = N_FENCE_LO <= o["inb"] <= N_FENCE_HI
            if o["p"] < (0.4 if fence else 0.5):
                continue
            if o["p"] < 0.8 and any(float(np.hypot(*(o["xy"] - xy))) <= N_FIX_COOL_M for xy, _u in self.cool):
                continue
            if not fence and (o["inb"] < N_FENCE_LO or self._explained(tr, o["xy"], o["r"], tf)):
                continue
            if self.stage != "lighthouse" and fence and o["inb"] < 0.0:
                continue
            key = (0 if fence else 1, -o["p"])
            if best is None or key < best[0]:
                best = (key, o, "fence" if fence else "man")
        if best is not None:
            self.focus = dict(tid=best[1]["tr"]["id"], since=tf, kind=best[2], linger=None)
            if N_DEBUG:
                self.log.append(dict(t=round(tf, 1), what="look", track=self.focus["tid"], kind=best[2], p=round(best[1]["p"], 2),
                                     inb=round(best[1]["inb"], 1), r=round(best[1]["r"], 1)))

    def _fence_point(self, xy):
        """The point of the fence line nearest a place."""
        f = self.fence
        best, at = None, np.asarray(xy, dtype=np.float64)
        for a, b in zip(f, np.roll(f, -1, axis=0)):
            ab = b - a
            u = min(1.0, max(0.0, float((xy - a) @ ab) / max(1e-9, float(ab @ ab))))
            q = a + ab * u
            d = float(np.hypot(*(q - xy)))
            if best is None or d < best:
                best, at = d, q
        return at

    def _report(self, action, state, t):
        if not self.queue:
            return
        fid, o = self.queue[0]
        if fid != self.frame_id or float(state[FRAME_AGE]) > N_REPORT_AGE:
            self.queue = []
            return
        if self.held[REPORT] > 0.5 or self.reports >= MAX_REPORTS:
            return
        self.queue.pop(0)
        tr = o["tr"]
        if tr["reported"] and not o.get("force"):
            return
        x0, y0, x1, y1 = o["box"]
        x0, y0, x1, y1 = max(0.0, x0), max(0.0, y0), min(float(N_W), x1), min(float(N_H), y1)
        action[REPORT] = 1.0
        action[REPORT_CLASS] = 0.0
        action[REPORT_IMAGE] = 0.0
        action[REPORT_BOX] = ((x0 + x1) / 2.0 / N_W, (y0 + y1) / 2.0 / N_H, (x1 - x0) / N_W, (y1 - y0) / N_H)
        M = dict(id=len(self.men), t=self.tf, xy=o["xy"].copy(), tid=tr["id"], seen=self.frame_id, rep_t=t)
        self.men.append(M)
        tr["reported"], tr["rep_t"], tr["man"] = True, t, M["id"]
        self.reports += 1
        if self.hole is not None and float(np.hypot(*(o["xy"] - self.hole["xy"]))) <= 25.0:
            self.hole["entered"] += 1
        self.log.append(dict(t=round(t, 1), what="report", id=tr["id"], s=round(o["s"], 2), r=round(o["r"], 1),
                             xy=[round(float(o["xy"][0]), 1), round(float(o["xy"][1]), 1)], box=[round(v, 1) for v in o["box"]],
                             hits=tr["hits"], tall=tr["tall"], hm=round(o["hm"], 2), proof=o.get("proof"), out_n=tr["out_n"],
                             stage=self.stage, inside=round(o["inb"], 1), hole=self.hole is not None))


class DroneFlightController:
    """By day the patrol of v151; at night the new patrol, handed the drone as soon as the night is known."""

    def __init__(self):
        self.legacy = LegacyController()
        try:
            self.night = NightPatrol(self.legacy) if N200 else None
        except Exception:  # noqa: BLE001
            self.night = None
        self.reset()

    def reset(self):
        self.legacy.reset()
        if self.night is not None:
            self.night.reset()
        self.mode = None
        self.last_key = None
        self.last_action = None

    def act(self, observation):
        if self.mode != "night":
            action = self.legacy.act(observation)
            if self.mode is None and self.legacy.day is not None:
                self.mode = "legacy"
                if (self.legacy.day is False or N_ALWAYS) and self.night is not None:
                    try:
                        if self.night.start():
                            self.mode = "night"
                    except Exception:  # noqa: BLE001
                        self.mode = "legacy"
            return action
        try:
            key = np.asarray(observation["state"]).tobytes()
        except Exception:  # noqa: BLE001
            key = None
        if key is not None and key == self.last_key and self.last_action is not None:
            return self.last_action.copy()
        try:
            action = self.night.act(observation)
        except Exception:  # noqa: BLE001 - never crash a patrol: hover, press nothing new
            action = np.zeros(ACTION_DIM, dtype=np.float32)
            action[THERMAL] = 1.0
            action[NIGHT_MODE] = 1.0
        action = np.nan_to_num(np.asarray(action, dtype=np.float32))
        if self.night.handback:
            self.mode = "legacy"                   # not a dark night: the legacy patrol flies on from here
            self.legacy.held = action.copy()
            self.last_key = self.last_action = None
            return action
        self.last_key, self.last_action = key, action.copy()
        return action
