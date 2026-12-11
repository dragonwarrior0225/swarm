"""Geometry probe (dev only; workspace-ac copy of collect_probe.py + routes "v100" and "rings"): fly a scripted patrol in the real park with the real thieves, no pictures drawn, and log
for every thief and every camera frame whether the main camera would show him and how large, with what he hears.

The plan is a JSON object (argument or file):
  takeoff_s   when take-off is pressed
  spacing     lane spacing of the reference search route, m (the route starts and ends at the dock)
  speed       cruise speed, m/s
  height      height over the ground under the drone, m
  tilt        gimbal tilt, deg
  weave       nose weave amplitude about the track, deg;  weave_s its period, s
  lens        "thermal" or "wide": the main camera the frames are judged with
  reverse     fly the lanes in the opposite order
  start_s     the search route is not entered before this time (the drone hovers over the dock until then)

  python dbg/collect_probe.py PLAN SEED OUT_JSON
"""
import contextlib, io, json, math, os, sys, time
sys.path.insert(0, "/root/swarm")
import numpy as np
import pybullet as p
from shapely.geometry import LineString, Polygon
from swarm.constants import SIM_DT
from swarm.utils.env_factory import make_env_with_initial_obs
from swarm.challenge_families.solar_patrol import reference_pilot as RP
from swarm.challenge_families.solar_patrol import airframe, camera, coverage, theft, wind
from swarm.challenge_families.solar_patrol.task import solar_patrol_task
from swarm.challenge_families.solar_patrol.contract import (ACTION_DIM, ACTION_INDEX, HEIGHT_LIMIT_M, MAX_CLIMB_MPS,
                                                            MAX_DESCENT_MPS, MAX_HORIZONTAL_MPS, MAX_YAW_RATE_DEG_S,
                                                            RGB_SHAPE, THERMAL_SHAPE)

CROP = 160
SEEN_PX = 6.0


