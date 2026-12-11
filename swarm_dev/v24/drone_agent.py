"""Swarm Sentinel agent: a full patrol that looks ahead with the thermal camera and reports the people it finds.

Flight: lanes 25 m apart, planned from the fence in the site map, flown facing the direction of travel at about
17 m over the ground. The gimbal looks 45 degrees down, so each frame sees a band from about 12 m to 34 m ahead,
and colour and thermal frames alternate: colour for the coverage under and around the lane, thermal to find people
by day and by night. The ground under the drone is estimated from the laser points measured ahead of it.

Confirmation: a candidate is never reported from the wide frame. The agent zooms on it (3x by day, 7x with night
vision at night) and a third network, model_zoom.onnx, must find a person at the centre of the close-up; the report is
then boxed on the zoom image, where the person is large and his box is tight.

Detection: two small CenterNet-style networks find people, dogs, vehicles and birds: model_night.onnx in thermal
frames at night, model_day.onnx in colour frames by day (by day a thief is barely visible in thermal). Day or night is
read on the climb out: the ground sensor reaches 16 m by day but only 8 m at night.
Each person detection is placed on the ground through the camera's geometry and joined to a track. A track is
reported once it has been seen in at least two frames with a confident score, stands inside the fence, and is not
within reach of a man already reported, so a man is never reported twice.

v20 (against v19, measured on seed-checked 128-bit world seeds as validators fly them):
- Same man or another: a rule fitted on the agent's own decisions in recorded patrols weighs the look distance of the
  close-up against each man already reported, with how far apart and how long ago (SAME_RULE). v19 trusted the look
  only at its extremes and otherwise left it to a 35 m gate, which let lone men who walked off be reported again and
  held crew mates working nearby; repeats were the largest share of its false alarms.
- A man at the fence is only reported once placed 1 m inside it (REPORT_INSIDE_M); until then he is looked at again
  now and then. v19 reported men up to 2 m outside: a false alarm that also hid the man when he came in.
- A lone reported man's walking disc stays at its cap instead of shrinking back to the 35 m gate (DISC_CAP).
- At night a close-up confirms a person from 0.6 (was 0.7): most thieves' close-ups between 0.6 and 0.7 were missed.
- Networks retrained on the seed-checked collection with hard-example mining (see train62.py).
"""

import math
import os

import numpy as np

ACTION_DIM = 24
MAX_HORIZONTAL_MPS = 5.0
CRUISE_HEIGHT_M = 17.0
LANE_SPACING_M = 25.0
NIGHT_LANE_M = float(os.environ.get("SP_NIGHT_LANE", 18.0))   # 0: as by day
TILT_DEG = float(os.environ.get("SP_DTILT", -45.0))          # by day, and on the climb
NIGHT_TILT_DEG = float(os.environ.get("SP_NTILT", -45.0))    # at night: thermal sees people far off
FENCE_INSET_M = 4.0
LEG_MARGIN_M = 1.5
CORNER_STEP_M = 3.0
SAMPLE_M = 1.0
WAYPOINT_M = 2.0
BRAKE_MPS2 = 1.5
HOME_MARGIN_S = 30.0
# the patrol lasts 390 s and the first sweep ends near 240 s; thieves keep arriving until 236 s, so the time left goes
# on a second sweep across the first one's lanes, cut short by the trip home
SECOND_PASS = os.environ.get("SP_SECOND", "1") == "1"
MAX_PASSES = int(os.environ.get("SP_PASSES", "8"))           # sweeps flown in all, while time allows
SECOND_MIN_S = float(os.environ.get("SP_SECMIN", 15.0))                                     # not worth starting with less flying time than this
TURN_GAIN = 2.0
GROUND_PCT = 30.0
PLACE_FEET = os.environ.get("SP_FEET", "1") == "1"
NIGHT_COLOUR = os.environ.get("SP_NCOL", "1") == "1"
NCOL_CAND = float(os.environ.get("SP_NCOL_CAND", 0.5))
NEW_GROUND = os.environ.get("SP_GROUND", "1") == "1"

# detection and reporting
CLASSES = ("person", "dog", "vehicle", "bird")
STRIDE = 4
DET_THRESH = float(os.environ.get("SP_DET", 0.25))      # a candidate
# a report needs this score in the frame it is made on, and this mean over the track: (night, day)
REPORT_SCORE = (float(os.environ.get("SP_REP_N", 0.5)), float(os.environ.get("SP_REP_D", 0.5)))
TRACK_SCORE = (float(os.environ.get("SP_TRK_N", 0.4)), float(os.environ.get("SP_TRK_D", 0.45)))
# by day the wide lens sees far up the frame, where a detection lands 10-40 m off on the ground: use only the
# lower part of the frame, where it lands within a few metres
DAY_MIN_V = float(os.environ.get("SP_MINV", 0.33))
DAY_GROUND_M = 10.0                                      # a ground reading this far (and in range) means daylight
DECIDE_HEIGHT_M = 15.0                                   # climbed this high without one: night
MIN_HITS = int(os.environ.get("SP_HITS", 2))
GATE_M = 3.5                                             # a detection joins a track this close
REPORTED_GATE_M = 5.0                                    # no new report this close to a man already reported
FENCE_SLACK_M = 2.0                                      # a man placed this far outside the fence may still be inside
# ... but he is only reported once placed this far inside it: a man at the fence is often still outside, and a report
# on him then is a false alarm that also hides him (as reported) when he does come in. Until then he is looked at
# again now and then, and reported once he is in. (139 recorded patrols: 1 m inside defers 18 of 221 confirmed
# sightings of men inside, most reported later, and stops 17 of the 21 sightings of men still outside.)
REPORT_INSIDE_M = float(os.environ.get("SP_FENCE_IN", 1.0))   # 0 m let more men still outside through (v22 on 120 dev seeds)
DEFER_LOOK_DECISIONS = int(os.environ.get("SP_DEFER_WAIT", 60))   # a deferred man is looked at again after 6 s
DEFER_EXTRA_ZOOMS = 3                                    # ... with this many looks more than a track normally gets
MAX_REPORTS = 20
MAX_REPORT_HAG_M = float(os.environ.get("SP_HAG", 21.0))   # the rules void a report from a frame above 24 m
MIN_REPORT_HAG_M = 12.0                                    # below this at cruise, the ground estimate has failed
THERMAL_VFOV_DEG = 2.0 * math.degrees(math.atan(math.tan(math.radians(22.5)) * 512 / math.hypot(640, 512)))
COLOUR_VFOV_DEG = 2.0 * math.degrees(math.atan(math.tan(math.radians(41.0)) * 480 / math.hypot(640, 480)))

