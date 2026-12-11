"""Darkness gate for the night patrol (v214): fly it only on nights darker than N_GATE (mean brightness of 6 colour frames taken
hovering over the dock at -45, the statistic of the legacy patrol's own dark judgement: under 0.155 = dark, lux < 0.0115;
under ~0.24 = dark or dim, lux < 0.0226). On a brighter night the drone is handed back to the legacy patrol about 4 s
after take-off. N_GATE 0 (default) = the night patrol on every night.
  python3 n200/mk12.py SRC DST"""
import sys
src, dst = sys.argv[1], sys.argv[2]
s = open(src).read()

def sub(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:70])
    s = s.replace(old, new)

sub('''N_DEBUG = _flag("SP_N_DEBUG", "0")''', '''N_GATE = float(os.environ.get("SP_N_GATE", 0.0))                # fly this patrol only on nights darker than this (0: every night)
N_GATE_FRAMES = 6
N_DEBUG = _flag("SP_N_DEBUG", "0")''')
sub('''        self.focus = None             # the figure the camera is held on''', '''        self.gate = None if N_GATE > 0.0 else True     # None: the night's darkness is still being measured
        self.gate_stats = []
        self.handback = False
        self.focus = None             # the figure the camera is held on''')
# measure on colour frames
sub('''        new = self.last_age is None or age < self.last_age - 1e-6
        self.last_age = age
        if not new or int(round(state[FEED])) != 1:
            return''', '''        new = self.last_age is None or age < self.last_age - 1e-6
        self.last_age = age
        if (new and self.gate is None and int(round(state[FEED])) == 0 and int(round(state[PHASE])) >= 1
                and float(state[HEIGHT]) - float(self.L._ground(np.asarray(state[POSITION], dtype=np.float64))[0]) >= 12.0):
            self.gate_stats.append(float(np.mean(np.asarray(observation["rgb"])[::4, ::4])))
            if len(self.gate_stats) >= N_GATE_FRAMES:
                self.gate = float(np.median(self.gate_stats)) < N_GATE
                self.handback = not self.gate
                self.log.append(dict(t=round(t, 1), what="gate", level=round(float(np.median(self.gate_stats)), 4), dark=bool(self.gate)))
        if not new or int(round(state[FEED])) != 1:
            return''')
# while measuring: colour feed, camera at -45, no turning
sub('''        action[GIMBAL] = float(np.clip(self.tilt_cmd / 90.0, -1.0, 1.0))
        self._report(action, state, t)''', '''        if self.gate is None:
            action[THERMAL] = 0.0
            action[3] = 0.0
            self.tilt_cmd = -45.0
        action[GIMBAL] = float(np.clip(self.tilt_cmd / 90.0, -1.0, 1.0))
        self._report(action, state, t)''')
# controller: hand back
sub('''        action = np.nan_to_num(np.asarray(action, dtype=np.float32))
        self.last_key, self.last_action = key, action.copy()
        return action''', '''        action = np.nan_to_num(np.asarray(action, dtype=np.float32))
        if self.night.handback:
            self.mode = "legacy"                   # not a dark night: the legacy patrol flies on from here
            self.legacy.held = action.copy()
            self.last_key = self.last_action = None
            return action
        self.last_key, self.last_action = key, action.copy()
        return action''')
open(dst, "w").write(s)
print("written", dst)
