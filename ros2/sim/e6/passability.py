"""E6 passability check (2026-12-21): at every held moment of a PSV run, freeze the walkers and ask whether
ANY collision-free path exists for the robot disc (holonomic, kinematics ignored = optimistic) that brings it
1 m closer to its current planner waypoint. 'blocked' = no such path: no controller could make progress at that
instant (frozen-scene version of Prop. 2 (b), generalised to many walkers and real walls).
Also 'swept 2 s': each walker blocks the capsule of its constant-velocity path over the next 2 s (velocity from 0.5 s of its log).
Levels: 'contact' = r_r + r_i to walkers, r_r to walls; 'margin' = PSV margins added (+0.15 walkers, +0.03 walls).
Usage: python analysis/passability.py RESULTS_DIR [RESULTS_DIR ...]"""
import csv, glob, os, sys
import numpy as np
from PIL import Image

RR, RI, RES, OX, OY = 0.25, 0.25, 0.05, -1.0, -1.0
HERE = os.path.dirname(os.path.abspath(__file__))
MAP = os.path.join(HERE, "..", "ws/src/hospitalnav_deploy/worlds/hospital_map_walled.pgm")
occ = np.array(Image.open(MAP)) < 128
occ = occ[::-1]                                   # row 0 = y = OY
H, W = occ.shape

def inflate(m, r):
    k = int(np.ceil(r / RES)); out = np.zeros_like(m)
    for dy in range(-k, k + 1):
        for dx in range(-k, k + 1):
            if (dx * dx + dy * dy) * RES * RES <= r * r:
                out |= np.roll(np.roll(m, dy, 0), dx, 1)
    return out
WALL = {"contact": inflate(occ, RR), "margin": inflate(occ, RR + 0.03)}
PEDR = {"contact": RR + RI, "margin": RR + RI + 0.15}
HALF = 80                                           # 4 m window half-size in cells

def blocked(level, rx, ry, gx, gy, peds, vels=None, horizon=0.0):
    ci, cj = int((ry - OY) / RES), int((rx - OX) / RES)
    i0, i1, j0, j1 = max(ci - HALF, 0), min(ci + HALF, H), max(cj - HALF, 0), min(cj + HALF, W)
    ys = OY + (np.arange(i0, i1) + 0.5) * RES; xs = OX + (np.arange(j0, j1) + 0.5) * RES
    X, Y = np.meshgrid(xs, ys)
    free = ~WALL[level][i0:i1, j0:j1]
    for n, (px, py) in enumerate(peds):
        if abs(px - rx) < 6 and abs(py - ry) < 6:
            vx, vy = vels[n] if vels is not None else (0.0, 0.0)
            ex, ey = px + vx * horizon, py + vy * horizon          # capsule: walker's straight path over the horizon
            L2 = (ex - px) ** 2 + (ey - py) ** 2
            if L2 < 1e-9:
                free &= (X - px) ** 2 + (Y - py) ** 2 > PEDR[level] ** 2
            else:
                u = np.clip(((X - px) * (ex - px) + (Y - py) * (ey - py)) / L2, 0, 1)
                free &= (X - px - u * (ex - px)) ** 2 + (Y - py - u * (ey - py)) ** 2 > PEDR[level] ** 2
    d0 = np.hypot(gx - rx, gy - ry)
    target = np.hypot(X - gx, Y - gy) <= max(d0 - 1.0, 0.3)
    reach = free & ((X - rx) ** 2 + (Y - ry) ** 2 <= 0.15 ** 2)
    if not reach.any():
        return True                                 # boxed in where it stands
    while True:
        g = reach.copy()
        g[1:] |= reach[:-1]; g[:-1] |= reach[1:]; g[:, 1:] |= reach[:, :-1]; g[:, :-1] |= reach[:, 1:]
        g &= free
        if (g & target).any():
            return False
        if (g == reach).all():
            return True
        reach = g

def run(d, every=1.0, min_hold=5.0):
    rows = [r for r in csv.DictReader(open(os.path.join(d, "run.csv"))) if r["v3_stats"]]
    pr = list(csv.reader(open(os.path.join(d, "peds.csv")))); hdr = pr[0]
    pt = np.array([float(r[0]) for r in pr[1:]])
    xi = [k for k, h in enumerate(hdr) if h.endswith("_x")]
    hold = np.array([int(r["v3_stats"].split(";")[5]) for r in rows])
    inc = np.r_[False, np.diff(hold) > 0]
    # samples: held steps inside hold stretches >= min_hold, one per `every` s
    out, s, last = [], None, -1e9
    for i in range(len(rows)):
        if inc[i]:
            s = i if s is None else s
        else:
            s = None
        if s is None or (i - s) * 0.1 < min_hold:
            continue
        t = float(rows[i]["t"])
        if t - last < every or rows[i]["goal_x"] in ("nan", ""):
            continue
        last = t
        k = min(np.searchsorted(pt, t), len(pt) - 1); prow = pr[1 + k]
        peds = [(float(prow[j]), float(prow[j + 1])) for j in xi]
        k0 = max(np.searchsorted(pt, t - 0.5), 0); q = pr[1 + k0]; dt = max(pt[k] - pt[k0], 1e-3)
        vels = [((float(prow[j]) - float(q[j])) / dt, (float(prow[j + 1]) - float(q[j + 1])) / dt) for j in xi]
        rx, ry = float(rows[i]["x"]), float(rows[i]["y"])
        dmin = min(np.hypot(px - rx, py - ry) for px, py in peds)
        out.append((dmin, float(rows[i]["ped_min_m"] or "nan"),
                    blocked("contact", rx, ry, float(rows[i]["goal_x"]), float(rows[i]["goal_y"]), peds),
                    blocked("margin", rx, ry, float(rows[i]["goal_x"]), float(rows[i]["goal_y"]), peds),
                    blocked("contact", rx, ry, float(rows[i]["goal_x"]), float(rows[i]["goal_y"]), peds, vels, 2.0)))
    return out

if __name__ == "__main__":
    for root in sys.argv[1:]:
        tot = []
        print("==", root)
        for d in sorted(glob.glob(os.path.join(root, "*shield-v3*"))):
            if not os.path.exists(os.path.join(d, "peds.csv")):
                continue
            o = run(d); tot += o
            if o:
                a = np.array(o, float)
                print(f"{os.path.basename(d)[8:21]:13s} s{d[-2:]}  held samples {len(o):4d}  blocked(contact) {a[:,2].mean():5.1%}  "
                      f"blocked(margin) {a[:,3].mean():5.1%}  blocked(walkers swept 2 s) {a[:,4].mean():5.1%}  |pedmin csv-vs-log| {np.nanmedian(abs(a[:,0]-a[:,1])):.3f}")
        a = np.array(tot, float)
        print(f"ALL  held samples {len(a)}  blocked(contact) {a[:,2].mean():.1%}  blocked(margin) {a[:,3].mean():.1%}  blocked(walkers swept 2 s) {a[:,4].mean():.1%}")
        for lab, lo, hi in (("walker <0.75 m", 0, 0.75), ("walker 0.75-1.5 m", 0.75, 1.5), ("walker >1.5 m", 1.5, 99)):
            m = (a[:, 0] >= lo) & (a[:, 0] < hi)
            print(f"   {lab:18s} n {m.sum():5d}  blocked contact {a[m,2].mean():.1%}  margin {a[m,3].mean():.1%}  swept {a[m,4].mean():.1%}")