POSITION, HEADING, HEIGHT, TILT, TIME_LEFT = slice(0, 2), 3, 7, 8, 9
LASER_PT, LASER_STATUS, GROUND, PHASE, FEED, FRAME_AGE = slice(15, 18), 18, 19, 23, 24, 25
LASER_NORMAL, OUT_OF_RANGE_M = 0, 60.0
DOCKED, FLYING = 0, 2
GIMBAL, THERMAL, NIGHT_MODE = 4, 5, 6
REPORT, REPORT_CLASS, REPORT_IMAGE, REPORT_BOX = 14, 15, 16, slice(17, 21)
NIGHT_VISION, ZOOM, ZOOM_LENS, ZOOM_BOX = 7, 8, 9, slice(10, 14)
ZOOM_LENS_STATE, ZOOM_AGE, ZOOMS_LEFT = 28, 29, 30
CAND_SCORE = float(os.environ.get("SP_CAND", 0.35))     # a wide detection this strong is worth a zoom
ZOOM_SCORE = float(os.environ.get("SP_ZOOM", 0.6))      # the zoom network's score that confirms a person by day
# ... and at night: in 139 recorded patrols 22 close-ups of thieves scored 0.6-0.7 at night against 2 of anything else
NIGHT_ZOOM_SCORE = float(os.environ.get("SP_NZOOM", 0.55))
# two close-ups of one track that each half agree confirm him: (each at least, mean by day, mean at night)
FUSE = os.environ.get("SP_FUSE", "1") == "1"
FUSE_EACH, FUSE_MEAN = 0.45, (0.62, 0.55)
FUSE_APART_DECISIONS = 20                                # the two close-ups at least 2 s apart
FUSE_INSIDE_M = 1.5                                      # ... of a man this far inside the fence
DOG_VETO = 0.5                                           # a close-up of the track that saw a dog this sure
REZOOM_SCORE = 0.40                                      # a track whose best close-up scored this earns more looks
MAX_ZOOMS_SURE = int(os.environ.get("SP_ZPT2", 4))
REZOOM_DECISIONS = 30                                    # at least 3 s between looks at one track
PERSIST = os.environ.get("SP_PERSIST", "1") == "1"
PERSIST_HITS, PERSIST_MEAN, PERSIST_EXTRA = 3, 0.5, 2
MATE_LOOKS = os.environ.get("SP_MATE_LOOKS", "1") == "1"
DOCK_EXCLUDE_M = float(os.environ.get("SP_DOCKX", 7.0))  # thieves stay 8 m from the dock, dogs 6 m
# the same man again: a lone reported man is held in a disc that grows at his speed since he was last seen
SPEED_DISC = os.environ.get("SP_SDISC", "1") == "1"
WALK_MPS, RUN_MPS, RUNNER_MPS = 1.8, 6.0, 2.5
SPEED_DISC_MAX_S, SPEED_DISC_MAX_SHARE = 90.0, 0.6
# a disc grown past its cap stays at the cap (1) instead of shrinking back to the 35 m gate (0): a lone man who walked
# 40 m in half a minute is far likelier than a mate standing exactly there
DISC_CAP = os.environ.get("SP_DISC_CAP", "1") == "1"
# a man seen in the same wide frame as a reported man, this far from him, is another man
COVIS = os.environ.get("SP_COVIS", "1") == "1"
COVIS_M, COVIS_SCORE = float(os.environ.get("SP_COVIS_M", 6.0)), 0.5   # 3 m let one man's two detections (body, shadow) clear him: a repeat
# a reported man is looked at again (up to GALLERY_LOOKS more close-ups, the first GALLERY_S after his report) so that
# later sightings are matched against more than the one look he was reported on: in v21 every repeat report had been
# matched against a single look. A look joins his gallery only when it clearly matches it (a mate standing where he
# stood must not)
GALLERY = os.environ.get("SP_GALLERY", "1") == "1"
GALLERY_LOOKS, GALLERY_S, GALLERY_GAP = 2, 20.0, 25
GALLERY_MATCH = (0.8, 0.5)                               # (night, day) look distance to join the gallery
GALLERY_PENALTY = 0.6                                    # behind every unreported candidate for the camera
MAX_ZOOMS_PER_TRACK = int(os.environ.get("SP_ZPT", 2))
ZOOM_WAIT_DECISIONS = 8                                  # a close-up not back after this many decisions is lost
# a thief walks or runs off between passes: a second report this near an earlier one is far likelier to be the same
# man again than a second thief (24 seeds: all 14 repeats lay within 35 m, 3 of 7 second thieves did)
REPEAT_GATE_M = float(os.environ.get("SP_REPEAT", 35.0))
CENTRE_SHARE = 0.25                                      # a confirmed person stands this near the zoom's centre
# telling men apart by how they look: model_reid.onnx maps a 7x close-up of a confirmed man (his box, 96 x 48) to a
# unit vector; two close-ups nearer than REID_SAME (squared distance) show one man, further than REID_DIFF two men.
# (day, night) pairs: clothes tell men apart by day; the night-vision picture is grey and says less.
REID = os.environ.get("SP_REID", "1") == "1"
# thresholds from held-out close-ups boxed by the zoom net: SAME lets ~2 % of crew-mate pairs through, DIFF ~2 % of
# same-man pairs
REID_SAME = (float(os.environ.get("SP_RSAME_N", 0.34)), float(os.environ.get("SP_RSAME_D", 0.34)))
REID_DIFF = (float(os.environ.get("SP_RDIFF_N", 1.35)), float(os.environ.get("SP_RDIFF_D", 1.2)))
REID_ZOOMS = int(os.environ.get("SP_RZOOMS", 2))         # looks at a man the position gate holds, to see who he is
REID_H, REID_W = 128, 64                                 # the look network's crop (reid63.py: a residual net)
# The same-man rule fitted on the agent's own decisions in recorded patrols (fit_same.py): for each man already
# reported that has a look on file, P(same) from the look distance d, how far apart they are placed (m) and how long
# since that man was last seen (s); the man is held when any reported man is the same at P > 0.5. A reported man
# without a look on file still holds by the position gate. Between the look thresholds above, today's rule left the
# decision to the 35 m gate: it let through lone men who walked 40-120 m and held crew mates working 3-35 m apart.
# Fitted on 399 seed-checked patrols (1,636 pairs); on held-out patrols (5-fold by seed) it let through 36 repeats
# instead of 98 and held back 60 new men instead of 110. The agent's placed positions have heavy tails (one sighting
# in eight of the same man lands beyond walking reach of the last), so the look carries the decision and position
# only shades it.
SAME_RULE = os.environ.get("SP_RULE", "1") == "1"
# at night the look says less: a crew mate is held as the man reported only when that is likelier than 0.65
SAME_THETA_NIGHT = float(os.environ.get("SP_THETA_N", 0.65))
# weights on (1, d, log1p(m), log1p(s), night, d * night, log1p(m) - log1p(s)); fitted with the look network shipped
# (model_reid.onnx), whose distances they are calibrated to: a new look network needs a new fit
SAME_W = (6.0353, -7.4090, -0.4148, 0.0699, 0.4013, 2.0508, -0.4847)
TAKE_OFF, RETURN_HOME = 21, 22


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


