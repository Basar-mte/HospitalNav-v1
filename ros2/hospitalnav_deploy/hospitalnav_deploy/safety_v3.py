"""VENDORED COPY of github_release/navstack/swept_filter_v3.py (only the import block differs;
regenerate rather than edit). Swept-path safety filter v3 (revision 2026-12): passive safety with braking, latency and
pedestrian reachable sets, plus an evasive fallback. v2 (swept_filter.py) is left untouched.

Differences from v2 (see Manuscript Folder/revision_drafts/safety_theory_draft.tex):
  * exact first contact along the Ackermann arc (Lemma 1) instead of the chord approximation;
  * every candidate manoeuvre is simulated with the actuator model: in-flight commands
    (latency T_l), then the candidate for one period, then an emergency stop at a_b, steering held;
  * pedestrians: time-indexed reachable disks  |y - p - v tau| <= r + eps_p + eps_v tau + a_h tau^2/2,
    checked only while the robot is moving (passive safety, Theorem 1), with sound sampling
    (Lemma 3); all tracked people within TRACK_R are used, not only the 5 nearest;
  * if nothing verifies while moving, the stored braking manoeuvre continues (backup);
  * at rest, if a reachable set reaches the robot within T_W, short reverse / pull-over arcs are
    tried (EVADE); otherwise HOLD (+ASSIST after T_HOLD). WARN is logged only.

Parameters come from environment variables so that sweeps need no code change:
  ACT_TL (s, default 0)  ACT_AB (m/s^2, default inf)  ACT_AACC (default = ACT_AB)
  V3_AH (m/s^2, 0)  V3_EPSP (m, 0)  V3_EPSV (m/s, 0)  V3_TRACK_R (m, 8)  V3_EVADE (1/0, 1)
  V3_BUFREC (1/0, 1): buffer recovery (see BUF_RECOVERY)
  V3_RECOVER (1/0, 0): static recovery by verified reverse arcs (see T_STALL)
"""
from __future__ import annotations
import math, os

import numpy as np

try:                                    # benchmark (github_release/navstack)
    from envs.hospital_env import (ROBOT_RADIUS, WHEELBASE, MAX_LINEAR, MIN_LINEAR, MAX_STEER, DT,
                                   lidar_ray_angles, LIDAR_MAX, LIDAR_FOV, N_LIDAR_RAYS)
except ImportError:                     # ROS 2 package: same constants as the benchmark
    from .scan_utils import ROBOT_RADIUS, MAX_LINEAR, MIN_LINEAR, MAX_STEER, DT, LIDAR_MAX
    WHEELBASE, LIDAR_FOV, N_LIDAR_RAYS = 0.20, 360.0, 48
    # the wheelbase of the curvature the vehicle actually executes. In Gazebo and on the robot,
    # gz_cmd_adapter / the base driver realise kappa = tan(delta) / 0.20 (the training wheelbase),
    # so the default 0.20 is correct there; override with V3_WHEELBASE only for another mapping
    WHEELBASE = float(os.environ.get("V3_WHEELBASE", "") or WHEELBASE)

    def lidar_ray_angles(fov_deg, n_rays):
        return np.linspace(-math.pi, math.pi, n_rays, endpoint=False)

_ANG = lidar_ray_angles(LIDAR_FOV, N_LIDAR_RAYS)
_COS, _SIN = np.cos(_ANG), np.sin(_ANG)

