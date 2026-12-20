#!/usr/bin/env python3
"""E6 analysis: Gazebo check of the passive-safety veto (PSV; code shield 3).

    python3 analysis/analyze_e6.py results_E6                 # -> results_E6/E6_summary.{md,json}
    python3 analysis/analyze_e6.py results_E6 --reference OLD # also summarise an older campaign folder

Needs only numpy (no ROS). Reads every run folder (result.json, run.csv, peds.csv).

CONTACT (the published Gazebo definition, patrol_sequencer.PED_CONTACT_M): the robot centre comes
within 0.50 m of a walker centre (robot radius 0.25 + body radius 0.25); a new contact starts after
the distance has been above 0.70 m again.

ROBOT-INITIATED (the benchmark definition used in the revision): at the first tick of a contact,
the robot moves (|v| > 0.02 m/s) AND its own velocity closes the gap (v_robot . u > 0, with u the
unit vector from the robot to the walker). All other contacts are walker-initiated (the robot is at
rest, or moving away while the walker closes in).

ACTUATOR CHECK (only when run.csv has v_odom): every time the command drops from >= 0.3 m/s to
<= 0.02 m/s, the delay until the measured speed has fallen by 10 % (latency) and the mean
deceleration until it is below 0.02 m/s. The PSV is run with t_l = 0, a_b = inf; these numbers say
whether that assumption holds in Gazebo.
"""
from __future__ import annotations
import argparse
import csv
import glob
import gzip
import json
import math
import os
import re
from collections import defaultdict

import numpy as np

C_ON, C_OFF, V_REST = 0.50, 0.70, 0.02
ARMS = {  # (escape, shield) -> label
    ("on", "2"): "A  swept filter + escape (published setting)",
    ("off", "2"): "B  swept filter, no escape",
    ("off", "3"): "C  PSV, no escape",
    ("on", "3"): "D  PSV + escape (not part of E6)",
}


def parse_tag(tag):
    m = re.match(r"(?P<tier>[^_]+)__(?P<preset>.+?)__escape-(?P<esc>on|off)__peds-(?P<peds>[^_]+)"
                 r"(?:__shield-v(?P<sh>\d))?(?:__seed-(?P<seed>\d+))?$", tag)
    if not m:
        return None
    g = m.groupdict()
    return dict(tier=g["tier"], preset=g["preset"], escape=g["esc"], peds=g["peds"],
                shield=g["sh"] or "2", seed=int(g["seed"] or 0))


def fnum(s):
    try:
        return float(s)
    except (TypeError, ValueError):
        return float("nan")


def _open(path):
    return gzip.open(path, "rt") if path.endswith(".gz") else open(path)


def read_run_csv(path):
    with _open(path) as f:
        rows = list(csv.DictReader(f))
    cols = rows[0].keys() if rows else []
    out = {k: np.array([fnum(r.get(k)) for r in rows]) for k in
           ("t", "v_cmd", "x", "y", "yaw", "ped_min_m", "sim_abs", "v_odom", "ped_min_x", "ped_min_y")}
    out["has_vodom"] = "v_odom" in cols
    out["v3_stats"] = next((r.get("v3_stats") for r in reversed(rows) if r.get("v3_stats")), "")
    return out


def read_peds(path):
    if not os.path.exists(path):
        return None
    with open(path) as f:
        rd = csv.reader(f)
        head = next(rd)
        data = np.array([[fnum(v) for v in r] for r in rd if r])
    if data.size == 0:
        return None
    names = sorted({h[:-2] for h in head if h.endswith("_x")})
    idx = {h: i for i, h in enumerate(head)}
    t = data[:, idx["t"]]
    return t, {n: (data[:, idx[n + "_x"]], data[:, idx[n + "_y"]]) for n in names}