def _lanes(fence, heading_deg, spacing=None):
    h = math.radians(heading_deg)
    along, across = np.array([math.sin(h), math.cos(h)]), np.array([math.cos(h), -math.sin(h)])
    lo, hi = (fence @ along).min(), (fence @ along).max()
    t = np.arange(lo, hi + SAMPLE_M, SAMPLE_M)
    low, high = (fence @ across).min(), (fence @ across).max()
    count = max(1, math.ceil((high - low) / (spacing or LANE_SPACING_M)))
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


def plan_route(fence, spacing=None, headings=None):
    """The shortest lane sweep over twelve headings from the dock, going round the fence's bends where it must."""
    sweeps = [route for heading in (headings if headings is not None else range(0, 180, 15))
              for lanes in [_lanes(fence, heading, spacing)]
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


# ------------------------------------------------------------------------------------------------ terrain

class Terrain:
    """Ground heights above the dock from the laser points met ahead, read back when the drone flies over them."""

    def __init__(self):
        self.pts = np.zeros((0, 3))
        self.last = 0.0

    def add(self, p):
        self.pts = np.vstack([self.pts, p[None]])[-400:]

    def at(self, xy, radius=6.0, reach=25.0, update=True):
        """The lower of a low share of the readings close by and a plane fitted to those around."""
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


GROUND_CELL_M = 4.0
OBJECT_MARGIN_M = 0.5
NEAR_CELLS_M, FAR_CELLS_M = 12.0, 40.0


class Ground:
    """Where the ground is, for placing what the cameras see on it (the flight keeps to Terrain).

    The laser reads the first surface at the crosshair once a second, and a third of its readings land on a panel
    table, 1 to 3.5 m above the ground; Terrain kept only the last 40 s of them and extrapolated a tilted plane from
    points along one flight line, so 1 detection in 10 was placed 5 to 20 m off along the line of sight. Here every
    reading is kept on a 4 m grid, readings on the tables and buildings of the site map are left out, each cell holds
    the low share of its readings, and a place is read between the cells around it by distance.
    """

    def __init__(self, fallback):
        self.fallback = fallback
        self.cells = {}
        self.rects = np.zeros((0, 6))      # centre x, y, long axis x, y, half length, half width
        self.last_pt = None
        self.arr = None

    def set_site(self, site_map):
        """The table and building footprints of the site map: (centre east, centre north, length, width, heading)."""
        try:
            sm = np.asarray(site_map, dtype=np.float64)
            off = 1 + 2 * 64 + 1 + 2 * 64
            rects = []
            for start, cap in ((off, 64), (off + 1 + 5 * 64, 16)):
                n = min(cap, int(round(sm[start])))
                for cx, cy, length, width, heading in sm[start + 1:start + 1 + 5 * n].reshape(n, 5):
                    h = math.radians(heading)
                    rects.append((cx, cy, math.sin(h), math.cos(h), length / 2 + OBJECT_MARGIN_M, width / 2 + OBJECT_MARGIN_M))
            self.rects = np.array(rects, dtype=np.float64).reshape(-1, 6)
        except Exception:  # noqa: BLE001 - no footprints: every reading counts
            self.rects = np.zeros((0, 6))

    def _on_object(self, x, y):
        if not len(self.rects):
            return False
        r = self.rects
        dx, dy = x - r[:, 0], y - r[:, 1]
        along = dx * r[:, 2] + dy * r[:, 3]
        across = dx * r[:, 3] - dy * r[:, 2]
        return bool(np.any((np.abs(along) <= r[:, 4]) & (np.abs(across) <= r[:, 5])))

    def add(self, p):
        key = (round(float(p[0]), 2), round(float(p[1]), 2), round(float(p[2]), 2))
        if key == self.last_pt:
            return                                    # the same reading, held until the next one
        self.last_pt = key
        if self._on_object(p[0], p[1]):
            return
        cell = (int(math.floor(p[0] / GROUND_CELL_M)), int(math.floor(p[1] / GROUND_CELL_M)))
        heights = self.cells.setdefault(cell, [])
        heights.append(float(p[2]))
        if len(heights) > 20:
            heights.pop(0)
        self.arr = None

    def _cells(self):
        if self.arr is None:
            keys = list(self.cells)
            centres = (np.array(keys, dtype=np.float64) + 0.5) * GROUND_CELL_M
            lows = np.array([float(np.percentile(self.cells[k], GROUND_PCT)) if len(self.cells[k]) >= 3
                             else min(self.cells[k]) for k in keys])
            self.arr = (centres, lows)
        return self.arr

    def at(self, xy, update=False):
        if not self.cells:
            return self.fallback.at(xy, update=False)
        centres, lows = self._cells()
        d = np.hypot(centres[:, 0] - xy[0], centres[:, 1] - xy[1])
        for reach in (NEAR_CELLS_M, FAR_CELLS_M):
            near = d < reach
            if near.any():
                w = 1.0 / (d[near] ** 2 + 4.0)
                return float(np.sum(w * lows[near]) / np.sum(w))
        return float(lows[int(np.argmin(d))])


# ------------------------------------------------------------------------------------------------ detection

class Detector:
    """The ONNX detector, or nothing when the model or onnxruntime is missing."""

    def __init__(self, name):
        self.session = None
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), name)
        try:
            import onnxruntime as ort
            so = ort.SessionOptions()
            so.intra_op_num_threads = 2
            so.inter_op_num_threads = 1
            self.session = ort.InferenceSession(path, so, providers=["CPUExecutionProvider"])
        except Exception:  # noqa: BLE001 - a patrol without the detector still flies and searches
            self.session = None

    def __call__(self, image):
        """Detections in one frame: (class, score, left, top, right, bottom) in pixels."""
        if self.session is None:
            return []
        x = np.ascontiguousarray(np.asarray(image, dtype=np.float32).transpose(2, 0, 1)[None])
        out = self.session.run(None, {"x": x})[0][0]
        return decode(out)


