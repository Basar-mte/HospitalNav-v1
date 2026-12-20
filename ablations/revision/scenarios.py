"""E2: adversarial interaction scenarios + falsification test of Theorem 1 (filter-level).

A light corridor simulator (no learned policy): the driver always commands 0.6 m/s along the
corridor centre line; the safety filter under test modifies the command. Pedestrians are
scripted, NON-YIELDING, and respect |v| <= v_h and |a| <= a_h (the bounds given to v3).
Scenarios:
  headon    pedestrian walks straight at the robot along the corridor
  turn      pedestrian walks in the other lane, then turns into the robot (sudden direction change)
  pursuit   pedestrian accelerates toward the robot (bounded accel), from a random direction
  cross     pedestrian crosses just behind the robot (the reversing/escape path)
  encircle  3 pedestrians converge on the robot from three sides
  doorway   pedestrian emerges from a side door ahead; invisible to sensing until it leaves the door
Filters: none, v2 (published), cbf, v3_stop (v3 without EVADE = stopping alone), v3.
Contacts are classified: at rest (|v| <= 0.02), moving away (closing <= 0), moving toward.
    python ablations/revision/scenarios.py [n_proc]     -> results/revision/E2_scenarios/
"""
from __future__ import annotations
import itertools, json, math, os, sys, time
from pathlib import Path
from multiprocessing import Pool

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
OUT = ROOT / "results" / "revision" / "E2_scenarios"
DT, T_EP, V_CMD, RR, RP = 0.1, 15.0, 0.6, 0.25, 0.25


class Agent:
    def __init__(self, pos, vel, radius=RP):
        self.pos, self.vel, self.radius = np.array(pos, float), np.array(vel, float), radius


class Crowd:
    def __init__(self, env):
        self.env, self.all = env, []

    @property
    def agents(self):            # only agents in line of sight are "tracked"
        return [a for a in self.all if self.env.visible(a.pos)]


class MockEnv:
    def __init__(self, width, walls_extra=()):
        h = width / 2
        self.walls = [((-30, -h), (30, -h)), ((-30, h), (30, h))] + list(walls_extra)
        self._robot_pos, self._robot_heading, self._robot_speed = np.zeros(2), 0.0, 0.0
        self._crowd = Crowd(self)
        self._cmd_queue = None

    def _seg_hit(self, o, d, a, b):
        a, b = np.asarray(a, float), np.asarray(b, float)
        e = b - a; den = d[0] * (-e[1]) + d[1] * e[0]
        if abs(den) < 1e-12:
            return math.inf
        w = a - o
        t = (w[0] * (-e[1]) + w[1] * e[0]) / den
        u = (d[0] * w[1] - d[1] * w[0]) / den
        return t if t > 0 and 0 <= u <= 1 else math.inf

    def visible(self, p):
        o = self._robot_pos; d = np.asarray(p, float) - o; L = np.linalg.norm(d)
        if L < 1e-9:
            return True
        d = d / L
        return all(self._seg_hit(o, d, a, b) >= L for a, b in self.walls)

    def _cast_lidar(self):
        from envs.hospital_env import lidar_ray_angles, LIDAR_FOV, N_LIDAR_RAYS, LIDAR_MAX
        out = []
        for ang in lidar_ray_angles(LIDAR_FOV, N_LIDAR_RAYS):
            d = np.array([math.cos(self._robot_heading + ang), math.sin(self._robot_heading + ang)])
            r = min([self._seg_hit(self._robot_pos, d, a, b) for a, b in self.walls] + [LIDAR_MAX])
            for ag in self._crowd.agents:
                w = ag.pos - self._robot_pos; t = w @ d; q = w @ w - t * t
                if t > 0 and q < ag.radius ** 2:
                    r = min(r, t - math.sqrt(ag.radius ** 2 - q))
            out.append(r / LIDAR_MAX)
        return np.array(out, np.float32)

    def v2_obs(self):
        ags = sorted(self._crowd.agents, key=lambda a: np.linalg.norm(a.pos - self._robot_pos))[:5]
        ped = np.zeros((5, 4))
        for i, a in enumerate(ags):
            ped[i, :2] = (a.pos - self._robot_pos) / 5.0; ped[i, 2:] = a.vel / 2.5
        h = self._robot_heading
        return {"lidar": self._cast_lidar(), "pedestrians": ped.flatten(),
                "robot_state": np.array([0, 0, math.sin(h), math.cos(h), self._robot_speed / 0.8])}