def ped_state(peds, t, px, py):
    """Position and velocity (finite difference over 0.2 s) of the walker nearest to (px, py) at t."""
    tt, P = peds
    i = int(np.clip(np.searchsorted(tt, t), 1, len(tt) - 1))
    j0 = int(np.clip(np.searchsorted(tt, t - 0.1), 0, len(tt) - 1))
    j1 = int(np.clip(np.searchsorted(tt, t + 0.1), 0, len(tt) - 1))
    best = None
    for n, (xs, ys) in P.items():
        d = math.hypot(xs[i] - px, ys[i] - py)
        if best is None or d < best[0]:
            best = (d, n)
    xs, ys = P[best[1]]
    dt = max(tt[j1] - tt[j0], 1e-3)
    return (xs[i], ys[i]), ((xs[j1] - xs[j0]) / dt, (ys[j1] - ys[j0]) / dt), best[1]


def contacts(run, peds):
    d = run["ped_min_m"]
    out, inside = [], False
    for k in range(len(d)):
        if not np.isfinite(d[k]):
            continue
        if not inside and d[k] < C_ON:
            inside = True
            x, y, yaw = run["x"][k], run["y"][k], run["yaw"][k]
            if run["has_vodom"] and np.isfinite(run["v_odom"][k]):
                v = run["v_odom"][k]
                vr = (v * math.cos(yaw), v * math.sin(yaw))
            else:  # finite difference of the logged pose
                k0 = max(k - 1, 0)
                dt = max(run["t"][k] - run["t"][k0], 1e-3)
                vr = ((x - run["x"][k0]) / dt, (y - run["y"][k0]) / dt)
            ts = run["sim_abs"][k]
            if peds is not None and np.isfinite(ts):
                (qx, qy), vp, who = ped_state(peds, ts, x, y)
            elif run["has_vodom"] and np.isfinite(run["ped_min_x"][k]):
                (qx, qy), vp, who = (run["ped_min_x"][k], run["ped_min_y"][k]), (float("nan"),) * 2, "?"
            else:
                out.append(dict(t=float(run["t"][k]), d=float(d[k]), robot_speed=math.hypot(*vr),
                                robot_closing=float("nan"), ped_closing=float("nan"),
                                robot_initiated=None, walker="?"))
                continue
            dist = max(math.hypot(qx - x, qy - y), 1e-6)
            u = ((qx - x) / dist, (qy - y) / dist)
            rc = vr[0] * u[0] + vr[1] * u[1]
            pc = -(vp[0] * u[0] + vp[1] * u[1])
            spd = math.hypot(*vr)
            out.append(dict(t=float(run["t"][k]), d=float(d[k]), robot_speed=spd, robot_closing=rc,
                            ped_closing=pc, robot_initiated=bool(spd > V_REST and rc > 0.0), walker=who))
        elif inside and d[k] > C_OFF:
            inside = False
    return out


def braking(run):
    if not run["has_vodom"]:
        return []
    t, vc, vo = run["t"], run["v_cmd"], run["v_odom"]
    ev = []
    for k in range(1, len(t)):
        if vc[k - 1] >= 0.3 and vc[k] <= V_REST and np.isfinite(vo[k]) and vo[k] > 0.25:
            v0, t0, lat, stop = vo[k], t[k], None, None
            for j in range(k, min(k + 40, len(t))):
                if vc[j] > V_REST + 1e-9:
                    break
                if lat is None and vo[j] < 0.9 * v0:
                    lat = t[j] - t0
                if vo[j] < V_REST:
                    stop = t[j] - t0
                    break
            if stop is not None and stop > 0:
                ev.append(dict(v0=float(v0), latency=float(lat if lat is not None else stop),
                               stop_time=float(stop), decel=float(v0 / stop)))
    return ev


def mcnemar(b, c):
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


def cp_upper(x, n, a=0.05):
    if n == 0:
        return float("nan")
    if x == 0:
        return 1 - (a / 2) ** (1 / n)
    lo, hi = x / n, 1.0
    for _ in range(60):
        m = (lo + hi) / 2
        s = sum(math.comb(n, i) * m ** i * (1 - m) ** (n - i) for i in range(x + 1))
        lo, hi = (m, hi) if s > a / 2 else (lo, m)
    return hi


