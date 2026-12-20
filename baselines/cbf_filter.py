"""Standard control-barrier-function safety filter (revision baseline E8a).

First-order CBF on the reference-point position, the common form for speed-commanded mobile
robots: for each obstacle j (LiDAR point, or tracked person with velocity v_j),
    h_j = |p - p_j|^2 - D_j^2,   dh_j/dt = 2 (p - p_j) . (v e_theta - v_j) >= -alpha h_j.
In the robot frame this is linear in the speed v, so the QP  min (v - v_cmd)^2  reduces to
projecting v_cmd onto an interval. Steering passes unchanged (relative degree 2 in delta).
Infeasible interval -> v = 0. Same inputs as swept_filter_v3 (all tracked people within 8 m).
Env var: CBF_ALPHA (1/s, default 1.0).
"""
from __future__ import annotations
import os

import numpy as np

from envs.hospital_env import ROBOT_RADIUS, MAX_LINEAR, MIN_LINEAR, MAX_STEER
from navstack.swept_filter_v3 import SafetyFilterV3, MARGIN_LAT, MARGIN_LAT_PED, Params

ALPHA = float(os.environ.get("CBF_ALPHA", "1.0") or 1.0)


class CBFFilter:
    def __init__(self):
        self.track_r = Params().track_r
        self.reset()

    def reset(self):
        self.stats = dict(steps=0, modified=0, infeasible=0)

    def __call__(self, action, env):
        o = SafetyFilterV3.observe(env, self.track_r)
        v_cmd, delta = float(action[0]), float(action[1])
        X = np.vstack([o["stat"], o["P"]])
        Vj = np.vstack([np.zeros_like(o["stat"]), o["V"]])
        D = np.concatenate([np.full(len(o["stat"]), ROBOT_RADIUS + MARGIN_LAT),
                            ROBOT_RADIUS + o["R"] + MARGIN_LAT_PED])
        lo, hi = MIN_LINEAR, MAX_LINEAR
        if len(X):
            # constraint: -2 x_j,x v + 2 x_j . v_j + alpha (|x_j|^2 - D^2) >= 0
            b = 2 * np.sum(X * Vj, 1) + ALPHA * (np.sum(X * X, 1) - D ** 2)
            a = 2 * X[:, 0]
            ahead, behind = a > 1e-9, a < -1e-9
            if ahead.any():
                hi = min(hi, float(np.min(b[ahead] / a[ahead])))
            if behind.any():
                lo = max(lo, float(np.max(b[behind] / a[behind])))
            if (np.abs(a) <= 1e-9).any() and (b[np.abs(a) <= 1e-9] < 0).any():
                lo, hi = 1.0, 0.0                      # constraint violated whatever v is
        self.stats["steps"] += 1
        if lo > hi:
            self.stats["infeasible"] += 1
            v = 0.0
        else:
            v = float(np.clip(v_cmd, lo, hi))
        self.stats["modified"] += int(abs(v - v_cmd) > 1e-6)
        return np.array([v, np.clip(delta, -MAX_STEER, MAX_STEER)], dtype=np.float32)