MARGIN_LAT, MARGIN_LAT_PED, MARGIN_FWD = 0.03, 0.15, 0.15     # as v2
PED_RADIUS = 0.25
V_REST = 0.02
STEER_ALTS = (0.0, 0.15, -0.15, 0.3, -0.3)                      # as v2
SPEED_FRACS = (1.0, 0.8, 0.6, 0.45, 0.3, 0.2, 0.1, 0.05)
H = 0.05                                                        # check sampling step (s)
T_W, T_WARN, T_HOLD = 1.0, 2.0, 10.0
EVADE_T, EVADE_V_FWD = 1.0, 0.3
D_SEP, PULL_V = 0.3, 0.3          # pull-over: trigger if predicted separation < D_SEP; speed cap
# buffer recovery (revision method change M-2, 2026-12-20): the comfort buffers (MARGIN_LAT,
# MARGIN_LAT_PED) are enforced only down to the current clearance, so a robot that is already inside
# a buffer may move as long as it does not get closer. The hard contact constraint of Theorem 1 is
# unchanged. V3_BUFREC=0 restores the first-campaign behaviour.
BUF_EPS = 1e-3
BUF_RECOVERY = os.environ.get("V3_BUFREC", "1") != "0"
# static recovery (revision method change M-3, 2026-12-20, OFF by default; V3_RECOVER=1): at rest, with
# no pedestrian threat, if the driver's arc has not verified for T_STALL, try short REVERSE arcs
# (counter-steered first: an Ackermann three-point manoeuvre), verified by the full check. This is
# the stall escape of the Gazebo/hardware stack, moved inside the veto.
T_STALL, RECOVER_T = 2.0, 1.0
# wall recovery (added 2026-12-21 after the first E6 passive-safety-veto runs, OFF by default; V3_WALLREC=1): a scan point
# already inside the robot disc r_r blocks only motion that brings it closer than it is now, instead of
# every arc. Found in E6: the chassis (0.31 x 0.22 m) is smaller than the disc, so the robot can stop
# with a wall at 0.20-0.25 m; Lemma 1's start-in case then rejected every arc, reverse included, and
# the robot held for the rest of the run. Identical to the old check whenever dmin >= r_r.
WALL_RECOVERY = os.environ.get("V3_WALLREC", "0") == "1"
# progress search (revision method change M-4, 2026-12-21, post hoc after E6, OFF by default; V3_PROGRESS=1):
# after T_PROG of HOLD at rest, search a wider library of arcs, each verified by the full check (no
# exemption), and execute for up to PROG_T the one that most reduces the distance to the planner's waypoint
# plus PROG_W x heading error. Only the choice among verified motions changes, so Theorem 1 is unaffected.
# Same as navstack/swept_filter_v3.py; here the waypoint comes in the observation (robot frame, key "wp").
T_PROG, PROG_T, PROG_W, PROG_GAIN = 2.0, 1.0, 0.3, 0.05
PROG_LIB = [(u, d) for u in (0.3, 0.15) for d in (-MAX_STEER, -0.3, -0.15, 0.0, 0.15, 0.3, MAX_STEER)] + \
           [(MIN_LINEAR, d) for d in (-MAX_STEER, 0.0, MAX_STEER)]


def _f(name, default):
    v = os.environ.get(name)
    return float(v) if v not in (None, "") else default


class Params:
    def __init__(self):
        self.tl = _f("ACT_TL", 0.0)
        self.ab = _f("ACT_AB", math.inf)
        self.aacc = _f("ACT_AACC", self.ab)
        self.ah = _f("V3_AH", 0.0)
        self.epsp = _f("V3_EPSP", 0.0)
        self.epsv = _f("V3_EPSV", 0.0)
        self.track_r = _f("V3_TRACK_R", 8.0)
        self.evade = _f("V3_EVADE", 1.0) > 0.5
        self.recover = _f("V3_RECOVER", 0.0) > 0.5
        self.progress = _f("V3_PROGRESS", 0.0) > 0.5


# ---------------------------------------------------------------- geometry
def arc_first_contact(px, py, c, delta):
    """Lemma 1, vectorised: arc length along the forward arc of steering delta until the
    reference point is within c of each point (px, py). inf if never."""
    px, py, c = np.broadcast_arrays(np.asarray(px, float), np.asarray(py, float), np.asarray(c, float))
    out = np.full(px.shape, math.inf)
    start_in = np.hypot(px, py) <= c
    if abs(delta) < 1e-6:
        ok = (np.abs(py) < c) & (px > 0)
        out[ok] = px[ok] - np.sqrt(c[ok] ** 2 - py[ok] ** 2)
    else:
        rs = WHEELBASE / math.tan(delta); r = abs(rs); sg = 1.0 if rs > 0 else -1.0
        rx = np.hypot(px, py - rs)
        ok = np.abs(rx - r) < c
        gam = np.clip((r * r + rx[ok] ** 2 - c[ok] ** 2) / (2 * r * rx[ok]), -1.0, 1.0)
        phi0 = math.atan2(-rs, 0.0)
        d = np.mod(sg * (np.arctan2(py[ok] - rs, px[ok]) - phi0), 2 * math.pi)
        out[ok] = r * np.maximum(d - np.arccos(gam), 0.0)
    out[start_in] = 0.0
    return out


