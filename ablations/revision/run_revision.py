"""Revision campaign (evaluation-only, protocol seeds 1000+k, 500 episodes per run).

E3  graded non-yielding crowd  NOYIELD_FRAC in {0, 0.25, 0.5, 1}       (benchmark actuation)
E1  braking / latency          (ACT_TL, ACT_AB) in {(0.1,2), (0.2,1), (0.3,0.5)}, yielding crowd
E8  CBF baseline               included as a filter in E1 and E3
E4a price invariance           SAC-CARS with the geometric planner (kappa = 0), v3, frac {0, 1}
Drivers: SAC-CARS (fixed_equal) seeds 0-2, Residual seeds 0-2. Filters: none, v2, v3, cbf.
Outputs: results/revision/E1E3/<tag>.json. Re-running skips finished runs.
    python ablations/revision/run_revision.py [n_parallel]
"""
from __future__ import annotations
import os, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUNS = ROOT.parent / "runs_v5"
OUT = ROOT / "results" / "revision" / "E1E3"
OUT.mkdir(parents=True, exist_ok=True)
PY = sys.executable
BELOW_NORMAL = 0x00004000 if os.name == "nt" else 0
DRIVERS = [(f"sac_cars_s{s}", RUNS / "tier2" / f"fixed_equal_s{s}", None) for s in range(3)] + \
          [(f"residual_s{s}", RUNS / "tier2_residual" / f"residual_sf_s{s}", "residual_sf") for s in range(3)]
FILTERS = ["none", "v2", "v3", "cbf", "v3ah2", "v3ah2rec"]   # v3ah2rec: final method (a_h 2 + static recovery)   # v3ah2: v3 with a_h = 2 m/s^2 (ODD-consistent re-run)


def run_dir(d):
    return sorted(p for p in d.iterdir() if p.is_dir())[-1]


def jobs():
    if os.environ.get("REV_ONLY") == "psvfix":                              # re-run of every PSV result after the direction-change fix
        for frac in ("0", "0.25", "0.5", "1"):
            for name, d, agent in DRIVERS:
                for f in ("v3ah2", "v3ah2rec"):
                    yield name, d, agent, f, frac, ("0", "inf"), "cult"
        for tl, ab in (("0.1", "2"), ("0.2", "1"), ("0.3", "0.5")):
            for name, d, agent in DRIVERS:
                for f in ("v3ah2", "v3ah2rec"):
                    yield name, d, agent, f, "0", (tl, ab), "cult"
        for frac in ("0", "1"):
            for name, d, agent in DRIVERS:
                for f in ("v3ah2stop", "v3ah2nobuf"):
                    yield name, d, agent, f, frac, ("0", "inf"), "cult"
        for frac in ("0", "1"):
            for name, d, agent in DRIVERS[:3]:
                for f in ("v3ah2", "v3ah2rec"):
                    yield name, d, agent, f, frac, ("0", "inf"), "geo"
        return
    if os.environ.get("REV_ONLY") == "ahsweep":                             # E12: a_h sweep of the final PSV
        for ah in ("0", "0.5", "1"):                                        # (a_h = 2 exists as v3ah2rec)
            for frac in ("0", "1"):
                for name, d, agent in DRIVERS:
                    yield name, d, agent, f"v3ah{ah}rec", frac, ("0", "inf"), "cult"
        return
    if os.environ.get("REV_ONLY") == "fresh":                               # E11: final PSV on fresh seeds (5000+)
        for frac, act in (("0", ("0", "inf")), ("1", ("0", "inf")), ("0", ("0.3", "0.5"))):
            for name, d, agent in DRIVERS:
                yield name, d, agent, "v3ah2rec", frac, act, "cult"
        return
    if os.environ.get("REV_ONLY") == "prog":                                # H11: progress search (M-4)
        for frac, act in (("1", ("0", "inf")), ("0", ("0.2", "1")), ("0", ("0.3", "0.5")), ("0", ("0", "inf"))):
            for name, d, agent in DRIVERS:
                yield name, d, agent, "v3ah2recprog", frac, act, "cult"
        return
    for frac in ("0", "0.25", "0.5", "1"):                                  # E3 (+ nominal)
        for name, d, agent in DRIVERS:
            for f in FILTERS:
                yield name, d, agent, f, frac, ("0", "inf"), "cult"
    for tl, ab in (("0.1", "2"), ("0.2", "1"), ("0.3", "0.5")):            # E1
        for name, d, agent in DRIVERS:
            for f in FILTERS:
                yield name, d, agent, f, "0", (tl, ab), "cult"
    for frac in ("0", "1"):                                                 # E9: v3 component ablation
        for name, d, agent in DRIVERS:
            for f in ("v3ah2stop", "v3ah2nobuf"):
                yield name, d, agent, f, frac, ("0", "inf"), "cult"
    for frac in ("0", "1"):                                                 # E4a
        for name, d, agent in DRIVERS[:3]:
            for f in ("v3", "v3ah2", "v3ah2rec"):
                yield name, d, agent, f, frac, ("0", "inf"), "geo"