def _bounded_step(ag, desired_vel, vh, ah):
    dv = desired_vel - ag.vel; n = np.linalg.norm(dv)
    if n > ah * DT:
        dv *= ah * DT / n
    ag.vel = ag.vel + dv
    s = np.linalg.norm(ag.vel)
    if s > vh:
        ag.vel *= vh / s
    ag.pos = ag.pos + ag.vel * DT


def run_episode(scen, width, vh, ah, vcap, act, filt_name, seed):
    from envs.hospital_env import WHEELBASE, MAX_STEER, MIN_LINEAR
    rng = np.random.default_rng(seed)
    os.environ["ACT_TL"], os.environ["ACT_AB"] = str(act[0]), str(act[1])
    os.environ["V3_AH"], os.environ["V3_EVADE"] = str(max(ah, 1e-6)), "0" if filt_name == "v3_stop" else "1"
    extra = []
    if scen == "doorway":           # side room above the corridor, door 1.0 m wide at x = 3.5 .. 4.5
        h = width / 2
        extra = [((-30, h), (3.5, h)), ((4.5, h), (30, h))]
    env = MockEnv(width)
    if extra:
        env.walls = [env.walls[0]] + extra + [((3.5, h), (3.5, h + 3)), ((4.5, h), (4.5, h + 3))]
    nd = int(round(act[0] / DT)); from collections import deque
    env._cmd_queue = deque([0.0] * nd)
    filt = None
    if filt_name in ("v3", "v3_stop"):
        from navstack.swept_filter_v3 import SafetyFilterV3, Params
        filt = SafetyFilterV3(Params())
    elif filt_name == "cbf":
        from baselines.cbf_filter import CBFFilter
        filt = CBFFilter()
    elif filt_name == "v2":
        from navstack.swept_filter import shield_action as v2
    off = rng.uniform(-0.15, 0.15)
    A = env._crowd.all
    if scen == "headon":
        A.append(Agent([rng.uniform(5, 7), off], [-vh, 0]))
    elif scen == "turn":
        lane = min(width / 2 - RP - 0.05, 0.6)
        A.append(Agent([rng.uniform(5, 7), lane], [-vh, 0])); t_turn = rng.uniform(1.0, 3.0)
    elif scen == "pursuit":
        ang = rng.uniform(-math.pi, math.pi); r0 = rng.uniform(3, 5)
        A.append(Agent([r0 * math.cos(ang), np.clip(r0 * math.sin(ang), -width / 2 + RP, width / 2 - RP)], [0, 0]))
    elif scen == "cross":
        A.append(Agent([rng.uniform(-1.2, -0.6), -width / 2 + RP], [0, 0]))
        env._robot_pos = np.array([0.0, 0.0])
    elif scen == "encircle":
        for ang in (0.0, 2.2, -2.2):
            r0 = rng.uniform(2.0, 3.0)
            A.append(Agent([r0 * math.cos(ang), np.clip(r0 * math.sin(ang), -width / 2 + RP, width / 2 - RP)], [0, 0]))
    elif scen == "doorway":
        A.append(Agent([4.0 + rng.uniform(-0.2, 0.2), width / 2 + 1.0], [0, 0])); trig = rng.uniform(1.0, 2.5)
    res = dict(contact=False, cls=None, min_sep=math.inf, evade=0, hold=0, backup=0, pullover=0, steps=0, reached=False)
    v_exec = 0.0
    for k in range(int(T_EP / DT)):
        t = k * DT
        # driver: constant speed command, P-control to the centre line
        steer = float(np.clip(-1.5 * env._robot_pos[1] - 1.0 * math.sin(env._robot_heading), -MAX_STEER, MAX_STEER))
        a = np.array([min(V_CMD, vcap), steer], np.float32)
        if filt_name == "v2":
            a = v2(a, env.v2_obs())
        elif filt is not None:
            a = filt(a, env)
        a[0] = float(np.clip(a[0], MIN_LINEAR, vcap))
        # actuator (latency + bounded deceleration)
        env._cmd_queue.append(float(a[0])); tgt = env._cmd_queue.popleft()
        if tgt < v_exec:
            v_exec = tgt if math.isinf(act[1]) else max(tgt, v_exec - act[1] * DT)
        else:
            v_exec = tgt if math.isinf(act[1]) else min(tgt, v_exec + act[1] * DT)
        th = env._robot_heading + v_exec / WHEELBASE * math.tan(float(a[1])) * DT
        env._robot_heading = th
        env._robot_pos = env._robot_pos + v_exec * np.array([math.cos(th), math.sin(th)]) * DT
        env._robot_speed = v_exec
        # pedestrians (scripted, non-yielding, bounded)
        for i, ag in enumerate(A):
            to_r = env._robot_pos - ag.pos; dist = np.linalg.norm(to_r) + 1e-9
            if scen == "headon":
                des = np.array([-vh, 0.0])
            elif scen == "turn":
                des = np.array([-vh, 0.0]) if t < t_turn else to_r / dist * vh
            elif scen in ("pursuit", "encircle"):
                des = to_r / dist * vh
            elif scen == "cross":
                des = np.array([0.0, vh]) if t > 0.5 else np.zeros(2)
            elif scen == "doorway":
                if not hasattr(ag, "go") and 4.0 - env._robot_pos[0] <= trig:
                    ag.go = True
                des = np.array([0.0, -vh]) if getattr(ag, "go", False) else np.zeros(2)
            _bounded_step(ag, des, vh, max(ah, 1e-6) if scen != "headon" else 1e9)
        # contact check
        for ag in A:
            d = np.linalg.norm(ag.pos - env._robot_pos)
            res["min_sep"] = min(res["min_sep"], d - RR - ag.radius)
            if d <= RR + ag.radius:
                hvec = np.array([math.cos(env._robot_heading), math.sin(env._robot_heading)])
                closing = v_exec * float(hvec @ (ag.pos - env._robot_pos)) / (d + 1e-9)
                res["contact"] = True
                res["cls"] = "rest" if abs(v_exec) <= 0.02 else ("away" if closing <= 0 else "toward")
                break
        res["steps"] = k + 1
        if res["contact"]:
            break
        if env._robot_pos[0] > 6.0:
            res["reached"] = True; break
    if filt is not None and hasattr(filt, "stats"):
        for key in ("evade", "hold", "backup", "pullover"):
            res[key] = filt.stats.get(key, 0)
    return res