class Embedder:
    """The look network, or nothing when the model or onnxruntime is missing."""

    def __init__(self, name):
        self.session = None
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), name)
        try:
            import onnxruntime as ort
            so = ort.SessionOptions()
            so.intra_op_num_threads = 1
            so.inter_op_num_threads = 1
            self.session = ort.InferenceSession(path, so, providers=["CPUExecutionProvider"])
            self.embed(np.zeros((480, 640, 3), dtype=np.float32), (300.0, 200.0, 340.0, 300.0))
        except Exception:  # noqa: BLE001 - without it the agent keeps to the position gate alone
            self.session = None

    def embed(self, image, box):
        """The unit vector of the man boxed (left, top, right, bottom, pixels) on a close-up, or None."""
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
            except Exception:  # noqa: BLE001 - no OpenCV: nearest pixels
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


def ground_point(state, u, v, width, height, vfov_deg, terrain):
    """Where the ray through pixel (u, v) of the frame meets the ground, east and north from the dock."""
    h = math.radians(float(state[HEADING]))
    t = math.radians(float(state[TILT]))
    fwd = np.array([math.sin(h) * math.cos(t), math.cos(h) * math.cos(t), math.sin(t)])
    up = np.array([-math.sin(h) * math.sin(t), -math.cos(h) * math.sin(t), math.cos(t)])
    right = np.cross(fwd, up)
    f = (height / 2.0) / math.tan(math.radians(vfov_deg) / 2.0)
    ray = fwd + ((u - width / 2.0) / f) * right - ((v - height / 2.0) / f) * up
    eye = np.array([state[0], state[1], state[HEIGHT]], dtype=float)
    if ray[2] > -1e-3:
        return None
    z = terrain.at(eye[:2], update=False)
    for _ in range(3):
        k = (z - eye[2]) / ray[2]
        xy = eye[:2] + k * ray[:2]
        z = terrain.at(xy, update=False)
    return xy


# ------------------------------------------------------------------------------------------------ controller

