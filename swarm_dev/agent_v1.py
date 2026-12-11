"""Sentinel agent, flight part (development version): lane sweep facing the direction of travel, camera tilted ahead."""

import math
import os

import numpy as np

ACTION_DIM = 24
MAX_HORIZONTAL_MPS = 5.0
CRUISE_HEIGHT_M = float(os.environ.get("SP_CRUISE", 16.5))
LANE_SPACING_M = float(os.environ.get("SP_LANE", 25.0))
TILT_DEG = float(os.environ.get("SP_TILT", -45.0))
FEEDS = os.environ.get("SP_FEEDS", "alt")        # alt | thermal | colour
FENCE_INSET_M = 4.0
LEG_MARGIN_M = 1.5
CORNER_STEP_M = 3.0
SAMPLE_M = 1.0
WAYPOINT_M = 2.0
CARROT_M = 4.0
BRAKE_MPS2 = 1.5
HOME_MARGIN_S = 30.0
TURN_GAIN = 2.0
PCT = float(os.environ.get("SP_PCT", 30))

POSITION, HEADING, HEIGHT, TIME_LEFT, LASER_PT, LASER_STATUS, GROUND, PHASE = slice(0, 2), 3, 7, 9, slice(15, 18), 18, 19, 23
LASER_NORMAL, OUT_OF_RANGE_M = 0, 60.0
DOCKED, FLYING = 0, 2
GIMBAL, THERMAL, NIGHT_MODE, TAKE_OFF, RETURN_HOME = 4, 5, 6, 21, 22

import importlib.util as _ilu  # noqa: E402
_spec = _ilu.spec_from_file_location("starter", "/root/swarm/miner/src/submission_template/sentinel_drone_agent.py")
starter = _ilu.module_from_spec(_spec)
_spec.loader.exec_module(starter)
starter.LANE_SPACING_M = LANE_SPACING_M


class Terrain:
    """Ground heights above the dock from the laser points met ahead, read back when the drone flies over them."""

    def __init__(self):
        self.pts = np.zeros((0, 3))
        self.last = 0.0

    def add(self, p):
        self.pts = np.vstack([self.pts, p[None]])[-400:]

    def below(self, xy, radius=6.0, reach=25.0):
        """The ground under xy: the lower of a low share of the readings close by and a plane fitted to those
        around, so a slope the drone has not measured under itself yet is followed, and too low beats too high."""
        if not len(self.pts):
            return self.last
        d = np.hypot(*(self.pts[:, :2] - xy).T)
        guesses = []
        near = d < radius
        if near.sum() >= 2:
            guesses.append(float(np.percentile(self.pts[near, 2], PCT)))
        around = d < reach
        if around.sum() >= 5:
            p = self.pts[around]
            w = np.exp(-d[around] / 10.0)
            A = np.column_stack([np.ones(len(p)), p[:, 0] - xy[0], p[:, 1] - xy[1]]) * w[:, None]
            coef, *_ = np.linalg.lstsq(A, p[:, 2] * w, rcond=None)
            guesses.append(float(coef[0]))
        if guesses:
            self.last = min(guesses)
        return self.last


class DroneFlightController:
    def __init__(self):
        self.reset()

    def reset(self):
        self.fence = None
        self.route = None
        self.waypoint = 0
        self.homing = False
        self.terrain = Terrain()
        self.held = np.zeros(ACTION_DIM, dtype=np.float32)
        self.n = 0

    def act(self, observation):
        state = np.asarray(observation["state"], dtype=np.float64)
        if self.route is None:
            self.route = self._read_route(observation.get("site_map"))
        action = np.zeros(ACTION_DIM, dtype=np.float32)
        action[GIMBAL] = TILT_DEG / 90.0
        action[NIGHT_MODE] = 1.0
        if FEEDS == "thermal":
            action[THERMAL] = 1.0
        elif FEEDS == "alt":
            action[THERMAL] = 1.0 if (self.n // 5) % 2 else 0.0
        self.n += 1
        if int(round(state[LASER_STATUS])) == LASER_NORMAL:
            self.terrain.add(state[LASER_PT])
        phase = int(round(state[PHASE]))
        if phase == DOCKED:
            self._press(action, TAKE_OFF)
        elif phase == FLYING:
            self._fly(state, action)
        self.held = action
        return action

    def _read_route(self, site_map):
        if site_map is None:
            return np.zeros((0, 2))
        site_map = np.asarray(site_map, dtype=np.float64)
        count = int(round(site_map[0]))
        if count < 3:
            return np.zeros((0, 2))
        self.fence = site_map[1:1 + 2 * count].reshape(count, 2)
        return starter.plan_route(self.fence)

    def _press(self, action, index):
        action[index] = 0.0 if self.held[index] > 0.5 else 1.0

    def _fly(self, state, action):
        xy = state[POSITION]
        if not self.homing:
            while self.waypoint < len(self.route) and np.hypot(*(self.route[self.waypoint] - xy)) < WAYPOINT_M:
                self.waypoint += 1
            home_s = np.hypot(*xy) / MAX_HORIZONTAL_MPS + HOME_MARGIN_S
            if self.waypoint >= len(self.route) or state[TIME_LEFT] < home_s:
                self.homing, self.waypoint = True, min(self.waypoint, len(self.route)) - 1
        if self.homing:
            if self.fence is None or self.waypoint < 0 or starter._line_clear(self.fence, xy, (0.0, 0.0)):
                self._press(action, RETURN_HOME)
                return
            while self.waypoint > 0 and np.hypot(*(self.route[self.waypoint] - xy)) < WAYPOINT_M:
                self.waypoint -= 1
        to_go = self.route[self.waypoint] - xy
        distance = float(np.hypot(*to_go))
        h = math.radians(state[HEADING])
        # face the way to the waypoint; slow down while the nose is far off it
        want = math.atan2(to_go[0], to_go[1])
        err = (want - h + math.pi) % (2 * math.pi) - math.pi
        if distance > 1.0:
            action[3] = np.clip(TURN_GAIN * math.degrees(err) / 90.0, -1.0, 1.0)
        speed = min(MAX_HORIZONTAL_MPS, distance, math.sqrt(2.0 * BRAKE_MPS2 * distance))
        speed *= max(0.2, math.cos(err)) if abs(err) < math.pi / 2 else 0.2
        east, north = to_go / max(distance, 1e-6) * speed
        action[0] = np.clip((east * math.sin(h) + north * math.cos(h)) / MAX_HORIZONTAL_MPS, -1.0, 1.0)
        action[1] = np.clip((east * math.cos(h) - north * math.sin(h)) / MAX_HORIZONTAL_MPS, -1.0, 1.0)
        below = self.terrain.below(xy)
        if state[GROUND] < OUT_OF_RANGE_M:
            below = max(below, float(state[HEIGHT] - state[GROUND]))
        rise = below + CRUISE_HEIGHT_M - state[HEIGHT]
        action[2] = np.clip(rise / (3.0 if rise >= 0.0 else 2.0), -1.0, 1.0)
