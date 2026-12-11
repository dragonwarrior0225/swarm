"""Swarm Sentinel agent v60: a full patrol that finds people with the wide cameras, confirms each with a close-up and
reports every man once.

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
TILT_DEG = float(os.environ.get("SP_DTILT", -36.0))
NIGHT_TILT_DEG = float(os.environ.get("SP_NTILT", -45.0))
FENCE_INSET_M = 4.0
LEG_MARGIN_M = 1.5
CORNER_STEP_M = 3.0
SAMPLE_M = 1.0
WAYPOINT_M = 2.0
BRAKE_MPS2 = 1.5
HOME_MARGIN_S = 30.0
SECOND_PASS = True
MAX_PASSES = 8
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
# At night a man is reported straight on the thermal frame: on 1,974 recorded night thermal frames every person box
# scoring >= 0.6 passed the judge's overlap test, no dog (460 sightings) reached 0.6 as a person and nothing else
# reached 0.75. No close-up is needed, so every man of a crew seen in one frame is reported from that frame, before
# any of them has time to run or drop flat, and men seen together are different men without asking how they look.
THERMAL_REPORT = _flag("SP_TREP", "1")
THERMAL_REP_SCORE = float(os.environ.get("SP_TREP_S", 0.75))
THERMAL_TRACK_SCORE = 0.6                 # a thermal sighting this strong counts towards "seen in two frames"
THERMAL_MIN_H_PX = 10.0
THERMAL_FAR_M, THERMAL_FAR_INSIDE_M = 35.0, 2.5   # placed from far, he must stand this far inside the fence
D_NEUTRAL = (float(os.environ.get("SP_DNEUT_N", 1.05)), float(os.environ.get("SP_DNEUT_D", 0.8)))   # (night, day)
CADENCE = _flag("SP_CADENCE", "1")        # the next close-up is asked as soon as the last one is back
PARTIAL = _flag("SP_PARTIAL", "1")
PRONE = _flag("SP_PRONE", "1")             # a big "dog" in a wide frame is looked at: often a man lying flat
PRONE_SCORE, PRONE_MIN_M = 0.45, 1.3
PARTIAL_P, PARTIAL_H, PARTIAL_ASP, PARTIAL_LOOKS = 0.8, 0.45, (0.6, 1.5), 3
REOPEN_KEEP_D = float(os.environ.get("SP_REOPEN_D", 0.4))   # ... and stays him if the new look is this close

# A man reacts only once he hears the drone (theft rules): his own 20-40 m, scaled by the wind (x1.25 in still air,
# x0.65 in strong wind), by the night (x1.2) and by up to a quarter with the wind's direction, never past 60 m. So the
# drone holds off: while a sighting further away than anyone there could hear is not settled yet, it stops short of
# that distance, turns to him and takes its close-ups from there. He is reported at work, upright, before he can drop
# flat or run, and his mates in the same view with him.
# At night the thermal camera looks far ahead on one frame in three (tilted 20 degrees down it shows 25-130 m ahead,
# a man 60 m away 28 pixels tall and the warmest thing in the frame), so a man is found before he can hear the drone.
# The other frames are as before: thermal and colour 45 degrees down, for the near strip and the coverage. While the
# drone holds off for a sighting every frame is thermal and aimed at him.
FAR_LOOK = _flag("SP_FARLOOK", "1")
FAR_TILT_DEG = float(os.environ.get("SP_FAR_TILT", -20.0))
NIGHT_CYCLE = tuple(os.environ.get("SP_NCYCLE", "far,near,colour").split(","))
THERMAL_FARTHER_M, THERMAL_FARTHER_INSIDE_M = 50.0, float(os.environ.get("SP_TFAR_IN", 4.0))
# Every other far frame looks to the side the patrol has not searched yet (the next lane over): a man there would
# hear the drone pass 25-40 m away a whole lane before it flies over him, and the straight-ahead frame cannot see him
# until he is 100 m ahead. Turned 28 degrees, the frame shows him 50-60 m off, in time to stop short of him.
SIDE_LOOK = _flag("SP_SIDE", "1")
SIDE_YAW_DEG = float(os.environ.get("SP_SIDE_YAW", 28.0))
SIDE_TURN_GAIN = 6.0
SIDE_MIN_LEG_M = 30.0
# A night-vision close-up from far is dim and small: as a reference it matched the same man's later near looks badly
# (same-man distance 0.64 median against 0.38 near to near; other men 1.6). So at night a far close-up confirms a man
# and places him but is not kept as his look, and a far sighting is weighed against reported men by place and time alone.
# A reported man whose own track was seen somewhere else within the last seconds, further off than anyone runs in
# that time, is not the man of this sighting (frames now alternate between far and near views, so two men are seldom
# in the very same frame; placing is good to a metre even from 90 m).
ELSEWHERE = _flag("SP_ELSEWHERE", "1")
ELSEWHERE_DECISIONS, ELSEWHERE_M, ELSEWHERE_MPS = 25, 5.0, 7.0
THERMAL_SURE_SCORE, THERMAL_SURE_H_PX = float(os.environ.get("SP_TSURE", 0.85)), 14.0   # one such thermal frame is enough
# v67: at night a far close-up is kept as a look of its own kind. Far against far told men apart as well as near
# against near (AUC 0.95 and 0.94 on recorded patrols); only far against near failed (0.87). So each look is filed
# with the range it was taken from, and at night a sighting is compared with a man's looks from its own side of
# 45 m; a man with no look of that kind is weighed by place and time alone.
# v68: after a man is reported from a stand-off at night the drone stays where it is for a while, every frame thermal
# and aimed at him. His mates work within a few rows of him as often as not; whoever shows up in the frame while his
# own track is in it is another man, with no need to tell their looks apart, and none of them has heard the drone.
# v69: a reported man is left in peace. For the rest of the patrol (at night) the drone keeps out of his earshot: a
# waypoint inside that circle is skipped and a leg that would cross it is flown round its edge. He goes on working
# where he is, upright, instead of dropping flat or running, so he is where the ledger has him and his mates stay
# calm too. The ground inside the circle is not searched from above; a theft seed's coverage is a fifth of its score,
# a missed man or a second report of this one costs five whole seeds.
KEEP_OUT = _flag("SP_KEEPOUT", "1")
KEEP_FORGET_S = float(os.environ.get("SP_KEEP_FORGET", 150.0))
KEEP_EXTRA_M, KEEP_GROW_MPS, KEEP_GROW_MAX_M = 2.0, 0.2, 8.0
KEEP_NEAR_M, KEEP_STUCK_S = 12.0, 25.0
DWELL = _flag("SP_DWELL", "1")
DWELL_S, DWELL_MORE_S, DWELL_MAX_S = float(os.environ.get("SP_DWELL_S", 18.0)), 8.0, 40.0
DWELL_TOTAL_S = float(os.environ.get("SP_DWELL_TOTAL", 70.0))
DWELL_MIN_M = 38.0
SAME_KIND = _flag("SP_SAME_KIND", "1")
THERMAL_BOX = _flag("SP_TBOX", "1")       # at night a man confirmed by a close-up is boxed on the thermal frame if he is in it
NIGHT_REF_MAX_M = float(os.environ.get("SP_NREF_MAX", 45.0))
FAR_REPORT_M, FAR_REPORT_SCORE = 60.0, float(os.environ.get("SP_FAR_REP", 0.75))   # a report from this far needs a surer box
TRACK_GATE_PER_M = 0.03                   # a sighting placed from far may sit this much further off per metre of range
NIGHT_ZOOM_MAX_M = float(os.environ.get("SP_NZOOM_MAX", 999.0 if SAME_KIND else 50.0))   # (v64-v66: no far night close-ups)
HOLD = _flag("SP_HOLD", "1")
HOLD_MARGIN_M = float(os.environ.get("SP_HOLD_MARGIN", 2.0))
HOLD_TRACK_S = float(os.environ.get("SP_HOLD_TRACK", 7.0))    # the longest it waits for one sighting
HOLD_TOTAL_S = float(os.environ.get("SP_HOLD_TOTAL", 60.0))   # and over the whole patrol
HOLD_SCORE = float(os.environ.get("SP_HOLD_SCORE", 0.5))
HOLD_REZOOM_DECISIONS = 12
HEAR_BASE_M, HEAR_CAP_M, EAR_M = 40.0, 60.0, 1.6
WIND_STRONG_MPS = 4.3                     # the drone's own estimate, averaged: light reads up to 4.0, strong from 4.4
WIND_FROM = ((0.0, 1.0), (0.7071, 0.7071), (1.0, 0.0), (0.7071, -0.7071), (0.0, -1.0), (-0.7071, -0.7071), (-1.0, 0.0), (-0.7071, 0.7071))
WIND_EST, WIND_SECTOR, WIND_GAUGE = 11, 12, 13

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
DEFER_EXTRA_ZOOMS = 3
MAX_REPORTS = 20
MAX_REPORT_HAG_M = 21.5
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
GATHER_VIEWS, GATHER_ZOOMS, GATHER_WAIT = 6, 5, 25
GATHER_KEEP = 1.0                         # a gathered look joins his only this near his others ...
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
MAX_UNSURE = int(os.environ.get("SP_UNSURE", 2))
UNSURE_WAIT_DECISIONS = int(os.environ.get("SP_UNSURE_WAIT", 40))   # a second look from 20 m further on sees him anew
LEDGER_RANGE_M = float(os.environ.get("SP_LRANGE", 32.0))   # a wide sighting moves a reported man only this near
REID_KEEP = 0.5                           # a sighting this sure of a man adds its look to his
MAX_VIEWS = 8
COVIS_SCORE, COVIS_M, COVIS_GAP_PX = 0.6, 3.0, 10.0
COVIS_FRAMES = int(os.environ.get("SP_COVIS_N", 2))       # seen apart in this many frames before it counts
REID_H, REID_W = 128, 64
REID_MAP = ((-0.0129, 1.1370), (0.0381, 1.2542))          # (day, night): reid_f-scale distance = a + b * raw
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

class Detector:
    def __init__(self, name):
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
        return decode(out)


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

class DroneFlightController:
    def __init__(self):
        self.detectors = (Detector("model_night.onnx"), Detector("model_day.onnx"))
        self.night_colour = Detector("model_night_colour.onnx") if NIGHT_COLOUR else None
        self.zoom_net = Detector("model_zoom.onnx")
        self.reid = Embedder("model_reid.onnx")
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
        self.wide_reports = []
        self.wide_frame = -1
        self.frame_cands = []
        self.cands_frame = -1
        self.park_area = None
        self.wind_sum, self.wind_cnt, self.air_n = 0.0, 0, 0
        self.wind_est, self.wind_sector, self.gauge_max = 0.0, 0, 0.0
        self.hold_total = 0
        self.hold_face = None
        self.hold_log = []
        self.cam_cmd = None
        self.new_frame = False
        self.yaw_off = 0.0
        self.far_count = 0
        self.report_wide = None
        self.dwell = None
        self.dwell_total = 0
        self.slide_n = 0
        self.slide_wp = -1
        self.aim_xy = None
        self.pos_xy = np.zeros(2)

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
        except Exception:  # noqa: BLE001 - never crash a patrol: keep flying as before, press nothing new
            action = self.held.copy() if self.held is not None else np.zeros(ACTION_DIM, dtype=np.float32)
            action[[ZOOM, REPORT, TAKE_OFF, RETURN_HOME]] = 0.0
            action = np.nan_to_num(action).astype(np.float32)
            self.held = action
        self.last_key, self.last_action = key, action.copy()
        return action

    def _act(self, observation):
        state = np.asarray(observation["state"], dtype=np.float64)
        self.pos_xy = np.array(state[POSITION], dtype=np.float64)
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
        action[THERMAL] = 0.0 if self.day else (1.0 if (self.day is None or (self.n // 5) % 2) else 0.0)
        self.n += 1
        if int(round(state[LASER_STATUS])) == LASER_NORMAL:
            p = np.asarray(state[LASER_PT], dtype=np.float64)
            self.terrain.add(p)
            self.park.calibrate(p, self._on_object(p[0], p[1]))
        phase = int(round(state[PHASE]))
        self._wind(state, phase)
        self._daylight(state, phase)
        self._look(observation, state, phase)
        self._zoom_back(observation, state)
        if phase == DOCKED:
            self._press(action, TAKE_OFF)
        elif phase == FLYING:
            self._fly(state, action)
        self._camera(action, state)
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
        self.new_frame = new
        if not new:
            return
        self.frame_id += 1
        if phase < 1 or self.day is None:
            return
        feed = int(round(state[FEED]))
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
                gate += TRACK_GATE_PER_M * max(0.0, float(np.hypot(*(xy - pose.eye[:2]))) - 30.0)
                if dist < gate:
                    pairs.append((dist, j, i))
        match = {}
        for dist, j, i in sorted(pairs):
            if j not in match and i not in match.values():
                match[j] = i
        frame_tracks = []
        cands_now = []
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
            if self.day is False and feed == 1 and not prone and score >= THERMAL_TRACK_SCORE and tr.get("th_frame") != self.frame_id:
                tr["th_hits"], tr["th_frame"] = tr.get("th_hits", 0) + 1, self.frame_id
            need = FAR_CAND if far else cand
            if MIN_REPORT_HAG_M <= hag <= MAX_REPORT_HAG_M and score >= need and self._zoomable(tr):
                prio = (2 if (RUNNERS and tr.get("runner")) else 1, 1 if (tr.get("zooms", 0) == 0 or tr.get("unsure")) else 0, score)
                cands_now.append((prio, i))
                if self.zoom_req is None or prio > self.zoom_req[1]:
                    self.zoom_req = (i, prio)
            elif near and score >= 0.6 and MIN_REPORT_HAG_M <= hag <= MAX_REPORT_HAG_M and self._gatherable(tr):
                prio = (0, 0, score)
                cands_now.append((prio, i))
                if self.zoom_req is None or prio > self.zoom_req[1]:
                    self.zoom_req = (i, prio)
        self.frame_cands, self.cands_frame = sorted(cands_now, reverse=True), self.frame_id
        if self.day is False and feed == 1:
            self.wide_reports, self.wide_frame = self._thermal_reports(frame_tracks, pose, width, height, hag), self.frame_id
        if COVIS:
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
                            for t2 in (ta, tb):
                                if not t2.get("reporter"):
                                    t2.setdefault("not_men", set()).add(t2["man"])
                                    t2["man"], t2["zooms"], t2["unsure"] = None, 0, 0
                                    t2.pop("looks", None)
                                    t2["reopened"] = t2.get("reopened", 0) + 1

    def _thermal_reports(self, frame_tracks, pose, width, height, hag):
        """The men of this thermal frame to report on it: strong, inside the fence, and new."""
        out = []
        if not (THERMAL_REPORT and MIN_REPORT_HAG_M <= hag <= MAX_REPORT_HAG_M):
            return out
        live = [(i, s, xy, box) for i, s, xy, box in frame_tracks if s >= 0.5]
        for i, s, xy, box in sorted(frame_tracks, key=lambda q: -q[1]):
            tr = self.tracks[i]
            if s < THERMAL_REP_SCORE or tr.get("man") is not None or tr.get("dead") or tr.get("prone_seen"):
                continue
            if box[3] - box[1] < THERMAL_MIN_H_PX or self.reports + len(out) >= MAX_REPORTS:
                continue
            # seen in two thermal frames, or a crew is known to be here
            if tr.get("th_hits", 0) < 2 and not self.men and not (s >= THERMAL_SURE_SCORE and box[3] - box[1] >= THERMAL_SURE_H_PX):
                continue
            rng = float(np.hypot(*(xy - pose.eye[:2])))
            need_in = THERMAL_FARTHER_INSIDE_M if rng > THERMAL_FARTHER_M else (THERMAL_FAR_INSIDE_M if rng > THERMAL_FAR_M else REPORT_INSIDE_M)
            if self._inside_by(xy) < need_in:
                continue
            if float(np.hypot(*xy)) < DOCK_EXCLUDE_M:
                continue
            # two boxes on one man: only the stronger
            if any(float(np.hypot(*(xy - q["xy"]))) < COVIS_M or _box_gap(box, q["box"]) < COVIS_GAP_PX for q in out):
                continue
            new = True
            for k, M in enumerate(self.men):
                if self._reach_gap(M, xy) > GATE_SLACK_M:
                    continue
                # a reported man could have walked here: new only if he is seen elsewhere in this very frame
                here = any(j != i and self.tracks[j].get("man") == k and float(np.hypot(*(xj - xy))) >= COVIS_M
                           and _box_gap(bj, box) >= COVIS_GAP_PX for j, sj, xj, bj in live)
                if not here and ELSEWHERE:
                    here = any(t2 is not tr and t2.get("man") == k and self.n - t2["last_n"] <= ELSEWHERE_DECISIONS
                               and float(np.hypot(*(np.asarray(t2["xy"]) - xy))) >= ELSEWHERE_M + ELSEWHERE_MPS * abs(tr["last_n"] - t2["last_n"]) / 10.0
                               for t2 in self.tracks)
                if not here:
                    new = False
                    break
            if new:
                out.append(dict(track=i, box=box, xy=np.array(xy, dtype=float), score=s, width=width, height=height))
        return out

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
        if len(M["views"]) >= GATHER_VIEWS or tr.get("gathers", 0) >= GATHER_ZOOMS or self.zooms_left <= 20:
            return False
        if self.n - tr.get("zoom_n", -999) < GATHER_WAIT:
            return False
        return True

    def _zoomable(self, tr):
        runner = RUNNERS and tr.get("runner")
        cap = MAX_ZOOMS_SURE + (DEFER_EXTRA_ZOOMS if tr.get("deferred") else 0) + (2 if runner else 0)
        if tr.get("man") is not None or tr.get("dead") or tr.get("zooms", 0) >= cap or self.reports >= MAX_REPORTS:
            return False
        if self.zoom_wait is not None or self.report_req is not None or self.zooms_left <= 0:
            return False
        since = self.n - tr.get("zoom_n", -999)
        if tr.get("deferred") and since < (RUNNER_REZOOM_DECISIONS if runner else DEFER_LOOK_DECISIONS):
            return False
        if self._inside_by(tr["xy"]) < -FENCE_SLACK_M:
            return False
        if float(np.hypot(*tr["xy"])) < DOCK_EXCLUDE_M:
            return False
        if tr.get("unsure") and since >= UNSURE_WAIT_DECISIONS and tr.get("zooms", 0) < cap + 1 + tr.get("partial", 0):
            return self._inside_by(tr["xy"]) >= -FENCE_SLACK_M
        if self.day is False and FAR_LOOK and self.hold_face is not tr and tr.get("frame") is not None:
            if float(np.hypot(*(np.asarray(tr["xy"]) - tr["frame"]["pose"].eye[:2]))) > NIGHT_ZOOM_MAX_M:
                return False
        again = HOLD_REZOOM_DECISIONS if (self.hold_face is tr) else REZOOM_DECISIONS
        if tr.get("zooms", 0) >= 1 and since < (RUNNER_REZOOM_DECISIONS if runner else again):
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

    def _identity(self, tr, emb):
        """Who a confirmed sighting is: (man index, None for a new man, or "unsure" to look again; why)."""
        self.last_cands = []
        if not self.men:
            return None, "first"
        if not LEDGER:
            for k, M in enumerate(self.men):
                if float(np.hypot(*(M["last_xy"] - tr["xy"]))) < LEGACY_GATE_M:
                    return k, "gate"
            return None, "far"
        apart_men = {self.tracks[a].get("man") for a, cnt in tr.get("apart", {}).items() if cnt >= COVIS_FRAMES} - {None}
        excluded = apart_men if not SOFT_COVIS else set()
        if ELSEWHERE:
            for t2 in self.tracks:
                k2 = t2.get("man")
                if t2 is tr or k2 is None or self.n - t2["last_n"] > ELSEWHERE_DECISIONS:
                    continue
                gap = abs(tr["last_n"] - t2["last_n"]) / 10.0
                if float(np.hypot(*(np.asarray(t2["xy"]) - np.asarray(tr["xy"])))) >= ELSEWHERE_M + ELSEWHERE_MPS * gap:
                    excluded = excluded | {k2}
        close = []
        reopened_from = tr.get("not_men", set())
        night = 0.0 if self.day else 1.0
        best, best_p, why = None, 0.0, "out of reach"
        looks = tr.setdefault("looks", {})
        for k, M in enumerate(self.men):
            dt = max(0.0, (self.n - M["last_n"]) / 10.0)
            dist = float(np.hypot(*(M["last_xy"] - tr["xy"])))
            blind = bool(tr.get("blind"))             # (v65/v66) a far night close-up: its look says little
            views = M["views"]
            if SAME_KIND and night and views and len(M.get("ranges", [])) == len(views):
                far_q = tr.get("look_rng", 0.0) > NIGHT_REF_MAX_M
                views = [v for v, rv in zip(views, M["ranges"]) if (rv > NIGHT_REF_MAX_M) == far_q]
                blind = blind or not views            # no look of this kind on file: place and time decide
            dl = [self._d(emb, v) for v in views] if emb is not None and views and not blind else []
            d_all = min(dl) if dl else None
            deps = M.get("deps", [])
            ang = None
            if dl and self.last_dep is not None and len(deps) == len(dl) and len(views) == len(M["views"]) and all(q is not None for q in deps):
                j = int(np.argmin(dl))
                ang = (round(abs(self.last_dep - deps[j]), 1), round(min(abs(self.last_dep - q) for q in deps), 1), len(dl),
                       round(float(min(M.get("ranges") or [0.0])), 1))
            self.last_cands.append((k, None if d_all is None else round(d_all, 4), round(dist, 2), round(dt, 1),
                                    round(float(np.hypot(*(M["rep_xy"] - tr["xy"]))), 2), round((self.n - M["rep_n"]) / 10.0, 1),
                                    bool(M.get("runner")), k in apart_men, [round(float(q), 1) for q in M["last_xy"]],
                                    round(self._reach_gap(M, tr["xy"]), 1), ang))
            if k in excluded and not (d_all is not None and d_all < VETO_KEEP_D):
                continue
            if k in reopened_from:
                # seen apart from a track put down as him: him only if the look says so plainly
                if d_all is not None and d_all < REOPEN_KEEP_D:
                    return k, "reopen look"
                continue
            if self._reach_gap(M, tr["xy"]) > GATE_SLACK_M:
                continue
            if d_all is None and (emb is None or M["views"]) and not blind:
                return k, "no look"
            if d_all is not None and d_all < CLOSE_LOOK_D:
                close.append((d_all, k))
            if d_all is None:
                d = D_NEUTRAL[1 - int(night)]      # reported on the thermal frame, no close-up of him yet
            elif PROTO and tr.get("embs") and not blind:
                q = np.mean(tr["embs"], axis=0)
                q = q / max(1e-6, float(np.linalg.norm(q)))
                proto = np.mean(views, axis=0)
                proto = proto / max(1e-6, float(np.linalg.norm(proto)))
                d = self._d(q, proto)
            else:
                looks.setdefault(k, []).append(d_all)
                d = float(np.mean(looks[k]))
            p = self._p_same(d, dist, dt, night, bool(M.get("runner")), float(k in apart_men))
            if self.last_cands and self.last_cands[-1][0] == k:
                self.last_cands[-1] = self.last_cands[-1] + (round(d, 4), round(p, 4))
            why = "look"
            if p > best_p:
                best, best_p = k, p
        if close:
            # this very look plainly matches a man within reach: him, whatever the means and the co-visibility say
            self.last_p = 1.0
            return min(close)[1], "close look"
        if best is None:
            return None, why
        self.last_p = best_p
        if P_LO < best_p < P_HI and tr.get("unsure", 0) < MAX_UNSURE:
            return "unsure", "unsure"
        return (best if best_p > 0.5 else None), why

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
            return
        self.zoom_wait = None
        image = observation["zoom"]
        height, width = image.shape[:2]
        dets = self.zoom_net(image)
        near = [d for d in dets if math.hypot((d[2] + d[4]) / 2 - width / 2, (d[3] + d[5]) / 2 - height / 2)
                < CENTRE_SHARE * width]
        tr = self.tracks[idx]
        best = max(near, key=lambda d: d[1]) if near else None
        person = max((d for d in near if d[0] == 0), key=lambda d: d[1], default=None)
        p = person[1] if person is not None else 0.0
        dog = max((d[1] for d in near if d[0] == 1), default=0.0)
        info = dict(day=self.day, wide=round(tr["seen"][0], 3), zoom=round(best[1], 3) if best else 0.0,
                    box=None if person is None else [round(float(q), 1) for q in person[2:]],
                    cls=int(best[0]) if best else -1, xy=[round(float(q), 1) for q in tr["xy"]],
                    zooms=tr.get("zooms", 0), p=round(p, 3), dog=round(dog, 3), track=idx,
                    runner=bool(tr.get("runner")), far=bool(tr.get("far")))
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
        zoom_rng = float(np.hypot(*(np.asarray(tr["xy"]) - np.asarray(aim[0][:2])))) if aim is not None else 0.0
        info["rng"] = round(zoom_rng, 1)
        far_ref = self.day is False and zoom_rng > NIGHT_REF_MAX_M and not SAME_KIND
        far_kind = self.day is False and zoom_rng > NIGHT_REF_MAX_M
        if SAME_KIND and tr.get("look_far") is not None and tr["look_far"] != far_kind:
            tr.pop("embs", None)                     # his looks so far were of the other kind
            tr.pop("looks", None)
        tr["look_far"], tr["look_rng"] = far_kind, zoom_rng
        if zoom_rng > FAR_REPORT_M:
            thr = max(thr, FAR_REPORT_SCORE)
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
        if ok and tr.get("man") is not None and GATHER and (gathering or not self.men[tr["man"]]["views"]):
            M = self.men[tr["man"]]
            emb = self.reid.embed(image, person[2:]) if self.reid.session is not None else None
            if far_ref:
                emb = None                           # too far for a look worth keeping
            kind = [v for v, rv in zip(M["views"], M.get("ranges", [])) if (rv > NIGHT_REF_MAX_M) == far_kind] \
                if (SAME_KIND and self.day is False and len(M.get("ranges", [])) == len(M["views"])) else M["views"]
            if emb is not None and M["views"]:
                # (a first look of this kind is kept on the track's word: the track is his)
                d = min(self._d(emb, v) for v in kind) if kind else 0.0
                info["gather_d"] = round(d, 3)
                if (d < GATHER_KEEP and len(M["views"]) < MAX_VIEWS
                        and float(np.hypot(*(np.asarray(tr["xy"]) - M["last_xy"]))) < GATHER_NEAR_M):
                    M["views"].append(emb)
                    M.setdefault("deps", []).append(dep)
                    M.setdefault("ranges", []).append(zoom_rng)
                    self._seen_at(M, np.array(tr["xy"], dtype=float), self.n)
            elif emb is not None and float(np.hypot(*(np.asarray(tr["xy"]) - M["last_xy"]))) < GATHER_NEAR_M:
                M["views"].append(emb)               # his first look: he was reported from far or on the thermal frame
                M["deps"] = [dep]
                M["ranges"] = [zoom_rng]
                self._seen_at(M, np.array(tr["xy"], dtype=float), self.n)
                info["gather_d"] = 0.0
            info["gather"] = True
        elif ok and tr.get("man") is None:
            emb = self.reid.embed(image, person[2:]) if self.reid.session is not None else None
            tr["blind"] = far_ref
            if emb is not None and not far_ref:
                tr.setdefault("embs", []).append(emb)
                del tr["embs"][:-4]
            self.last_p = None
            who, why = self._identity(tr, emb)
            info["who"], info["why"] = who, why
            info["cands"] = self.last_cands
            info["p_same"] = None if self.last_p is None else round(self.last_p, 3)
            runner = RUNNERS and tr.get("runner")
            inside = self._inside_by(tr["xy"])
            if who == "unsure":
                tr["unsure"] = tr.get("unsure", 0) + 1
                info["unsure"] = True
            elif who is not None:
                tr["man"] = who
                M = self.men[who]
                self._seen_at(M, np.array(tr["xy"], dtype=float), self.n)
                if emb is not None and M["views"] and not far_ref:
                    d = min(self._d(emb, v) for v in M["views"])
                    info["d"] = round(d, 3)
                    if d < REID_KEEP and len(M["views"]) < MAX_VIEWS:
                        M["views"].append(emb)
                        M.setdefault("deps", []).append(self.last_dep)
                        M.setdefault("ranges", []).append(zoom_rng)
            elif inside < (RUNNER_INSIDE_M if runner else REPORT_INSIDE_M):
                tr["deferred"] = tr.get("deferred", 0) + 1
                info["deferred"] = True
            elif PARTIAL and not runner and tr.get("partial", 0) < PARTIAL_LOOKS and self._partial(person, aim, tr, p):
                # only his head and shoulders show (a panel table hides the rest, or his legs show below it): a box
                # on them misses the body the judge reads; look again from where the drone is next
                tr["partial"] = tr.get("partial", 0) + 1
                tr["unsure"] = max(tr.get("unsure", 0), 1)
                info["partial"] = True
            else:
                _c, _s, l, t, r, b = person
                keep = emb is not None and not far_ref
                self.men.append(dict(views=[emb] if keep else [], deps=[self.last_dep] if keep else [], ranges=[zoom_rng] if keep else [],
                                     last_xy=np.array(tr["xy"], dtype=float),
                                     last_n=self.n, rep_xy=np.array(tr["xy"], dtype=float), rep_n=self.n,
                                     runner=bool(tr.get("runner")), hist=[(self.n, np.array(tr["xy"], dtype=float))]))
                tr["man"] = len(self.men) - 1
                tr["reporter"] = True
                self._dwell_on(tr["man"])
                self.report_req = (idx, (l / width, t / height, r / width, b / height))
                fr = tr.get("frame")
                self.report_wide = None
                if (THERMAL_BOX and self.day is False and fr is not None and tr["last_frame"] == self.frame_id
                        and fr["height"] == 512 and tr["seen"][0] >= THERMAL_TRACK_SCORE and not tr.get("prone_seen")
                        and fr["box"][3] - fr["box"][1] >= THERMAL_MIN_H_PX):
                    # he is in the thermal frame on screen: its boxes have passed the judge every time, a far
                    # night-vision box has not (2 of 32 beyond 45 m missed the body)
                    bl, bt, br, bb = fr["box"]
                    self.report_wide = (self.frame_id, (bl / fr["width"], bt / fr["height"], br / fr["width"], bb / fr["height"]))
                    info["tbox"] = True
                info["report"] = True
        elif not ok and best is not None and best[0] != 0 and best[1] >= ZOOM_SCORE:
            tr["dead"] = True
        self.zoom_log.append(info)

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
        if self.report_req is not None:
            if self.held[REPORT] > 0.5:
                return
            idx, (l, t, r, b) = self.report_req
            image = 1.0
            wide = getattr(self, "report_wide", None)
            if wide is not None and wide[0] == self.frame_id:
                (l, t, r, b), image = wide[1], 0.0
            self.report_req, self.report_wide = None, None
            l, t, r, b = max(0.0, l), max(0.0, t), min(1.0, r), min(1.0, b)
            action[REPORT] = 1.0
            action[REPORT_CLASS] = 0.0
            action[REPORT_IMAGE] = image
            action[REPORT_BOX] = ((l + r) / 2.0, (t + b) / 2.0, r - l, b - t)
            self.reports += 1
            self.report_info.append(self.zoom_log[-1])
            return
        if self.wide_reports and self.wide_frame != self.frame_id:
            self.wide_reports = []                   # their frame has gone: they are judged again on the next one
        if self.wide_reports and self.held[REPORT] <= 0.5 and self.reports < MAX_REPORTS:
            self._press_wide(action)
        req, self.zoom_req = self.zoom_req, None
        if (req is None and CADENCE and self.zoom_wait is None and self.held[ZOOM] <= 0.5
                and self.cands_frame == self.frame_id):
            # the last close-up is back and this frame still shows others worth one
            for prio, i in self.frame_cands:
                t2 = self.tracks[i]
                if t2["last_frame"] == self.frame_id and (self._zoomable(t2) or self._gatherable(t2)):
                    req = (i, prio)
                    break
        if req is None or self.zoom_wait is not None or self.held[ZOOM] > 0.5:
            return
        idx = req[0]
        tr = self.tracks[idx]
        if tr.get("man") is not None and not self._gatherable(tr):
            return                                   # reported on the thermal frame meanwhile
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

    def _press_wide(self, action):
        """Report the next man of the thermal frame on screen, boxed on that frame."""
        q = self.wide_reports.pop(0)
        tr = self.tracks[q["track"]]
        if tr.get("man") is not None or tr["last_frame"] != self.frame_id:
            return
        l, t, r, b = q["box"]
        w, h = float(q["width"]), float(q["height"])
        l, t, r, b = max(0.0, l / w), max(0.0, t / h), min(1.0, r / w), min(1.0, b / h)
        action[REPORT] = 1.0
        action[REPORT_CLASS] = 0.0
        action[REPORT_IMAGE] = 0.0
        action[REPORT_BOX] = ((l + r) / 2.0, (t + b) / 2.0, r - l, b - t)
        self.reports += 1
        xy = q["xy"]
        self.men.append(dict(views=[], deps=[], last_xy=np.array(xy, dtype=float), last_n=self.n,
                             rep_xy=np.array(xy, dtype=float), rep_n=self.n, runner=bool(tr.get("runner")),
                             hist=[(self.n, np.array(xy, dtype=float))], thermal=True))
        tr["man"] = len(self.men) - 1
        tr["reporter"] = True
        tr["xy"] = np.array(xy, dtype=float)
        self._dwell_on(tr["man"])
        info = dict(day=False, wide=round(q["score"], 3), p=round(q["score"], 3), track=q["track"], report=True, thermal=True,
                    xy=[round(float(v), 1) for v in xy], box=[round(float(v), 1) for v in q["box"]], zooms=tr.get("zooms", 0),
                    who=None, why="thermal", cands=[], runner=bool(tr.get("runner")), far=False, n_men=len(self.men))
        self.zoom_log.append(info)
        self.report_info.append(info)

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
        return plan_route(self.fence)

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

    def _camera(self, action, state):
        """At night, which camera and tilt the next frame is taken with: set when a frame arrives, so the gimbal has
        settled long before the next one is taken."""
        if not (FAR_LOOK and self.day is False):
            return
        if self.new_frame or self.cam_cmd is None:
            self.yaw_off = 0.0
            mode = NIGHT_CYCLE[(self.frame_id + 1) % len(NIGHT_CYCLE)]
            tr = None if self.aim_xy is None else dict(xy=self.aim_xy)
            if tr is not None:
                gap = float(np.hypot(*(np.asarray(tr["xy"], dtype=float) - np.asarray(state[POSITION], dtype=float))))
                body = float(self._ground(tr["xy"])[0]) + 0.9
                tilt = math.degrees(math.atan2(body - float(state[HEIGHT]), max(1.0, gap)))
                self.cam_cmd = (1.0, float(np.clip(tilt, -70.0, -8.0)))
            elif mode == "far":
                self.cam_cmd = (1.0, FAR_TILT_DEG)
                self.far_count += 1
                if SIDE_LOOK and self.far_count % 2 == 0:
                    self.yaw_off = self._next_side(state) * SIDE_YAW_DEG
            elif mode == "near":
                self.cam_cmd = (1.0, NIGHT_TILT_DEG)
            else:
                self.cam_cmd = (0.0, NIGHT_TILT_DEG)
        action[THERMAL], action[GIMBAL] = self.cam_cmd[0], self.cam_cmd[1] / 90.0

    def _next_side(self, state):
        """Which side of the leg being flown the route goes on to: +1 right, -1 left, 0 on a short leg or the last."""
        w = self.waypoint
        if self.homing or self.route is None or not 0 <= w < len(self.route):
            return 0.0
        here = np.asarray(state[POSITION], dtype=np.float64)
        leg = self.route[w] - here
        left = float(np.hypot(*leg))
        start = self.route[w - 1] if w > 0 else np.zeros(2)
        if left < 8.0 or float(np.hypot(*(self.route[w] - start))) < SIDE_MIN_LEG_M:
            return 0.0
        right = np.array([leg[1], -leg[0]]) / left
        for j in range(w + 1, min(len(self.route), w + 6)):
            off = float((self.route[j] - self.route[w]) @ right)
            if abs(off) >= 10.0:
                return 1.0 if off > 0 else -1.0
        return 0.0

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
        """The distance through the air from which no man standing there hears the drone, with a margin."""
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
                    # the estimate's direction is a 45 degree sector, itself up to 25 degrees off
                    gain = 1.0 + 0.25 * math.cos(max(0.0, ang - math.radians(48.0)))
        night = 1.2 if self.day is False else 1.0
        return min(HEAR_CAP_M, HEAR_BASE_M * scale * night * gain) + HOLD_MARGIN_M

    def _open(self, tr):
        """A sighting not settled yet that is worth holding off for."""
        if tr.get("man") is not None or tr.get("dead") or tr.get("hold_done") or tr.get("prone_seen"):
            return False
        if self.n - tr["last_n"] > 30 or tr.get("zooms", 0) >= 5:
            return False
        if tr["seen"][0] < HOLD_SCORE and not (tr["hits"] >= 2 and tr["score_sum"] / tr["hits"] >= HOLD_SCORE):
            return False
        if tr.get("zooms", 0) >= 2 and tr.get("best_person", 0.0) < REZOOM_SCORE:
            return False
        if self._inside_by(tr["xy"]) < -FENCE_SLACK_M or float(np.hypot(*tr["xy"])) < DOCK_EXCLUDE_M:
            return False
        for k, M in enumerate(self.men):
            if self._reach_gap(M, tr["xy"]) > GATE_SLACK_M:
                continue
            # a reported man may have walked here: worth the wait only if he is in view somewhere else right now
            live = any(t2 is not tr and t2.get("man") == k and self.n - t2["last_n"] <= 25
                       and float(np.hypot(*(np.asarray(t2["xy"]) - np.asarray(tr["xy"])))) >= COVIS_M for t2 in self.tracks)
            if not live:
                return False
        return True

    def _discs(self, state):
        """The circles on the ground the drone keeps out of: every reported man still thought to be at work, as far
        round him as he could hear it."""
        if not (KEEP_OUT and FAR_LOOK and self.day is False) or self.homing:
            return []
        eye = np.array([state[0], state[1], state[HEIGHT]], dtype=np.float64)
        out = []
        for M in self.men:
            dt = (self.n - M["last_n"]) / 10.0
            if M.get("runner") or dt > KEEP_FORGET_S:
                continue
            xy = np.asarray(M["last_xy"], dtype=np.float64)
            silent = self._silent_m(eye[:2], xy) + KEEP_EXTRA_M + min(KEEP_GROW_MAX_M, KEEP_GROW_MPS * dt)
            drop = eye[2] - (float(self._ground(xy)[0]) + EAR_M)
            out.append((xy, math.sqrt(max(25.0, silent * silent - drop * drop))))
        return out

    def _slide(self, xy, dirn, discs):
        """The direction to fly instead of dirn so as to pass round the circles, and whether it was turned."""
        turned = False
        for c, r in discs:
            rel = np.asarray(xy, dtype=np.float64) - c
            d = float(np.hypot(*rel))
            if d > r + KEEP_NEAR_M:
                continue
            ahead = -float(rel @ dirn)
            if ahead <= 0.0 and d >= r:
                continue                             # flying away from him
            if d >= r and float(np.hypot(*(rel + ahead * dirn))) >= r:
                continue                             # the leg passes clear of him
            radial = rel / max(d, 1e-6)
            tang = np.array([-radial[1], radial[0]])
            if float(tang @ dirn) < 0.0:
                tang = -tang
            out = float(np.clip((r + 3.0 - d) / 5.0, 0.0, 2.0))      # the nearer the edge, the more outward
            for cand in (tang, -tang):
                v = cand + out * radial
                v = v / max(1e-6, float(np.hypot(*v)))
                probe = np.asarray(xy, dtype=np.float64) + 9.0 * v
                if self.fence is None or bool(_clear(self.fence, probe[None], FENCE_INSET_M - 1.0)[0]):
                    dirn, turned = v, True
                    break
            else:
                return None, True                    # no way round inside the fence
        return dirn, turned

    def _dwell_on(self, k):
        """A man was reported: stay and watch his surroundings if he was reported from a stand-off at night."""
        if not (DWELL and FAR_LOOK and self.day is False) or self.dwell_total > DWELL_TOTAL_S * 10:
            return
        M = self.men[k]
        if M.get("runner") or float(np.hypot(*(M["last_xy"] - self.pos_xy))) < DWELL_MIN_M:
            return
        if self.dwell is None:
            self.dwell = dict(men=[k], start=self.n, until=self.n + int(DWELL_S * 10))
        else:
            self.dwell["men"].append(k)
            self.dwell["until"] = min(self.dwell["start"] + int(DWELL_MAX_S * 10), max(self.dwell["until"], self.n + int(DWELL_MORE_S * 10)))

    def _hold(self, state, heading_xy):
        """The speed the route may be flown at so as not to come within earshot of an unsettled sighting, and the
        sighting to face while slowed for it."""
        self.hold_face = None
        eye = np.array([state[0], state[1], state[HEIGHT]], dtype=np.float64)
        limit, face = MAX_HORIZONTAL_MPS, None
        idle = not HOLD or self.reports >= MAX_REPORTS or self.zooms_left <= 5 or self.hold_total > HOLD_TOTAL_S * 10
        for tr in self.tracks:
            if idle or not self._open(tr):
                continue
            ears = np.array([tr["xy"][0], tr["xy"][1], float(self._ground(tr["xy"])[0]) + EAR_M])
            gap = float(np.linalg.norm(ears - eye))
            silent = self._silent_m(eye[:2], tr["xy"])
            if gap < silent - HOLD_MARGIN_M:
                continue                             # he may have heard it already: nothing to gain by waiting
            to = (ears - eye)[:2]
            closing = float(heading_xy @ to) / max(1e-6, float(np.hypot(*to)))
            if closing <= 0.1:
                continue
            v = math.sqrt(2.0 * BRAKE_MPS2 * max(0.0, gap - silent - 1.0)) / closing
            if v < limit:
                limit, face = v, tr
        self.aim_xy = None
        if face is not None and limit < 1.5:
            face["hold_n"] = face.get("hold_n", 0) + 1
            self.hold_total += 1
            if face["hold_n"] > HOLD_TRACK_S * 10:
                face["hold_done"] = True
            self.hold_face = face
            self.aim_xy = np.array(face["xy"], dtype=float)
        if self.dwell is not None:
            if self.n >= self.dwell["until"] or self.dwell_total > DWELL_TOTAL_S * 10:
                self.dwell = None
            else:
                self.dwell_total += 1
                limit = 0.0
                if self.aim_xy is None:
                    self.aim_xy = np.mean([self.men[k]["last_xy"] for k in self.dwell["men"]], axis=0)
        return limit

    def _fly(self, state, action):
        xy = state[POSITION]
        discs = self._discs(state)
        if not self.homing:
            while self.waypoint < len(self.route) and (np.hypot(*(self.route[self.waypoint] - xy)) < WAYPOINT_M or any(
                    float(np.hypot(*(self.route[self.waypoint] - c))) < r + 2.0 for c, r in discs)):
                self.waypoint += 1                   # reached, or within a reported man's earshot: not flown to
            home_s = np.hypot(*xy) / MAX_HORIZONTAL_MPS + HOME_MARGIN_S
            if (self.waypoint >= len(self.route) and SECOND_PASS and self.second + 1 < MAX_PASSES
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
        blocked = False
        if discs and not self.homing and distance > 1e-6:
            dirn, turned = self._slide(xy, to_go / distance, discs)
            if self.slide_wp != self.waypoint:
                self.slide_wp, self.slide_n = self.waypoint, 0
            if turned:
                self.slide_n += 1
            if dirn is None or self.slide_n > KEEP_STUCK_S * 10:
                # no way round, or round and round: give this waypoint up
                if self.waypoint < len(self.route) - 1:
                    self.waypoint += 1
                else:
                    self.route = self.route[:self.waypoint]      # the last one: the route ends here
                blocked = True
            elif turned:
                to_go = dirn * distance
        h = math.radians(state[HEADING])
        want = math.atan2(to_go[0], to_go[1])
        err = (want - h + math.pi) % (2 * math.pi) - math.pi
        if self.homing:
            self.hold_face, self.aim_xy, self.dwell = None, None, None
        limit = self._hold(state, to_go / max(distance, 1e-6)) if not self.homing else MAX_HORIZONTAL_MPS
        if self.aim_xy is not None:
            # slowed for a sighting, or watching a reported man's surroundings: face him, so that he stays in the frame
            aim = np.asarray(self.aim_xy, dtype=float) - np.asarray(xy, dtype=float)
            err_f = (math.atan2(aim[0], aim[1]) - h + math.pi) % (2 * math.pi) - math.pi
            action[3] = np.clip(TURN_GAIN * math.degrees(err_f) / 90.0, -1.0, 1.0)
            speed = min(limit, distance)
        else:
            side = math.radians(self.yaw_off) if (self.yaw_off and not self.homing) else 0.0
            err_y = (want + side - h + math.pi) % (2 * math.pi) - math.pi
            # on a leg the side looks swing the nose out and back within a frame; the path itself does not turn
            quick = SIDE_LOOK and self.day is False and self.far_count > 0 and abs(err) < math.radians(45.0)
            if distance > 1.0:
                action[3] = np.clip((SIDE_TURN_GAIN if quick else TURN_GAIN) * math.degrees(err_y) / 90.0, -1.0, 1.0)
            speed = min(MAX_HORIZONTAL_MPS, distance, math.sqrt(2.0 * BRAKE_MPS2 * distance))
            if not quick:
                speed *= max(0.2, math.cos(err)) if abs(err) < math.pi / 2 else 0.2
            speed = min(speed, limit)
        if blocked:
            speed = 0.0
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