class DroneFlightController:
    def __init__(self):
        self.detectors = (Detector("model_night.onnx"), Detector("model_day.onnx"))
        self.zoom_net = Detector("model_zoom.onnx")
        # at night the colour frames (night mode) see men the narrow thermal frame misses: a detector of their own
        self.night_colour = Detector("model_night_colour.onnx") if NIGHT_COLOUR else None
        self.reid = Embedder("model_reid.onnx")
        for net, shape in ((self.detectors[0], (512, 640, 1)), (self.detectors[1], (480, 640, 3)),
                           (self.zoom_net, (480, 640, 3)),
                           *(((self.night_colour, (480, 640, 3)),) if self.night_colour is not None else ())):
            try:
                net(np.zeros(shape, dtype=np.float32))     # the first run of a session is slow: not in a patrol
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
        self.spacing = None                       # lane spacing of the sweeps (None: LANE_SPACING_M)
        self.ground = Ground(self.terrain)        # placing what the cameras see (the flight keeps to Terrain)
        self.held = np.zeros(ACTION_DIM, dtype=np.float32)
        self.n = 0
        self.last_age = None
        self.frame_id = 0
        self.tracks = []          # dict(xy, hits, score_sum, last_frame, reported)
        self.pending = []         # reports for the frame on screen: (frame_id, box)
        self.reports = 0
        self.log = []
        self.day = None           # None until the climb out decides it
        self.max_ground = 0.0
        self.report_info = []     # features of each report made, for development
        self.zoom_log = []        # every close-up read, for development
        self.zooms_left = 80
        self.zoom_req = None      # (track, cx, cy) to ask for on this decision
        self.zoom_wait = None     # (track, decision asked)
        self.last_zoom_age = None
        self.report_req = None    # (track, box on the zoom image)
        self.last_zoom_lens = 0.0
        self.last_key = None      # the state the last action answered: a retried decision gets the same answer
        self.last_action = None
        self.park_area = None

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
        if self.route is None:
            self.route = self._read_route(observation.get("site_map"))
        action = np.zeros(ACTION_DIM, dtype=np.float32)
        action[GIMBAL] = (NIGHT_TILT_DEG if self.day is False else TILT_DEG) / 90.0
        action[NIGHT_MODE] = 1.0
        action[NIGHT_VISION] = 1.0 if self.day is False else 0.0   # lights the 7x close-ups at night
        # by day colour only (it finds and covers); at night thermal finds and colour (night mode) covers
        action[THERMAL] = 0.0 if self.day else (1.0 if (self.day is None or (self.n // 5) % 2) else 0.0)
        self.n += 1
        if int(round(state[LASER_STATUS])) == LASER_NORMAL:
            self.terrain.add(state[LASER_PT])
            self.ground.add(np.asarray(state[LASER_PT], dtype=np.float64))
        phase = int(round(state[PHASE]))
        self._daylight(state, phase)
        self._look(observation, state, phase)
        self._zoom_back(observation, state)
        if phase == DOCKED:
            self._press(action, TAKE_OFF)
        elif phase == FLYING:
            self._fly(state, action)
        self._buttons(action)
        self.held = action
        return action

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
            if NIGHT_LANE_M and self.fence is not None and self.waypoint == 0:
                # at night the thermal frame, which finds the men, covers a 13 to 22 m strip: lanes 25 m apart left
                # men between the strips, seen only in the dark colour frames
                # the day plan's lane direction, lanes closer: two sweeps to weigh instead of twenty-four
                legs = np.diff(self.route, axis=0) if len(self.route) > 1 else np.array([[0.0, 1.0]])
                d = legs[int(np.argmax(np.hypot(legs[:, 0], legs[:, 1])))]
                heading = math.degrees(math.atan2(d[0], d[1])) % 180.0
                route = plan_route(self.fence, NIGHT_LANE_M, headings=[heading])
                if len(route):
                    self.route, self.spacing = route, NIGHT_LANE_M

    def _look(self, observation, state, phase):
        age = float(state[FRAME_AGE])
        new = self.last_age is None or age < self.last_age - 1e-6
        self.last_age = age
        if not new:
            return
        self.frame_id += 1
        for _fid, _box, idx in self.pending:
            # a report whose frame has gone was never made: the man is still to report
            self.tracks[idx]["reported"] = False
        self.pending = []
        feed = int(round(state[FEED]))
        colour_night = (self.night_colour is not None and self.night_colour.session is not None and self.day is False
                        and feed == 0)
        if phase < 1 or self.day is None or (feed != (0 if self.day else 1) and not colour_night):
            return
        if colour_night:
            image, vfov, net, cand = observation["rgb"], COLOUR_VFOV_DEG, self.night_colour, NCOL_CAND
        else:
            image = observation["rgb"] if self.day else observation["thermal"]
            vfov = COLOUR_VFOV_DEG if self.day else THERMAL_VFOV_DEG
            net, cand = self.detectors[int(self.day)], CAND_SCORE
        dets = [d for d in net(image) if d[0] == 0]
        # one man gives one detection: drop a weaker box overlapping a stronger one
        kept = []
        for d in dets:
            if (self.day or colour_night) and (d[3] + d[5]) / 2.0 < DAY_MIN_V * image.shape[0]:
                continue
            if all(_iou(d[2:], k[2:]) < 0.2 for k in kept):
                kept.append(d)
        height, width = image.shape[:2]
        hag = float(state[HEIGHT]) - self.terrain.at(np.asarray(state[POSITION], dtype=float), update=False)
        used = set()
        placed = []
        for d in kept:
            # placed by his feet (the box bottom): through the box centre, at his waist, the ray met the ground
            # a metre or more beyond him
            v = d[5] if PLACE_FEET else (d[3] + d[5]) / 2.0
            xy = ground_point(state, (d[2] + d[4]) / 2.0, v, width, height, vfov, self.ground if NEW_GROUND else self.terrain)
            if xy is not None:
                placed.append((d, xy))
        # every detection-track pair inside its gate, nearest first, so a far detection never takes a near man's track
        pairs = []
        for j, (_d, xy) in enumerate(placed):
            for i, tr in enumerate(self.tracks):
                dist = float(np.hypot(*(tr["xy"] - xy)))
                gate = GATE_M + 1.5 * min(4.0, (self.frame_id - tr["last_frame"]) * 0.5)
                if tr["reported"]:
                    gate = GATE_M                        # a reported man never absorbs a mate working beside him
                if dist < gate:
                    pairs.append((dist, j, i))
        match = {}
        for dist, j, i in sorted(pairs):
            if j not in match and i not in match.values():
                match[j] = i
        frame_tracks = []
        for j, ((c, score, l, t, r, b), xy) in enumerate(placed):
            best = match.get(j)
            if best is not None and best in used:
                best = None
            if best is None:
                self.tracks.append(dict(xy=xy, hits=0, score_sum=0.0, last_frame=self.frame_id, reported=False))
                best = len(self.tracks) - 1
            tr = self.tracks[best]
            used.add(best)
            if tr["reported"] and tr["hits"] > 0 and "last_n" in tr:
                dt = (self.n - tr["last_n"]) / 10.0
                moved = float(np.hypot(*(tr["xy"] - xy)))
                if dt >= 0.5 and moved >= 3.0 and moved / dt >= RUNNER_MPS:
                    tr["runner"] = True
            tr["last_n"] = self.n
            frame_tracks.append((tr, score, xy))
            if tr["last_frame"] != self.frame_id or tr["hits"] == 0:
                tr["hits"] += 1
                tr["score_sum"] += score
            tr["xy"] = 0.5 * tr["xy"] + 0.5 * xy if tr["hits"] > 1 else xy
            tr["last_frame"] = self.frame_id
            self.log.append((self.frame_id, round(score, 3), [round(float(v), 1) for v in xy], best))
            tr["seen"] = (score, (l + r) / 2.0 / width, (t + b) / 2.0 / height)
            eff = score - (GALLERY_PENALTY if tr["reported"] else 0.0)
            if (MIN_REPORT_HAG_M <= hag <= MAX_REPORT_HAG_M and score >= cand and self._zoomable(tr, xy)
                    and (self.zoom_req is None or eff > self.zoom_req[3])):
                self.zoom_req = (best, tr["seen"][1], tr["seen"][2], eff, hag)
        if COVIS:
            for a, sa, xa in frame_tracks:
                if not a["reported"] or sa < COVIS_SCORE:
                    continue
                for b2, sb, xb in frame_tracks:
                    if b2 is not a and not b2["reported"] and sb >= COVIS_SCORE and float(np.hypot(*(xa - xb))) >= COVIS_M:
                        b2.setdefault("distinct", set()).add(id(a))

    def _zoomable(self, tr, xy):
        """A track still worth a close-up: not reported, not ruled out, inside the fence, and zooms to spare."""
        cap = MAX_ZOOMS_SURE + (DEFER_EXTRA_ZOOMS if tr.get("deferred") else 0)
        steady0 = PERSIST and tr["hits"] >= PERSIST_HITS and tr["score_sum"] / max(1, tr["hits"]) >= PERSIST_MEAN
        if tr["reported"]:
            return (GALLERY and self._reid_on() and tr.get("gallery", 0) < GALLERY_LOOKS and "rep_n" in tr
                    and (self.n - tr["rep_n"]) / 10.0 <= GALLERY_S and self.n - tr.get("zoom_n", -999) >= GALLERY_GAP
                    and self.zoom_wait is None and self.report_req is None and self.zooms_left > 20)
        if tr.get("zooms", 0) >= cap + (PERSIST_EXTRA if steady0 else 0) or self.reports >= MAX_REPORTS:
            return False
        if self.zoom_wait is not None or self.report_req is not None or self.zooms_left <= 0:
            return False
        if tr.get("deferred") and self.n - tr.get("zoom_n", -999) < DEFER_LOOK_DECISIONS:
            return False
        if SAME_RULE and tr.get("reid_same"):
            return False                     # looked like a man already reported: more looks only risk a repeat
        if self.fence is not None:
            inside = bool(_inside(self.fence, xy[None])[0])
            if not inside and float(_edge_distance(self.fence, xy[None])[0]) > FENCE_SLACK_M:
                return False
        if float(np.hypot(*xy)) < DOCK_EXCLUDE_M:
            return False
        if tr.get("zooms", 0) >= 2:
            if self.n - tr.get("zoom_n", -999) < REZOOM_DECISIONS:
                return False
            # a track the wide camera keeps finding is a man more often than not: a weak or missed close-up of him
            # earns more looks (a miss costs as much as a false alarm, a close-up costs nothing)
            steady = PERSIST and tr["hits"] >= PERSIST_HITS and tr["score_sum"] / max(1, tr["hits"]) >= PERSIST_MEAN
            if tr.get("best_person", 0.0) < REZOOM_SCORE and not steady:
                return False
            if steady and tr.get("zooms", 0) >= cap + PERSIST_EXTRA:
                return False
        if not self._same_man(tr, xy):
            return True
        looks = MAX_ZOOMS_SURE if (SAME_RULE and MATE_LOOKS) else REID_ZOOMS
        return self._reid_on() and tr.get("zooms", 0) < looks and not tr.get("reid_same")

    def _reid_on(self):
        return REID and self.reid.session is not None and self.day is not None

    def _rule_same(self, tr, emb):
        """The reported man this confirmed sighting most likely is (P(same) > 0.5 by the fitted rule), or None."""
        reported = [o for o in self.tracks if o is not tr and o["reported"]]
        apart = tr.get("distinct", set())
        night = 0.0 if self.day else 1.0
        best, best_p = None, (SAME_THETA_NIGHT if not self.day else 0.5)
        for o in reported:
            if id(o) in apart:
                continue                          # seen in one frame apart from him: another man
            # where and when he was reported, as the rule was fitted (replay.py on the recorded close-ups)
            rep_xy = o.get("rep_xy", o["xy"])
            dist = float(np.hypot(*(rep_xy - tr["xy"])))
            if not o.get("emb"):
                if float(np.hypot(*(o["xy"] - tr["xy"]))) < self._gate(o, len(reported)):
                    return o
                continue
            d = min(float(np.sum((emb - e) ** 2)) for e in o["emb"])
            dt = (self.n - o["rep_n"]) / 10.0 if "rep_n" in o else ((self.n - o["last_n"]) / 10.0 if "last_n" in o else 60.0)
            ld, lt = math.log1p(dist), math.log1p(max(0.0, dt))
            x = (1.0, d, ld, lt, night, d * night, ld - lt)
            z = sum(w * v for w, v in zip(SAME_W, x))
            p = 1.0 / (1.0 + math.exp(-max(-50.0, min(50.0, z))))
            if p > best_p:
                best, best_p = o, p
        return best

    def _deep_inside(self, xy):
        """Whether a man placed at xy stands at least REPORT_INSIDE_M inside the fence (no fence known: yes)."""
        if self.fence is None or REPORT_INSIDE_M <= -FENCE_SLACK_M:
            return True
        if not bool(_inside(self.fence, xy[None])[0]):
            return False
        return float(_edge_distance(self.fence, xy[None])[0]) >= REPORT_INSIDE_M

    def _identity(self, tr, emb):
        """What the close-up's look says next to every reported man: (same, cleared), where same is a reported man he
        surely is and cleared the reported men he surely is not."""
        k = int(bool(self.day))
        same, cleared = None, set()
        for other in self.tracks:
            if other is tr or not other["reported"] or not other.get("emb"):
                continue
            d = min(float(np.sum((emb - e) ** 2)) for e in other["emb"])
            if d < REID_SAME[k]:
                same = other
            elif d > REID_DIFF[k]:
                cleared.add(id(other))
        return same, cleared

    def _gate(self, other, n_reported):
        """How near a reported man another sighting must be to be him again."""
        if not SPEED_DISC or n_reported != 1 or "last_n" not in other:
            return REPEAT_GATE_M
        dt = (self.n - other["last_n"]) / 10.0
        radius = (RUN_MPS if other.get("runner") else WALK_MPS) * dt + 3.0
        if self.park_area is None and self.fence is not None:
            x, y = self.fence[:, 0], self.fence[:, 1]
            self.park_area = 0.5 * abs(float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))))
        cap = math.sqrt(SPEED_DISC_MAX_SHARE * self.park_area / math.pi) if self.park_area else None
        if dt > SPEED_DISC_MAX_S or (cap is not None and radius > cap):
            if DISC_CAP and cap is not None:
                return max(REPEAT_GATE_M, cap)
            return REPEAT_GATE_M
        return max(REPEAT_GATE_M, radius)

    def _same_man(self, tr, xy):
        """Whether a sighting at xy is likely a man already reported (and so must not be reported again)."""
        reported = [o for o in self.tracks if o is not tr and o["reported"]]
        apart = tr.get("distinct", set())
        for other in reported:
            if id(other) in apart:
                continue
            if float(np.hypot(*(other["xy"] - xy))) < self._gate(other, len(reported)):
                return True
        return False

    def _zoom_back(self, observation, state):
        """Read a close-up the moment it arrives: a person at its centre is reported, boxed on the zoom image."""
        self.zooms_left = int(round(state[ZOOMS_LEFT]))
        age = float(state[ZOOM_AGE])
        lens = float(state[ZOOM_LENS_STATE])
        # the first close-up of a patrol shows as the lens leaving 0 (its age reads 0 before any close-up)
        new = (self.last_zoom_age is not None and age < self.last_zoom_age - 1e-6) or (lens > 0.5 and self.last_zoom_lens <= 0.5)
        self.last_zoom_age, self.last_zoom_lens = age, lens
        if self.zoom_wait is None:
            return
        idx, asked = self.zoom_wait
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
                    cls=int(best[0]) if best else -1, xy=[round(float(q), 1) for q in tr["xy"]],
                    zooms=tr.get("zooms", 0), p=round(p, 3), dog=round(dog, 3))
        if tr["reported"]:
            # a gallery look at a man already reported: kept only when it clearly is him
            tr["gallery"] = tr.get("gallery", 0) + 1
            tr["zoom_n"] = self.n
            info["gallery"] = True
            if self._reid_on() and person is not None and best is not None and best[0] == 0 and p >= ZOOM_SCORE:
                emb = self.reid.embed(image, person[2:])
                if emb is not None and tr.get("emb"):
                    d = min(float(np.sum((emb - e) ** 2)) for e in tr["emb"])
                    if d < GALLERY_MATCH[int(bool(self.day))]:
                        tr["emb"].append(emb)
                        info["gallery_kept"] = round(d, 3)
            self.zoom_log.append(info)
            return
        history = tr.setdefault("zoom_hist", [])
        history.append((self.n, p, dog))
        tr["best_person"] = max(tr.get("best_person", 0.0), p)
        tr["zoom_n"] = self.n
        repeat = self._same_man(tr, tr["xy"])
        if self._reid_on() and person is not None and person[1] >= FUSE_EACH:
            emb = self.reid.embed(image, person[2:])
            if emb is not None and SAME_RULE:
                same = self._rule_same(tr, emb)
                info["reid"] = [None if same is None else self.tracks.index(same), -1]
                repeat = same is not None
                if same is not None and same.get("emb"):
                    tr["reid_same"] = True
                tr.setdefault("emb", []).append(emb)
            elif emb is not None:
                same, cleared = self._identity(tr, emb)
                info["reid"] = [None if same is None else self.tracks.index(same), len(cleared)]
                if same is not None:
                    repeat = True                  # the look of a man already reported, wherever he now stands
                    tr["reid_same"] = True
                elif repeat:
                    # held only by reported men near enough to be him: free him if he looks like none of them
                    holders = [o for o in self.tracks if o is not tr and o["reported"]
                               and float(np.hypot(*(o["xy"] - tr["xy"]))) < self._gate(o, sum(q["reported"] for q in self.tracks if q is not tr))
                               and id(o) not in tr.get("distinct", set())]
                    if holders and all(id(o) in cleared for o in holders):
                        repeat = False
                        info["reid_freed"] = True
                tr.setdefault("emb", []).append(emb)
        thr = ZOOM_SCORE if self.day else NIGHT_ZOOM_SCORE
        ok = person is not None and best is not None and best[0] == 0 and p >= thr
        if not ok and FUSE and person is not None and p >= FUSE_EACH and best[0] == 0 and self.fence is not None:
            xy = tr["xy"]
            deep = bool(_inside(self.fence, xy[None])[0]) and float(_edge_distance(self.fence, xy[None])[0]) >= FUSE_INSIDE_M
            earlier = [h for h in history[:-1] if self.n - h[0] >= FUSE_APART_DECISIONS and h[1] >= FUSE_EACH]
            clean = all(h[2] < DOG_VETO for h in history)
            if deep and clean and float(np.hypot(*xy)) >= DOCK_EXCLUDE_M and earlier:
                mean = 0.5 * (p + max(h[1] for h in earlier))
                if mean >= FUSE_MEAN[int(bool(self.day))]:
                    ok = True
                    info["fused"] = round(mean, 3)
        if ok and not tr["reported"] and not repeat and not self._deep_inside(tr["xy"]):
            # a man at the fence: seen, but not reported until he is placed inside it
            tr["deferred"] = tr.get("deferred", 0) + 1
            info["deferred"] = True
        elif ok and not tr["reported"] and not repeat:
            _c, _s, l, t, r, b = person
            tr["reported"] = True
            tr["rep_xy"], tr["rep_n"] = np.array(tr["xy"], dtype=float), self.n
            self.report_req = (idx, (l / width, t / height, r / width, b / height))
            info["report"] = True
        elif best is not None and best[0] != 0 and best[1] >= ZOOM_SCORE:
            tr["zooms"] = 99                 # a dog or a truck: never again
        self.zoom_log.append(info)

    def _buttons(self, action):
        """Press report for a confirmed person while his close-up is shown, else zoom on the best candidate."""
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
            self.report_info.append(self.zoom_log[-1])
            return
        req, self.zoom_req = self.zoom_req, None
        if req is None or self.zoom_wait is not None or self.held[ZOOM] > 0.5:
            return
        idx, cx, cy, _score, _hag = req
        tr = self.tracks[idx]
        tr["zooms"] = tr.get("zooms", 0) + 1
        action[ZOOM] = 1.0
        action[ZOOM_LENS] = 1.0                      # 7x: the person fills the close-up, by day and by night
        action[ZOOM_BOX] = (float(np.clip(cx, 0.0, 1.0)), float(np.clip(cy, 0.0, 1.0)), 0.1, 0.1)
        self.zoom_wait = (idx, self.n)

    # -------------------------------------------------------------- flight

    def _read_route(self, site_map):
        if site_map is None:
            return np.zeros((0, 2))
        site_map = np.asarray(site_map, dtype=np.float64)
        count = int(round(site_map[0]))
        if count < 3:
            return np.zeros((0, 2))
        self.fence = site_map[1:1 + 2 * count].reshape(count, 2)
        self.ground.set_site(site_map)
        return plan_route(self.fence)

    def _press(self, action, index):
        action[index] = 0.0 if self.held[index] > 0.5 else 1.0

    def _second_route(self, xy):
        """A lane sweep across the first one, from whichever of its ends the drone reaches in a straight clear line,
        nearest first; none when the fence leaves no such sweep."""
        if self.fence is None or not len(self.route):
            return np.zeros((0, 2))
        first = self.route
        legs = np.diff(first, axis=0) if len(first) > 1 else np.array([[0.0, 1.0]])
        d = legs[int(np.argmax(np.hypot(legs[:, 0], legs[:, 1])))]       # the longest leg runs along a lane
        options = []
        base = math.degrees(math.atan2(d[0], d[1]))
        # metres of transit a lane direction is worth: across the first sweep is best, along it worst
        for turn, cost in ((90.0, 0.0), (60.0, 20.0), (120.0, 20.0), (45.0, 35.0), (135.0, 35.0), (0.0, 80.0)):
            lanes = _lanes(self.fence, (base + turn) % 180.0, self.spacing)
            for route in (lanes, lanes[::-1]):
                if len(route) and _legs_clear(self.fence, route) and _line_clear(self.fence, xy, route[0]):
                    options.append((float(np.hypot(*(route[0] - xy))) + cost, turn, route))
        if not options:
            return first[::-1].copy()
        return min(options, key=lambda o: o[0])[2]

    def _fly(self, state, action):
        xy = state[POSITION]
        if not self.homing:
            while self.waypoint < len(self.route) and np.hypot(*(self.route[self.waypoint] - xy)) < WAYPOINT_M:
                self.waypoint += 1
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
            if not self.pending and (self.fence is None or self.waypoint < 0 or _line_clear(self.fence, xy, (0.0, 0.0))):
                self._press(action, RETURN_HOME)
                return
            while self.waypoint > 0 and np.hypot(*(self.route[self.waypoint] - xy)) < WAYPOINT_M:
                self.waypoint -= 1
        to_go = self.route[self.waypoint] - xy
        distance = float(np.hypot(*to_go))
        h = math.radians(state[HEADING])
        want = math.atan2(to_go[0], to_go[1])
        err = (want - h + math.pi) % (2 * math.pi) - math.pi
        if distance > 1.0:
            action[3] = np.clip(TURN_GAIN * math.degrees(err) / 90.0, -1.0, 1.0)
        speed = min(MAX_HORIZONTAL_MPS, distance, math.sqrt(2.0 * BRAKE_MPS2 * distance))
        speed *= max(0.2, math.cos(err)) if abs(err) < math.pi / 2 else 0.2
        east, north = to_go / max(distance, 1e-6) * speed
        action[0] = np.clip((east * math.sin(h) + north * math.cos(h)) / MAX_HORIZONTAL_MPS, -1.0, 1.0)
        action[1] = np.clip((east * math.cos(h) - north * math.sin(h)) / MAX_HORIZONTAL_MPS, -1.0, 1.0)
        below = self.terrain.at(xy)
        if state[GROUND] < OUT_OF_RANGE_M:
            below = max(below, float(state[HEIGHT] - state[GROUND]))
        rise = below + CRUISE_HEIGHT_M - state[HEIGHT]
        action[2] = np.clip(rise / (3.0 if rise >= 0.0 else 2.0), -1.0, 1.0)