def arc_pos(s, delta):
    """Reference-point position after forward arc length s (array) with steering delta."""
    s = np.asarray(s, float)
    if abs(delta) < 1e-6:
        return np.stack([s, np.zeros_like(s)], -1)
    rs = WHEELBASE / math.tan(delta)
    return np.stack([rs * np.sin(s / rs), rs * (1 - np.cos(s / rs))], -1)


# ---------------------------------------------------------------- actuator profile
def profile(v0, targets, p):
    """Simulate |speed| (same sign throughout) under the actuator model. targets: list of
    commanded |speeds|, one per period (in-flight first, then candidate); afterwards 0.
    Returns sample times, travelled arc length, speed at samples."""
    dt_s = H
    t, s, v = 0.0, 0.0, abs(v0)
    ts, ss, vs = [0.0], [0.0], [v]
    seq = list(targets)
    t_end_cmd = len(seq) * DT
    for _ in range(4000):
        k = int(t / DT + 1e-9)
        tgt = seq[k] if k < len(seq) else 0.0
        if tgt < v:
            v_new = tgt if math.isinf(p.ab) else max(tgt, v - p.ab * dt_s)
        else:
            v_new = tgt if math.isinf(p.aacc) else min(tgt, v + p.aacc * dt_s)
        s += 0.5 * (v + v_new) * dt_s; v = v_new; t += dt_s
        ts.append(t); ss.append(s); vs.append(v)
        if t >= t_end_cmd and v <= 1e-9:
            break
    return np.array(ts), np.array(ss), np.array(vs)


