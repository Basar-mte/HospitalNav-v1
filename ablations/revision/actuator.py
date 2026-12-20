"""Revision patches (evaluation-only, env-var driven; no-op when unset).

  ACT_TL=s        actuation latency: a speed command takes effect s seconds later (multiple of DT)
  ACT_AB=a        executed speed may fall by at most a*DT per step (finite braking)
  ACT_AACC=a      ... and rise by at most a*DT per step (default = ACT_AB)
  NOYIELD_FRAC=f  fraction f of pedestrians ignore the robot (per-agent flag read by
                  envs/pedestrians.py). The draw is a deterministic hash of the agent's
                  spawn position, so it does not consume the episode RNG and is identical
                  for every driver on the same episode.
The safety filters read the same ACT_* variables (navstack/swept_filter_v3.Params), i.e. the
filter knows the actuator model (assumption A2).
"""
from __future__ import annotations
import collections, math, os

import numpy as np

import envs.hospital_env as em
import envs.pedestrians as peds


def _f(name):
    v = os.environ.get(name)
    return float(v) if v not in (None, "") else None


def apply_from_env() -> dict:
    E = em.HospitalNavEnv
    if getattr(E, "_revision_cfg", None) is not None:
        return E._revision_cfg
    tl, ab, frac = _f("ACT_TL"), _f("ACT_AB"), _f("NOYIELD_FRAC")
    aacc = _f("ACT_AACC") if _f("ACT_AACC") is not None else ab
    cfg = dict(tl=tl or 0.0, ab=ab if ab is not None else math.inf,
               aacc=aacc if aacc is not None else math.inf, frac=frac or 0.0)

    if cfg["tl"] > 0 or not math.isinf(cfg["ab"]) or not math.isinf(cfg["aacc"]):
        n_delay = int(round(cfg["tl"] / em.DT))
        _orig_step, _orig_reset_state = E.step, E._reset_state

        def _reset_state(self):
            _orig_reset_state(self)
            self._cmd_queue = collections.deque([0.0] * n_delay)

        def step(self, action):
            a = np.asarray(action, dtype=np.float32).copy()
            q = getattr(self, "_cmd_queue", None)
            if q is None:
                q = self._cmd_queue = collections.deque([0.0] * n_delay)
            q.append(float(a[0]))
            tgt = q.popleft()
            v0 = float(self._robot_speed)
            lo = -math.inf if math.isinf(cfg["ab"]) else None
            if tgt < v0:
                v = tgt if math.isinf(cfg["ab"]) else max(tgt, v0 - cfg["ab"] * em.DT)
            else:
                v = tgt if math.isinf(cfg["aacc"]) else min(tgt, v0 + cfg["aacc"] * em.DT)
            a[0] = v
            return _orig_step(self, a)
        E._reset_state, E.step = _reset_state, step

    if cfg["frac"] > 0:
        _orig_crowd_step = peds.PedestrianCrowd.step

        def crowd_step(self, dt=0.1, robot_pos=None):
            for ag in self.agents:
                if not hasattr(ag, "noyield"):
                    x, y = float(ag.pos[0]), float(ag.pos[1])
                    u = math.modf(abs(math.sin(x * 12.9898 + y * 78.233)) * 43758.5453)[0]
                    ag.noyield = u < cfg["frac"]
            return _orig_crowd_step(self, dt, robot_pos=robot_pos)
        peds.PedestrianCrowd.step = crowd_step

    E._revision_cfg = cfg
    if cfg["tl"] or cfg["frac"] or not math.isinf(cfg["ab"]):
        print(f"[revision] patch applied: {cfg}", flush=True)
    return cfg