def cmd_env(name, d, agent, f, frac, act, mode):
    fresh = os.environ.get("REV_ONLY") == "fresh"
    tag = f"{name}__{f}__ny{frac}__act{act[0]}-{act[1]}" + ("__geo" if mode == "geo" else "") + ("__seeds5000" if fresh else "")
    out = (OUT.parent / "E11_fresh" if fresh else OUT.parent / "E12_ahsweep" if os.environ.get("REV_ONLY") == "ahsweep" else OUT) / f"{tag}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    args = ["evaluation/eval_planner.py", "--run_dir", str(run_dir(d)), "--mode", mode, "--ratio", "3",
            "--dist", "geo", "--config", "configs/tier2_walled_ward.yaml", "--n_eps", "500", "--out", str(out)] \
        + (["--seed_base", "5000"] if fresh else [])
    if f == "v2":
        args.append("--shield_v2")
    elif f in ("v3", "cbf") or f.startswith("v3ah"):
        args += ["--filter", "v3" if f.startswith("v3") else f]
    cmd = [PY, "training/patches.py"] + args if agent else [PY] + args
    env = {**os.environ, "OMP_NUM_THREADS": "1", "MKL_NUM_THREADS": "1", "PYTHONUTF8": "1",
           "PILOT_NORM_REWARD": "0", "NOYIELD_FRAC": frac}
    for k in ("UNC_PED_NOYIELD", "ACT_TL", "ACT_AB", "ACT_AACC", "PILOT_AGENT", "V3_AH", "V3_BUFREC", "V3_EVADE", "V3_RECOVER", "V3_PROGRESS"):
        env.pop(k, None)
    if act != ("0", "inf"):
        env["ACT_TL"], env["ACT_AB"] = act
    if agent:
        env["PILOT_AGENT"] = agent
    if f.startswith("v3ah2"):
        env["V3_AH"] = "2"
    elif f.startswith("v3ah") and f.endswith("rec"):                        # E12: v3ah{0,0.5,1}rec
        env["V3_AH"] = f[4:-3]
        env["V3_RECOVER"] = "1"
    if f == "v3ah2recprog":       # H11: final method + progress search
        env["V3_PROGRESS"] = "1"
    if f in ("v3ah2rec", "v3ah2stop", "v3ah2nobuf", "v3ah2recprog"):   # final method and its E9 ablations
        env["V3_RECOVER"] = "1"
    if f == "v3ah2stop":          # E9: fallback off (no pull-over, no evasion): stop-only v3
        env["V3_EVADE"] = "0"
    if f == "v3ah2nobuf":         # E9: buffer recovery off
        env["V3_BUFREC"] = "0"
    return tag, out, cmd, env


def main():
    npar = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    queue = [cmd_env(*j) for j in jobs()]
    queue = [q for q in queue if not q[1].exists()]
    log = open(OUT / "campaign.log", "a", encoding="utf-8")
    log.write(f"{time.strftime('%F %T')} start: {len(queue)} jobs, {npar} parallel\n"); log.flush()
    live = []
    while queue or live:
        live = [(p, t) for p, t in live if p.poll() is None]
        while queue and len(live) < npar:
            tag, out, cmd, env = queue.pop(0)
            fh = open(OUT / f"{tag}.log", "w", encoding="utf-8")
            live.append((subprocess.Popen(cmd, cwd=str(ROOT), env=env, stdout=fh, stderr=subprocess.STDOUT,
                                          creationflags=BELOW_NORMAL), tag))
            log.write(f"{time.strftime('%F %T')} launched {tag}\n"); log.flush()
        time.sleep(5)
    log.write(f"{time.strftime('%F %T')} done\n"); log.close()
    print("revision campaign done")


if __name__ == "__main__":
    main()
