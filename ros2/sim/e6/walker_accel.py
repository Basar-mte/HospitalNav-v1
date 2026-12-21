"""E6 (2026-12-21): how fast do the Gazebo walkers deviate from constant velocity? The PSV bounds this by
||p(t+tau) - p(t) - v(t) tau|| <= a_h tau^2 / 2 (a_h = 2.0 in E6). Measures that deviation directly (robust to
position noise) at tau = 0.5, 1, 2 s, with v(t) from the last 0.5 s, and the implied acceleration 2 dev / tau^2.
Steps longer than 1 m in one log sample (teleports/resets) are dropped.
Usage: python analysis/walker_accel.py RUN_DIR [RUN_DIR ...]"""
import csv, sys
import numpy as np

devs = {0.5: [], 1.0: [], 2.0: []}; speeds = []; jumps = 0
for d in sys.argv[1:]:
    rows = list(csv.reader(open(d + "/peds.csv"))); hdr = rows[0]
    A = np.array(rows[1:], float); t = A[:, 0]
    dt = np.median(np.diff(t))
    for j in [k for k, h in enumerate(hdr) if h.endswith("_x")]:
        P = A[:, [j, j + 1]]
        step = np.r_[0, np.hypot(*np.diff(P, axis=0).T)]
        bad = step > 1.0; jumps += bad.sum()
        n0 = int(round(0.5 / dt))
        for tau in devs:
            n = int(round(tau / dt))
            i = np.arange(n0, len(P) - n, 5)
            # drop windows that contain a jump
            cb = np.cumsum(bad); ok = cb[i + n] - cb[i - n0] == 0
            i = i[ok]
            v = (P[i] - P[i - n0]) / (t[i] - t[i - n0])[:, None]
            dev = np.hypot(*(P[i + n] - P[i] - v * (t[i + n] - t[i])[:, None]).T)
            devs[tau] += list(dev)
            if tau == 0.5:
                speeds += list(np.hypot(*v.T))
print(f"runs {len(sys.argv)-1}, dropped jump samples {jumps}")
s = np.array(speeds); print(f"walker speed: median {np.median(s):.2f}  p99 {np.percentile(s,99):.2f}  max {s.max():.2f} m/s")
for tau, v in devs.items():
    v = np.array(v); a = 2 * v / tau**2
    print(f"tau {tau:.1f} s  n {len(v):7d}  deviation p50 {np.median(v):.3f} p99 {np.percentile(v,99):.3f} p99.9 {np.percentile(v,99.9):.3f} max {v.max():.3f} m"
          f"  | PSV bound (a_h 2) {tau**2:.2f} m  | implied a: p99 {np.percentile(a,99):.2f} p99.9 {np.percentile(a,99.9):.2f} max {a.max():.2f} m/s^2"
          f"  | share above a_h=2: {np.mean(a>2):.4%}, above 1: {np.mean(a>1):.3%}, above 0.5: {np.mean(a>0.5):.2%}")