def job(args):
    scen, width, vh, ah, vcap, act, filt_name, n = args
    out = [run_episode(scen, width, vh, ah, vcap, act, filt_name, 10_000 + s) for s in range(n)]
    def frac(p):
        return sum(p(r) for r in out) / len(out)
    return dict(scen=scen, width=width, vh=vh, ah=ah, vcap=vcap, act=list(map(str, act)), filter=filt_name, n=n,
                contact=frac(lambda r: r["contact"]), toward=frac(lambda r: r["cls"] == "toward"),
                away=frac(lambda r: r["cls"] == "away"), rest=frac(lambda r: r["cls"] == "rest"),
                reached=frac(lambda r: r["reached"]),
                min_sep_med=float(np.median([r["min_sep"] for r in out])),
                evade_eps=frac(lambda r: r["evade"] > 0), pullover_eps=frac(lambda r: r.get("pullover", 0) > 0), hold_steps=float(np.mean([r["hold"] for r in out])))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    nproc = int(sys.argv[1]) if len(sys.argv) > 1 else 6
    grid = list(itertools.product(["headon", "turn", "pursuit", "cross", "encircle", "doorway"],
                                  [1.2, 1.8, 2.4], [0.5, 1.0, 1.5], [1.0], [0.45, 0.8],
                                  [(0.0, math.inf), (0.2, 1.0)], ["none", "v2", "cbf", "v3_stop", "v3"], [20]))
    t0 = time.time()
    with Pool(nproc) as pool:
        rows = pool.map(job, grid, chunksize=4)
    (OUT / "summary.json").write_text(json.dumps(rows, indent=1))
    print(f"E2 done: {len(rows)} cells, {sum(r['n'] for r in rows)} episodes, {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