def analyse(folder):
    runs = []
    for d in sorted(glob.glob(os.path.join(folder, "*__*"))):
        tag = os.path.basename(d)
        meta = parse_tag(tag)
        res = os.path.join(d, "result.json")
        if meta is None or not os.path.exists(res):
            continue
        r = json.load(open(res))
        rc = next((os.path.join(d, n) for n in ("run.csv", "run.csv.gz") if os.path.exists(os.path.join(d, n))), None)
        run = read_run_csv(rc) if rc else None   # run.csv.gz: the packed results in the repository
        peds = read_peds(os.path.join(d, "peds.csv"))
        cs = contacts(run, peds) if run is not None else []
        br = braking(run) if run is not None else []
        g = (r.get("goals") or [{}])[0]
        runs.append(dict(tag=tag, **meta, outcome=r.get("outcome"), reached=int(r.get("outcome") == "reached"),
                         seconds=g.get("seconds"), min_dist=(r.get("pedestrians") or {}).get("min_distance_m"),
                         published_contacts=(r.get("pedestrians") or {}).get("contacts"),
                         escapes=r.get("escapes"), contacts=cs, braking=br,
                         v3_stats=run["v3_stats"] if run is not None else ""))
    return runs


V3_KEYS = ("nominal", "pullover", "intervene", "backup", "evade", "hold", "assist", "warn", "steps", "recover")


