"""v150 = v100 + a dark-night mode (identical to v100 by day, on moonlit nights and until the night is judged dark).
On a dark night the colour frames show only grain, so the thermal camera does the search: thermal frames nearly all the
time and the nose swinging side to side along the lane so the narrow thermal frame covers the ground either side.
  python patch150.py AGENT_PY"""
import sys
p = sys.argv[1]
s = open(p).read()
def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:80])
    s = s.replace(old, new)

rep('NIGHT_TILT_DEG = float(os.environ.get("SP_NTILT", -45.0))\n',
    'NIGHT_TILT_DEG = float(os.environ.get("SP_NTILT", -45.0))\n'
    '# Dark nights (v150): the colour frames show only grain, so the thermal camera searches alone.\n'
    'DARK_LEVEL = float(os.environ.get("SP_DARK_LEVEL", 0.155))   # dark when the colour frames\' mean brightness is under this (0: never)\n'
    'DARK_FRAMES = 6                                             # ... judged once, on this many colour frames taken at patrol height\n'
    'DARK_RUN = int(os.environ.get("SP_DARK_RUN", 3))            # then: thermal frames per colour frame (0: thermal only)\n'
    'DARK_WEAVE_DEG = float(os.environ.get("SP_DARK_WEAVE", 30.0))   # ... and the nose swings this far either side of the lane\n'
    'DARK_WEAVE_S = float(os.environ.get("SP_DARK_WEAVE_T", 4.0))    # ... once in this many seconds (triangle wave)\n'
    'DARK_WEAVE_GAIN = float(os.environ.get("SP_DARK_WEAVE_K", 1.0))\n'
    'DARK_TTILT_DEG = float(os.environ.get("SP_DARK_TTILT", NIGHT_TILT_DEG))   # tilt of the thermal frames on a dark night\n')

rep('        self.wind_est, self.wind_sector, self.gauge_max = 0.0, 0, 0.0\n\n    # -------------------------------------------------------------- main loop',
    '        self.wind_est, self.wind_sector, self.gauge_max = 0.0, 0, 0.0\n'
    '        self.dark = False\n'
    '        self.dark_stats = []\n'
    '        self.head_hist = []\n'
    '        self.weave_log = []\n\n'
    '    # -------------------------------------------------------------- main loop')

rep('        action[THERMAL] = 0.0 if self.day else (1.0 if (self.day is None or (self.n // 5) % 2) else 0.0)\n',
    '        self.head_hist.append((self.n, heading))\n'
    '        del self.head_hist[:-15]\n'
    '        if self.day is False and self.dark:\n'
    '            # dark night: thermal frames, with one colour frame in DARK_RUN + 1 (none when DARK_RUN is 0)\n'
    '            colour_now = DARK_RUN > 0 and (self.n // 5) % (DARK_RUN + 1) == 0\n'
    '            action[THERMAL] = 0.0 if colour_now else 1.0\n'
    '            if not colour_now:\n'
    '                action[GIMBAL] = DARK_TTILT_DEG / 90.0\n'
    '        else:\n'
    '            action[THERMAL] = 0.0 if self.day else (1.0 if (self.day is None or (self.n // 5) % 2) else 0.0)\n')

# frame pose: on a dark night the heading swings, so read the heading the frame was taken at from the last decisions
rep('        heading = float(state[HEADING]) - self.yaw_rate * age\n        return Pose(eye, heading, float(state[TILT]))\n',
    '        heading = float(state[HEADING]) - self.yaw_rate * age\n'
    '        if self.dark and len(self.head_hist) >= 2:\n'
    '            k = (self.n - 1) - age * 10.0\n'
    '            hist = self.head_hist\n'
    '            if k <= hist[0][0]:\n'
    '                heading = hist[0][1]\n'
    '            else:\n'
    '                for (n0, h0), (n1, h1) in zip(hist[:-1], hist[1:]):\n'
    '                    if n0 <= k <= n1:\n'
    '                        dh = (h1 - h0 + 180.0) % 360.0 - 180.0\n'
    '                        heading = h0 + dh * (k - n0) / max(1e-6, n1 - n0)\n'
    '                        break\n'
    '                else:\n'
    '                    heading = hist[-1][1]\n'
    '        return Pose(eye, heading, float(state[TILT]))\n')

# the dark-night judgement: colour frames at patrol height
rep('        feed = int(round(state[FEED]))\n        if self.day:\n            if feed != 0:\n                return\n',
    '        feed = int(round(state[FEED]))\n'
    '        if (self.day is False and feed == 0 and DARK_LEVEL > 0.0 and len(self.dark_stats) < DARK_FRAMES and phase >= FLYING\n'
    '                and self._hag(state) >= 10.0):\n'
    '            self.dark_stats.append(float(np.mean(np.asarray(observation["rgb"])[::4, ::4])))\n'
    '            if len(self.dark_stats) >= DARK_FRAMES:\n'
    '                self.dark = float(np.median(self.dark_stats)) < DARK_LEVEL\n'
    '        if self.day:\n            if feed != 0:\n                return\n')

rep('        err = (want - h + math.pi) % (2 * math.pi) - math.pi\n        if distance > 1.0:\n            action[3] = np.clip(TURN_GAIN * math.degrees(err) / 90.0, -1.0, 1.0)\n',
    '        err = (want - h + math.pi) % (2 * math.pi) - math.pi\n'
    '        if self.day is False and self.dark and DARK_WEAVE_DEG > 0.0 and not self.homing and distance > 1.0:\n'
    '            # dark night: the nose swings about the way along the lane; the drone flies the lane whatever its heading\n'
    '            ph = (self.n / 10.0) / DARK_WEAVE_S % 1.0\n'
    '            tri = 4.0 * ph - 1.0 if ph < 0.5 else 3.0 - 4.0 * ph\n'
    '            rate = (4.0 * DARK_WEAVE_DEG / DARK_WEAVE_S) * (1.0 if ph < 0.5 else -1.0)\n'
    '            target = want + math.radians(DARK_WEAVE_DEG * tri)\n'
    '            terr = (target - h + math.pi) % (2 * math.pi) - math.pi\n'
    '            action[3] = np.clip((rate + DARK_WEAVE_GAIN * math.degrees(terr)) / 90.0, -1.0, 1.0)\n'
    '            if len(self.weave_log) < 4000:\n'
    '                self.weave_log.append((self.n, round(math.degrees(err), 1)))\n'
    '            # slow down only when the nose is well off the swing (turning onto a new lane)\n'
    '            err = math.copysign(max(0.0, abs(err) - math.radians(DARK_WEAVE_DEG + 10.0)), err)\n'
    '        elif distance > 1.0:\n'
    '            action[3] = np.clip(TURN_GAIN * math.degrees(err) / 90.0, -1.0, 1.0)\n')
open(p, "w").write(s)
print("patched", p)