def main(plan, seed, out_path):
    t_wall = time.time()
    with contextlib.redirect_stdout(io.StringIO()):
        env, _obs = make_env_with_initial_obs(solar_patrol_task(seed=int(seed), sim_dt=SIM_DT), wrap_runtime=RP._Unseen)
    env._update_min_clearance = env._computeObs = env._computeReward = env._computeInfo = RP._unread
    ep = env._solar
    night = bool(camera.night(env))
    lens = plan.get("lens", "thermal")
    LENS = {}
    for name, shape, dg in (("thermal", THERMAL_SHAPE, camera.THERMAL_DIAGONAL_FOV_DEG), ("wide", RGB_SHAPE, camera.WIDE_DIAGONAL_FOV_DEG)):
        H_, W_ = shape[:2]
        vf = camera.vertical_fov_deg(dg, W_, H_); hv = math.tan(math.radians(vf / 2.0))
        LENS[name] = dict(H=H_, W=W_, vfov=vf, half_v=hv, half_h=hv * W_ / H_, crop_fov=2.0 * math.degrees(math.atan(hv * CROP / H_)))
    # which camera takes each frame: "T" thermal only, "W" wide only, "TW" alternating (v100 by night)
    feeds = plan.get("feeds", "T" if lens == "thermal" else "W")
    pixel_rad = 2.0 * LENS[lens]["half_v"] / LENS[lens]["H"]
    dock = np.asarray(ep.dock_position, dtype=float)
    dock_z = float(dock[2])

    if plan.get("route", "lanes") == "loop":
        # one loop along the fence's inset, entered at its point nearest the dock, then home
        ring = Polygon(ep.fence).buffer(-float(plan.get("inset", 19.5)))
        ring = max(getattr(ring, "geoms", [ring]), key=lambda g: g.area).exterior
        from shapely.geometry import Point as _P
        s0 = ring.project(_P(*dock[:2]))
        n_pts = int(ring.length // 2.0)
        sign = 1.0 if plan.get("dir", 1) >= 0 else -1.0
        frac = float(plan.get("loop_share", 1.0))
        loop = [np.asarray(ring.interpolate((s0 + sign * k * 2.0) % ring.length).coords[0])[:2] for k in range(int(n_pts * frac) + 1 + int(float(plan.get('overlap_m', 0.0)) // 2.0))]
        area = Polygon(ep.fence).buffer(-RP.CONNECT_INSET_M)
        head = RP._along_edge(area, dock[:2], loop[0])
        tail = RP._along_edge(area, loop[-1], dock[:2])[1:]
        path = np.asarray(head + loop[1:] + tail, dtype=float)
        search_m = RP.path_length(np.asarray(head + loop[1:], dtype=float))
    elif plan.get("route") == "v100":
        # v100's own sweep (first lanes + its second pass), planned from the fence in the dock frame
        import importlib.util
        spec = importlib.util.spec_from_file_location("v100agent", "/root/swarm_dev/pkg/v100/drone_agent.py")
        A = importlib.util.module_from_spec(spec); spec.loader.exec_module(A)
        fence_d = np.asarray(ep.fence, dtype=float)[:, :2] - dock[:2]
        first = A.plan_route(fence_d)
        legs = np.diff(first, axis=0); dd = legs[int(np.argmax(np.hypot(legs[:, 0], legs[:, 1])))]
        base = math.degrees(math.atan2(dd[0], dd[1])); opts = []
        for turn, cost in ((90.0, 0.0), (60.0, 20.0), (120.0, 20.0), (45.0, 35.0), (135.0, 35.0), (0.0, 80.0)):
            lanes = A._lanes(fence_d, (base + turn) % 180.0)
            for rt in (lanes, lanes[::-1]):
                if len(rt) and A._legs_clear(fence_d, rt) and A._line_clear(fence_d, first[-1], rt[0]):
                    opts.append((float(np.hypot(*(rt[0] - first[-1]))) + cost, rt))
        second = min(opts, key=lambda o: o[0])[1] if opts else first[::-1]
        wps = np.vstack([[0.0, 0.0], first, second]) + dock[:2]
        area = Polygon(ep.fence).buffer(-RP.CONNECT_INSET_M)
        tail = RP._along_edge(area, wps[-1], dock[:2])[1:]
        path = np.asarray(list(map(tuple, wps)) + tail, dtype=float)
        search_m = RP.path_length(wps)
    elif plan.get("route") == "seq":
        # a chain of parts flown one after the other, then home.  Parts:
        #   {"kind": "lanes", "heading": "short" | "long" | degrees, "spacing": 25}   v100-style lane sweep
        #   {"kind": "ring", "inset": 19.5, "dir": 1}                                 one loop along the fence's inset
        import importlib.util
        from shapely.geometry import Point as _P
        spec = importlib.util.spec_from_file_location("v100agent", "/root/swarm_dev/pkg/v100/drone_agent.py")
        A = importlib.util.module_from_spec(spec); spec.loader.exec_module(A)
        fence_d = np.asarray(ep.fence, dtype=float)[:, :2] - dock[:2]
        corners = A._inner_corners(fence_d); known = {}

        def clear(a, b):
            key = (*np.round(a, 2), *np.round(b, 2))
            if key not in known:
                known[key] = A._line_clear(fence_d, a, b)
            return known[key]

        def joined(start, route):
            out, here = [], np.asarray(start, dtype=float)
            for point in route:
                if not clear(here, point):
                    way = A._way_round(here, point, corners, clear)
                    if way is None:
                        return None
                    out += [np.asarray(w, dtype=float) for w in way[:-1]]
                out.append(np.asarray(point, dtype=float)); here = np.asarray(point, dtype=float)
            return out

        def plen(start, pts_):
            q = np.vstack([start] + list(pts_)); return float(np.hypot(*np.diff(q, axis=0).T).sum())

        c = fence_d - fence_d.mean(0); w_, v_ = np.linalg.eigh(c.T @ c); ax_ = v_[:, int(np.argmax(w_))]
        long_h = math.degrees(math.atan2(ax_[0], ax_[1])) % 180.0
        here = np.zeros(2); wps = [np.zeros(2)]
        for part in plan["parts"]:
            if part["kind"] == "lanes":
                A.LANE_SPACING_M = float(part.get("spacing", 25.0))
                hd = part.get("heading", "short")
                heads = [long_h] if hd == "long" else [(long_h + 90.0) % 180.0] if hd == "cross" else list(range(0, 180, 15)) if hd == "short" else [float(hd)]
                opts = []
                for h_ in heads:
                    lanes = A._lanes(fence_d, h_)
                    for rt in (lanes, lanes[::-1]):
                        if len(rt):
                            way = joined(here, rt)
                            if way is not None:
                                opts.append((plen(here, way), way))
                way = min(opts, key=lambda o: o[0])[1]
            else:
                g = Polygon(fence_d).buffer(-float(part.get("inset", 19.5)))
                ring = max(getattr(g, "geoms", [g]), key=lambda q: q.area).exterior
                if ring.is_ccw != (part.get("dir", 1) >= 0):
                    ring = LineString(list(ring.coords)[::-1])
                s0 = ring.project(_P(*here)); n_pts = int(ring.length // 2.0)
                loop = [np.asarray(ring.interpolate((s0 + k * 2.0) % ring.length).coords[0])[:2] for k in range(n_pts + 1)]
                way = joined(here, loop[:1]) + loop[1:]
            wps += way; here = np.asarray(way[-1], dtype=float)
        wps = np.asarray(wps, dtype=float) + dock[:2]
        area = Polygon(ep.fence).buffer(-RP.CONNECT_INSET_M)
        tail = RP._along_edge(area, wps[-1], dock[:2])[1:]
        path = np.asarray(list(map(tuple, wps)) + tail, dtype=float)
        search_m = RP.path_length(wps)
    elif plan.get("route") == "rings":
        # the user's 1-2-3-4: loops along the fence at the given insets, outer first; each loop starts at its point
        # nearest where the drone is, going the given way round (dir +1 / -1), then home
        from shapely.geometry import Point as _P
        here = np.asarray(dock[:2], dtype=float); wps = [tuple(here)]
        for inset in plan.get("insets", [7.0, 19.0]):
            g = Polygon(ep.fence).buffer(-float(inset))
            ring = max(getattr(g, "geoms", [g]), key=lambda q: q.area).exterior
            if ring.is_ccw != (plan.get("dir", 1) >= 0):
                ring = LineString(list(ring.coords)[::-1])
            s0 = ring.project(_P(*here)); n_pts = int(ring.length // 2.0)
            loop = [tuple(np.asarray(ring.interpolate((s0 + k * 2.0) % ring.length).coords[0])[:2]) for k in range(n_pts + 1)]
            wps += loop
            here = np.asarray(loop[-1], dtype=float)
        area = Polygon(ep.fence).buffer(-RP.CONNECT_INSET_M)
        tail = RP._along_edge(area, wps[-1], dock[:2])[1:]
        path = np.asarray(wps + tail, dtype=float)
        search_m = RP.path_length(np.asarray(wps, dtype=float))
    else:
        path, search_m = RP.route(ep.fence, dock[:2], float(plan.get("spacing", 39.0)))
    pts = RP._resample(path, 2.0)
    ground = np.array([RP._ground_z(env.CLIENT, x, y, ep.terrain_uids, dock_z) for x, y in pts])
    heights = np.minimum(ground + float(plan.get("height", 19.5)), dock_z + HEIGHT_LIMIT_M - 0.5)
    speeds = np.minimum(RP._corner_speeds(pts), float(plan.get("speed", 5.0)))
    search_end = min(len(pts) - 1, int(math.ceil(search_m / 2.0)))
    home_area = Polygon(ep.fence).buffer(-RP.RETURN_CLEAR_M)
    route_len = RP.path_length(path)

    cells, _turn, _off = coverage.grid(ep.seed, ep.fence)
    cpts, cnorm = coverage.ground(env.CLIENT, cells, ep.terrain_uids)
    ok = ~np.isnan(cpts[:, 2]); cpts, cnorm = cpts[ok], cnorm[ok]
    searched = np.zeros(len(cpts), bool)

    men = ep.theft.men if ep.theft is not None else []
    index = theft.bodies(ep)
    story = ep.theft.story if ep.theft is not None else None
    info = []
    for n, man in enumerate(men):
        th = man.thief
        info.append(dict(role=th.role, reaction=th.reaction, bolts=bool(th.bolts_unseen), hear_m=round(th.hear_m, 1),
                         react_delay=round(th.react_delay_s, 2), carry_after=round(min(th.carry_after_s, 9999.0), 1)))
    rows = [[] for _ in men]
    state = dict(index=0, pressed=False, home=False, t_fly=None, t_home=None, pos_log=[])
    tilt = float(plan.get("tilt", -25.0)); weave = float(plan.get("weave", 30.0)); weave_s = float(plan.get("weave_s", 4.0))
    takeoff_s = float(plan.get("takeoff_s", 0.0)); start_s = float(plan.get("start_s", 0.0))

    def steer(a, pos, carrot, speed, height, face):
        d = carrot - pos[:2]; dist = float(np.hypot(*d)); speed = min(speed, dist)
        vx, vy = (d / dist * speed) if dist > 1e-6 else (0.0, 0.0)
        vz = float(np.clip(1.0 * (height - pos[2]), -MAX_DESCENT_MPS, MAX_CLIMB_MPS))
        yaw = float(env.rpy[0, 2]); c, s = math.cos(yaw), math.sin(yaw)
        a[ACTION_INDEX["move_forward"]] = (vx * c + vy * s) / MAX_HORIZONTAL_MPS
        a[ACTION_INDEX["move_right"]] = (vx * s - vy * c) / MAX_HORIZONTAL_MPS
        a[ACTION_INDEX["move_up"]] = vz / (MAX_CLIMB_MPS if vz >= 0.0 else MAX_DESCENT_MPS)
        if face is not None:
            err = (face - yaw + math.pi) % (2.0 * math.pi) - math.pi
            rate = float(np.clip(math.degrees(3.0 * err), -MAX_YAW_RATE_DEG_S, MAX_YAW_RATE_DEG_S))
            a[ACTION_INDEX["turn"]] = -rate / MAX_YAW_RATE_DEG_S
        return a

    def action(decision):
        a = np.zeros(ACTION_DIM, dtype=np.float32)
        a[ACTION_INDEX["gimbal_tilt"]] = tilt / 90.0
        t = ep.time_s
        if ep.phase == "docked":
            if t >= takeoff_s and not state["pressed"]:
                a[ACTION_INDEX["take_off"]] = 1.0; state["pressed"] = True
            return a
        if ep.phase != "flying":
            return a
        if state["t_fly"] is None:
            state["t_fly"] = round(t, 1)
        pos = np.asarray(env.pos[0], dtype=float)
        if t < start_s:
            a = steer(a, pos, np.asarray(dock[:2]), 1.0, heights[0], None)
            lh = plan.get("lighthouse")
            if lh:
                if state.get("lh_t0") is None:
                    state["lh_t0"] = t
                rev = int((t - state["lh_t0"]) * float(lh.get("rate", 45.0)) / 360.0)
                tilts = lh.get("tilts", [-20.0])
                state["tilt"] = float(tilts[rev % len(tilts)])
                a[ACTION_INDEX["turn"]] = float(lh.get("rate", 45.0)) / MAX_YAW_RATE_DEG_S
                a[ACTION_INDEX["gimbal_tilt"]] = state["tilt"] / 90.0
            return a
        state["tilt"] = tilt
        window = pts[state["index"]:state["index"] + 21]
        state["index"] += int(np.argmin(np.hypot(*(window - pos[:2]).T)))
        i = state["index"]; last = len(pts) - 1
        if i >= search_end and (i == last or home_area.covers(LineString([pos[:2], dock[:2]]))):
            if not state["home"]:
                a[ACTION_INDEX["return_home"]] = 1.0; state["home"] = True; state["t_home"] = round(t, 1)
            return a
        carrot = pts[min(last, i + 3)]
        lead = min(last, i + int(round(float(np.hypot(*env.vel[0][:2])) / 2.0)))
        d = pts[min(last, i + 4)] - pts[max(0, i - 1)]
        track = math.atan2(d[1], d[0])
        ph = (t / weave_s) % 1.0
        tri = 4.0 * ph - 1.0 if ph < 0.5 else 3.0 - 4.0 * ph
        face = track + math.radians(weave * tri) if i < search_end else track
        return steer(a, pos, carrot, float(speeds[i]), heights[lead], face)

    def look():
        t = ep.time_s
        if ep.phase not in ("flying", "taking_off", "returning", "landing"):
            return
        state["frame"] = state.get("frame", 0) + 1
        ln = "thermal" if feeds[state["frame"] % len(feeds)] == "T" else "wide"
        L = LENS[ln]; H, W, vfov, half_v, half_h, crop_fov = L["H"], L["W"], L["vfov"], L["half_v"], L["half_h"], L["crop_fov"]
        tilt_now = state.get('tilt', tilt) if ln == "thermal" else float(plan.get("tilt_w", state.get('tilt', tilt)))
        eye, fwd, drone_fwd = airframe.camera_pose(env, tilt_now)
        eye = np.asarray(eye, dtype=float); fwd = np.asarray(fwd, dtype=float)
        up = np.array([0.0, 0.0, 1.0]) - fwd[2] * fwd; up /= max(np.linalg.norm(up), 1e-9)
        right = np.cross(fwd, up)
        below = RP._ground_z(env.CLIENT, eye[0], eye[1], ep.terrain_uids, dock_z)
        hag = float(eye[2] - below)
        if ep.phase == "flying":
            shot = camera.View(feed="thermal" if ln == "thermal" else "colour", eye=tuple(eye), forward=tuple(fwd), up=tuple(up), width=W, height=H,
                               vertical_fov_deg=vfov, sees=True, step=ep.step)
            searched[:] |= coverage.seen_closely(shot, cpts, cnorm, hag)
        if len(state["pos_log"]) == 0 or t - state["pos_log"][-1][0] >= 1.95:
            state["pos_log"].append([round(t, 1), round(float(eye[0] - dock[0]), 1), round(float(eye[1] - dock[1]), 1), round(hag, 1),
                                     round(math.degrees(math.atan2(fwd[0], fwd[1])), 0)])
        posed = False
        for n, man in enumerate(men):
            fr = man.actor.at(t)
            if fr.index == theft.GONE:
                continue
            ins = bool(ep.theft.site.holds(fr.x, fr.y))
            gz = RP._ground_z(env.CLIENT, fr.x, fr.y, ep.terrain_uids, dock_z)
            ray = np.array([fr.x, fr.y, gz + 0.9]) - eye
            dist = float(np.linalg.norm(ray)); depth = float(ray @ fwd)
            in_fov = depth > 1.0 and abs(float(ray @ right)) <= half_h * depth * 0.97 and abs(float(ray @ up)) <= half_v * depth * 0.97
            narrow = bw = bh = npx = 0.0
            if in_fov and dist < 140.0 and hag <= 24.0:
                f2 = ray / dist
                up2 = np.array([0.0, 0.0, 1.0]) - f2[2] * f2; up2 /= max(np.linalg.norm(up2), 1e-9)
                view = camera.View(feed="thermal", eye=tuple(map(float, eye)), forward=tuple(map(float, f2)), up=tuple(map(float, up2)),
                                   width=CROP, height=CROP, vertical_fov_deg=crop_fov, sees=True, step=ep.step)
                if not posed:
                    airframe.update(env, ep); airframe.pose(env, ep); posed = True
                theft.show(env, ep, view)
                vm, pm = view.matrices()
                _w, _h, _rgb, _dep, seg = p.getCameraImage(CROP, CROP, vm, pm, renderer=p.ER_TINY_RENDERER, flags=RP._SEG_FLAGS,
                                                           physicsClientId=env.CLIENT)
                seg = np.reshape(np.asarray(seg), (CROP, CROP))
                ids = np.where(seg >= 0, seg & theft.BODY_BITS, -1)
                mask = np.isin(ids, [b for b in man.body.bodies if b not in man.body.held] if man.body else [])
                if mask.any():
                    rr, cc = np.nonzero(mask)
                    narrow = float(theft.narrow_px(mask)); bw = float(np.ptp(cc) + 1); bh = float(np.ptp(rr) + 1); npx = float(mask.sum())
                    if ins and narrow >= SEEN_PX and man.seen_at is None and ep.phase != "docked":
                        man.seen_at = t
            rows[n].append([round(t, 1), round(dist, 1), int(in_fov), round(narrow, 1), bw, bh, npx, int(bool(man.hears)), str(man.reacting or ""),
                            str(fr.stage)[:14], int(ins), round(float(fr.x - dock[0]), 1), round(float(fr.y - dock[1]), 1), int(ln == "wide")])

    decision = 0
    while True:
        _o, _r, terminated, truncated, _i = env.step(action(decision)[None, :])
        decision += 1
        if decision % 5 == 0:
            look()
        if terminated or truncated or ep.outcome.end_reason:
            break
    outcome = ep.outcome
    out = dict(seed=str(seed), plan=plan, night=night, wind=wind.strength(int(seed)), threats=int(outcome.threats), end=outcome.end_reason,
               landed=bool(outcome.end_reason == "landed" and outcome.landed_in_dock), t_end=round(ep.time_s, 1), t_fly=state["t_fly"],
               t_home=state["t_home"], route_m=round(route_len, 1), search_m=round(float(search_m), 1), coverage=round(float(searched.mean()), 4),
               way=None if story is None else story.way, style=None if story is None else story.style,
               hole=None if story is None else [round(float(story.hole[0] - dock[0]), 1), round(float(story.hole[1] - dock[1]), 1)],
               men=info, rows=rows, drone=state["pos_log"], lens=lens, pixel_rad=pixel_rad, cpu_s=round(time.process_time(), 1),
               wall_s=round(time.time() - t_wall, 1))
    env.close()
    with open(out_path, "w") as fh:
        json.dump(out, fh)
    print(json.dumps({k: out[k] for k in ("seed", "night", "wind", "threats", "end", "landed", "t_end", "t_fly", "t_home", "route_m", "coverage", "cpu_s", "wall_s")}))


if __name__ == "__main__":
    arg = sys.argv[1]
    plan = json.load(open(arg)) if os.path.exists(arg) else json.loads(arg)
    main(plan, int(sys.argv[2]), sys.argv[3])