# ---------------------------------------------------------------- the filter
class SafetyFilterV3:
    def __init__(self, params: Params | None = None):
        self.p = params or Params()
        self.reset()

    def reset(self):
        self.backup_delta = 0.0
        self.hold_t = 0.0
        self.evade_left = 0.0
        self.evade_cmd = None
        self.stats = dict(nominal=0, pullover=0, intervene=0, backup=0, evade=0, hold=0, assist=0, warn=0, steps=0, recover=0, progress=0)

    # observation in robot frame -------------------------------------------------
    @staticmethod
    def observe(env, track_r):
        lidar = np.asarray(env._cast_lidar(), float) * LIDAR_MAX
        hit = lidar < LIDAR_MAX - 1e-6
        stat = np.stack([lidar[hit] * _COS[hit], lidar[hit] * _SIN[hit]], 1)
        h = float(env._robot_heading); ch, sh = math.cos(h), math.sin(h)
        rot = np.array([[ch, sh], [-sh, ch]])
        rp = np.asarray(env._robot_pos, float)
        P, V, R = [], [], []
        for a in env._crowd.agents:
            d = np.asarray(a.pos, float) - rp
            if np.hypot(*d) <= track_r:
                P.append(rot @ d); V.append(rot @ np.asarray(a.vel, float)); R.append(float(a.radius))
        P = np.array(P).reshape(-1, 2); V = np.array(V).reshape(-1, 2); R = np.array(R)
        inflight = [float(c) for c in getattr(env, "_cmd_queue", [])]
        return dict(stat=stat, P=P, V=V, R=R, v0=float(env._robot_speed), inflight=inflight)

    # verification of one manoeuvre -------------------------------------------
    def _verify(self, o, u, delta, forward, evade=False):
        """Passive-safety check of: in-flight commands, then |u| for one period, then stop."""
        p = self.p
        sgn = 1.0 if forward else -1.0
        stat, P, V = o["stat"].copy(), o["P"].copy(), o["V"].copy()
        if not forward:                                   # mirror: reverse arc == forward arc
            stat[:, 0] *= -1; P[:, 0] *= -1; V[:, 0] *= -1
        inflight = [abs(c) if c * sgn >= 0 else 0.0 for c in o["inflight"]]
        ts, ss, vs = profile(o["v0"] if o["v0"] * sgn >= 0 else 0.0, inflight + [abs(u)], p)
        s_stop = ss[-1]
        if s_stop > 1e-9 and len(stat):
            # hard clearance r_r (Lemma 1, exact); the comfort buffer MARGIN_LAT is enforced only down
            # to the current clearance ("buffer recovery": inside the buffer, never get closer)
            dmin = float(np.min(np.hypot(stat[:, 0], stat[:, 1])))
            cb = max(ROBOT_RADIUS, min(ROBOT_RADIUS + MARGIN_LAT, dmin - BUF_EPS)) if BUF_RECOVERY else ROBOT_RADIUS + MARGIN_LAT
            c = np.full(len(stat), cb)
            if WALL_RECOVERY:
                dd = np.hypot(stat[:, 0], stat[:, 1])
                inside = dd < ROBOT_RADIUS + BUF_EPS
                c[inside] = dd[inside] - BUF_EPS      # never closer than now
            if s_stop > float(np.min(arc_first_contact(stat[:, 0], stat[:, 1], c, delta))) - MARGIN_FWD:
                return False, s_stop
        moving = vs > V_REST
        if moving.any() and len(P):
            tt, sv = ts[moving], ss[moving]
            pos = arc_pos(sv, delta)                                   # (T, 2)
            q = P[None, :, :] + V[None, :, :] * tt[:, None, None]      # (T, N, 2)
            dist = np.linalg.norm(pos[:, None, :] - q, axis=2)
            u_i = np.linalg.norm(V, axis=1)[None, :] + p.epsv + p.ah * (tt[:, None] + H)
            reach = (ROBOT_RADIUS + o["R"][None, :] + p.epsp + p.epsv * tt[:, None]
                     + 0.5 * p.ah * tt[:, None] ** 2)                        # contact with R_i(tau)
            if BUF_RECOVERY:
                # hard (Theorem 1): sampled distance > contact + motion of both bodies between samples;
                # comfort buffer m_p, enforced at the samples and only down to the current gap
                gap0 = np.linalg.norm(P, axis=1) - (ROBOT_RADIUS + o["R"] + p.epsp)
                m_i = np.clip(gap0 - BUF_EPS, 0.0, MARGIN_LAT_PED)[None, :]
                need = np.maximum(reach + (vs[moving][:, None] + u_i) * H, reach + m_i)
            else:
                need = reach + MARGIN_LAT_PED + (vs[moving][:, None] + u_i) * H
            bad = dist <= need
            if evade:      # evasive motion: only samples where the robot closes on the person count
                if abs(delta) < 1e-6:
                    tan = np.stack([np.ones_like(sv), np.zeros_like(sv)], -1)
                else:
                    th = sv * math.tan(delta) / WHEELBASE
                    tan = np.stack([np.cos(th), np.sin(th)], -1)
                # sound exemption: only if the robot moves away from EVERY point of the reachable
                # disk (its centre lies behind the robot's direction of motion by more than its radius)
                closing = np.einsum("tk,tnk->tn", tan, q - pos[:, None, :]) > -need
                bad &= closing
            if bad.any():
                return False, s_stop
        return True, s_stop

    def _threat(self, o, horizon):
        """Could some pedestrian reach the (stationary) robot within `horizon`?"""
        P, V = o["P"], o["V"]
        if not len(P):
            return False, math.inf
        tt = np.arange(0.0, horizon + 1e-9, H)
        q = P[None] + V[None] * tt[:, None, None]
        d = np.linalg.norm(q, axis=2)
        need = ROBOT_RADIUS + o["R"][None] + MARGIN_LAT_PED + self.p.epsp + self.p.epsv * tt[:, None] \
            + 0.5 * self.p.ah * tt[:, None] ** 2
        return bool((d <= need).any()), float(np.min(d - (ROBOT_RADIUS + o["R"][None])))

    def _nominal_sep(self, o, u, delta, forward, horizon=T_W):
        """Min predicted surface separation over the horizon (constant-velocity people)."""
        sgn = 1.0 if forward else -1.0
        P, V = o["P"].copy(), o["V"].copy()
        if not forward:
            P[:, 0] *= -1; V[:, 0] *= -1
        ts, ss, _ = profile(0.0, [abs(u)] * int(round(EVADE_T / DT)), self.p)
        tt = np.arange(0.0, horizon + 1e-9, H)
        sv = np.interp(tt, ts, ss)
        pos = arc_pos(sv, delta)
        q = P[None] + V[None] * tt[:, None, None]
        return float(np.min(np.linalg.norm(pos[:, None] - q, axis=2) - (ROBOT_RADIUS + o["R"][None])))

    # main entry ----------------------------------------------------------------
    def __call__(self, action, env):
        p = self.p
        o = self.observe(env, p.track_r)
        v, delta = float(action[0]), float(np.clip(action[1], -MAX_STEER, MAX_STEER))
        self.stats["steps"] += 1
        at_rest = abs(o["v0"]) <= V_REST and all(abs(c) <= V_REST for c in o["inflight"])
        warn, _ = self._threat(o, T_WARN)
        self.stats["warn"] += int(warn)

        # an evasive manoeuvre in progress replaces the driver's command while it still verifies
        if self.evade_left > 0 and self.evade_cmd is not None:
            u, d = self.evade_cmd[:2]
            strict = len(self.evade_cmd) > 2               # recovery / progress: full check, no exemption
            self.evade_left -= DT
            if self._verify(o, u, d, u >= 0, evade=not strict)[0]:
                self.stats[self.evade_cmd[2] if strict else "evade"] += 1
                return self._out(u, d)
            self.evade_left, self.evade_cmd = 0.0, None

        forward = v >= 0
        moving_fwd = o["v0"] > V_REST
        if (forward and o["v0"] < -V_REST) or (not forward and moving_fwd):
            # direction change while moving: continue the stored (verified) stop, as Theorem 1
            # requires; the driver's new steering is not applied until the robot is at rest
            # (audit fix 2026-12-21: before, the stop was braked along the unverified new arc)
            self.stats["backup"] += 1
            return self._out(0.0, self.backup_delta)
        # 1) commanded manoeuvre (a commanded stand-still at rest goes to the threat check)
        stand_still = at_rest and abs(v) <= V_REST
        ok = (not stand_still) and self._verify(o, v, delta, forward)[0]
        if stand_still and not self._threat(o, T_W)[0]:
            self.hold_t = 0.0
            self.stats["nominal"] += 1
            return self._out(0.0, delta)
        # 1b) PULL-OVER (active separation, L1): a person is predicted to come close while the
        # robot drives on -> try verified side arcs at reduced speed that keep more separation.
        if warn and not stand_still and forward and p.evade:
            sep_cmd = self._nominal_sep(o, max(v, 0.0), delta, True, T_WARN) if ok else -math.inf
            if sep_cmd < D_SEP:
                best_po = None
                for d in (-MAX_STEER, -0.3, 0.3, MAX_STEER, delta):
                    d = float(np.clip(d, -MAX_STEER, MAX_STEER))
                    u = min(abs(v), PULL_V)
                    if self._verify(o, u, d, True)[0]:
                        sep = self._nominal_sep(o, u, d, True, T_WARN)
                        if best_po is None or sep > best_po[0]:
                            best_po = (sep, u, d)
                if best_po is not None and best_po[0] > sep_cmd + 0.1:
                    self.backup_delta, self.hold_t = best_po[2], 0.0
                    self.stats["pullover"] += 1
                    return self._out(best_po[1], best_po[2])
        if ok:
            self.backup_delta, self.hold_t = delta, 0.0
            self.stats["nominal"] += 1
            return self._out(v, delta)
        self.evade_left, self.evade_cmd = 0.0, None
        # 2) nearby arcs, lower speeds (v2's rule: switch arcs only for a clear gain)
        best = None
        for k, off in enumerate(STEER_ALTS):
            d = float(np.clip(delta + off, -MAX_STEER, MAX_STEER))
            for fr in SPEED_FRACS:
                u = abs(v) * fr
                if self._verify(o, u if forward else -u, d, forward)[0]:
                    if best is None or (k == 0 and u >= best[0]) or u > best[0] + 0.05:
                        best = (u, d)
                    break
        if best is not None and best[0] > V_REST:
            self.backup_delta, self.hold_t = best[1], 0.0
            self.stats["intervene"] += 1
            return self._out(best[0] if forward else -best[0], best[1])
        # 3) moving and nothing verifies: continue the stored braking manoeuvre (Theorem 1)
        if not at_rest:
            self.stats["backup"] += 1
            return self._out(0.0, self.backup_delta)
        # 4) at rest: evade if a reachable set will reach the robot, else hold
        threat, sep_stay = self._threat(o, T_W)
        if threat and p.evade:
            cands = [(MIN_LINEAR, d) for d in (-MAX_STEER, 0.0, MAX_STEER)] + \
                    [(EVADE_V_FWD, d) for d in (-MAX_STEER, MAX_STEER)]
            scored = []
            for u, d in cands:
                fwd = u >= 0
                if self._verify(o, u, d, fwd, evade=True)[0]:
                    scored.append((self._nominal_sep(o, u, d, fwd), u, d))
            if scored:
                sep, u, d = max(scored)
                if sep > sep_stay + 0.05:
                    self.evade_cmd, self.evade_left = (u, d), EVADE_T - DT
                    self.backup_delta, self.hold_t = d, 0.0
                    self.stats["evade"] += 1
                    return self._out(u, d)
        if p.recover and not threat and self.hold_t >= T_STALL:
            sg = -1.0 if delta > 0 else 1.0                # reverse with counter-steer turns the nose
            for d in (sg * MAX_STEER, 0.0, -sg * MAX_STEER):   # toward the driver's side
                if self._verify(o, MIN_LINEAR, d, False)[0]:
                    self.evade_cmd, self.evade_left = (MIN_LINEAR, d, "recover"), RECOVER_T - DT
                    self.backup_delta, self.hold_t = d, 0.0
                    self.stats["recover"] += 1
                    return self._out(MIN_LINEAR, d)
        if p.progress and o.get("wp") is not None and self.hold_t >= T_PROG - 1e-9 \
                and int(round(self.hold_t / DT)) % 5 == 0:
            best = self._progress(o)
            if best is not None:
                u, d = best
                self.evade_cmd, self.evade_left = (u, d, "progress"), PROG_T - DT
                self.backup_delta, self.hold_t = d, 0.0
                self.stats["progress"] += 1
                return self._out(u, d)
        self.hold_t += DT
        self.stats["hold"] += 1
        self.stats["assist"] += int(self.hold_t > T_HOLD)
        return self._out(0.0, self.backup_delta)

    def _progress(self, o):
        """Best verified library arc toward the waypoint o["wp"] (robot frame), or None."""
        wp = np.asarray(o["wp"], float)

        def score(pos, hd):
            e = math.atan2(wp[1] - pos[1], wp[0] - pos[0]) - hd
            return float(np.hypot(*(wp - pos))) + PROG_W * abs(math.atan2(math.sin(e), math.cos(e)))
        base, best = score(np.zeros(2), 0.0), None
        for u, d in PROG_LIB:
            fwd = u > 0
            if not self._verify(o, u, d, fwd)[0]:
                continue
            s_len = abs(u) * PROG_T
            x, y = arc_pos(np.array([s_len]), d)[0]
            th = s_len * math.tan(d) / WHEELBASE
            if not fwd:                                    # reverse arc: mirror of the forward arc
                x, th = -x, -th
            sc = score(np.array([x, y]), th)
            if sc < base - PROG_GAIN and (best is None or sc < best[0]):
                best = (sc, u, d)
        return None if best is None else best[1:]

    @staticmethod
    def _out(v, d):
        return np.array([np.clip(v, MIN_LINEAR, MAX_LINEAR), np.clip(d, -MAX_STEER, MAX_STEER)], dtype=np.float32)