def summarise(runs, title):
    lines = [f"## {title}", "",
             "| Arm | Driver | Runs | Reached | Contacts | Robot-initiated | Walker-initiated | "
             "Runs with robot-init. | Max robot speed at contact (m/s) | Min dist (m) |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    cells = defaultdict(list)
    for r in runs:
        cells[(r["escape"], r["shield"], r["preset"])].append(r)
    js = {}
    for key in sorted(cells):
        rs = cells[key]
        cs = [c for r in rs for c in r["contacts"]]
        ri = [c for c in cs if c["robot_initiated"]]
        wi = [c for c in cs if c["robot_initiated"] is False]
        mx = max([c["robot_speed"] for c in ri], default=0.0)
        md = min([r["min_dist"] for r in rs if r["min_dist"] is not None], default=float("nan"))
        arm = ARMS.get(key[:2], f"escape-{key[0]} shield-v{key[1]}")
        lines.append(f"| {arm} | {key[2]} | {len(rs)} | {sum(r['reached'] for r in rs)} | {len(cs)} | {len(ri)} | "
                     f"{len(wi)} | {sum(any(c['robot_initiated'] for c in r['contacts']) for r in rs)} | "
                     f"{mx:.2f} | {md:.2f} |")
        js["|".join(key)] = dict(arm=arm, driver=key[2], runs=len(rs), reached=sum(r["reached"] for r in rs),
                                 contacts=len(cs), robot_initiated=len(ri), walker_initiated=len(wi),
                                 cp95_upper_robot_init_per_contact=cp_upper(len(ri), len(cs)),
                                 seeds=sorted(r["seed"] for r in rs))
    lines.append("")
    # paired goal comparison, same driver and seed
    by = {(r["escape"], r["shield"], r["preset"], r["seed"]): r for r in runs}
    pairs = [(("on", "2"), ("off", "3")), (("off", "2"), ("off", "3")), (("on", "2"), ("off", "2"))]
    for a, b in pairs:
        for p in sorted({r["preset"] for r in runs}):
            seeds = sorted({s for (e, sh, pp, s) in by if pp == p and (e, sh) == a} &
                           {s for (e, sh, pp, s) in by if pp == p and (e, sh) == b})
            if not seeds:
                continue
            ra = [by[a + (p, s)]["reached"] for s in seeds]
            rb = [by[b + (p, s)]["reached"] for s in seeds]
            bb = sum(x and not y for x, y in zip(ra, rb)); cc = sum(y and not x for x, y in zip(ra, rb))
            ia = sum(sum(c["robot_initiated"] is True for c in by[a + (p, s)]["contacts"]) for s in seeds)
            ib = sum(sum(c["robot_initiated"] is True for c in by[b + (p, s)]["contacts"]) for s in seeds)
            lines.append(f"- {p}: {ARMS[a].split()[0]} vs {ARMS[b].split()[0]} on {len(seeds)} paired seeds: "
                         f"reached {sum(ra)} vs {sum(rb)} (only-{ARMS[a].split()[0]} {bb}, "
                         f"only-{ARMS[b].split()[0]} {cc}, exact McNemar p = {mcnemar(bb, cc):.3g}); "
                         f"robot-initiated contacts {ia} vs {ib}")
    lines.append("")
    # v3 mode mix
    v3 = [r for r in runs if r["shield"] == "3" and r["v3_stats"]]
    if v3:
        tot = defaultdict(float)
        for r in v3:
            for k, v in zip(V3_KEYS, r["v3_stats"].split(";")):
                tot[k] += fnum(v)
        st = max(tot["steps"], 1)
        lines.append("PSV modes (share of control steps, all PSV runs): " +
                     ", ".join(f"{k} {100 * tot[k] / st:.1f} %" for k in V3_KEYS if k != "steps"))
        lines.append("")
    br = [e for r in runs for e in r["braking"]]
    if br:
        lat = np.array([e["latency"] for e in br]); dec = np.array([e["decel"] for e in br])
        lines.append(f"Actuator (from {len(br)} stop commands): latency median {np.median(lat):.2f} s "
                     f"(p90 {np.percentile(lat, 90):.2f}), mean deceleration to rest median {np.median(dec):.2f} "
                     f"m/s^2 (p10 {np.percentile(dec, 10):.2f}). The filter assumed t_l = 0, a_b = inf.")
        lines.append("")
        js["_actuator"] = dict(n=len(br), latency_median=float(np.median(lat)),
                               latency_p90=float(np.percentile(lat, 90)),
                               decel_median=float(np.median(dec)), decel_p10=float(np.percentile(dec, 10)))
    ri_list = [dict(tag=r["tag"], **c) for r in runs for c in r["contacts"] if c["robot_initiated"]]
    if ri_list:
        lines.append("Robot-initiated contacts (tag, sim time s, distance m, robot speed, robot closing, walker closing):")
        for c in ri_list:
            lines.append(f"- {c['tag']}  t={c['t']:.1f}  d={c['d']:.2f}  v={c['robot_speed']:.2f}  "
                         f"rc={c['robot_closing']:.2f}  pc={c['ped_closing']:.2f}")
        lines.append("")
    return lines, js, ri_list


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--reference", default="", help="an older campaign folder to summarise the same way")
    ap.add_argument("--peds", default="crowd45"); ap.add_argument("--tier", default="walled")
    a = ap.parse_args()
    keep = lambda r: r["peds"] == a.peds and r["tier"] == a.tier
    runs = [r for r in analyse(a.folder) if keep(r)]
    md = ["# E6: Gazebo check of the passive-safety veto (PSV)", "",
          f"Folder `{os.path.abspath(a.folder)}`, tier {a.tier}, walkers {a.peds}. Contact: centre distance "
          f"< {C_ON} m. Robot-initiated: robot speed > {V_REST} m/s and its velocity closes the gap.", ""]
    lines, js, ri = summarise(runs, f"This campaign ({len(runs)} runs)")
    md += lines
    out = dict(campaign=js, robot_initiated=ri)
    if a.reference:
        ref = [r for r in analyse(a.reference) if keep(r)]
        l2, j2, r2 = summarise(ref, f"Reference: {a.reference} ({len(ref)} runs)")
        md += l2
        out["reference"] = j2
    with open(os.path.join(a.folder, "E6_summary.md"), "w") as f:
        f.write("\n".join(md) + "\n")
    with open(os.path.join(a.folder, "E6_summary.json"), "w") as f:
        json.dump(out, f, indent=1, default=float)
    print("\n".join(md))


if __name__ == "__main__":
    raise SystemExit(main())
