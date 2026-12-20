"""E5: kappa sweep for Eq. (9) (evaluation-only, no filter, 500 paired episodes per run).
    python ablations/revision/run_e5.py [n_parallel]"""
import os, subprocess, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; RUNS = ROOT.parent / "runs_v5"
OUT = ROOT / "results" / "revision" / "E5_kappa"; OUT.mkdir(parents=True, exist_ok=True)
DRIVERS = [("blind", "tier2/vanilla_s{}"), ("nav", "tier2/nav_heavy_s{}"),
           ("cars", "tier2/fixed_equal_s{}"), ("safe", "tier2_safe/safe_heavy_s{}")]
jobs = []
for k in ("0.5", "1", "1.5", "2"):
    for name, pat in DRIVERS:
        for s in range(3):
            d = RUNS / pat.format(s); rd = sorted(p for p in d.iterdir() if p.is_dir())[-1]
            out = OUT / f"{name}_s{s}__k{k}.json"
            if not out.exists():
                jobs.append((out, [sys.executable, "evaluation/eval_planner.py", "--run_dir", str(rd), "--mode", "cult",
                                   "--ratio", k, "--dist", "geo", "--config", "configs/tier2_walled_ward.yaml",
                                   "--n_eps", "500", "--out", str(out)]))
env = {**os.environ, "OMP_NUM_THREADS": "1", "PYTHONUTF8": "1", "PILOT_NORM_REWARD": "0"}
for v in ("UNC_PED_NOYIELD", "NOYIELD_FRAC", "ACT_TL", "ACT_AB", "PILOT_AGENT"): env.pop(v, None)
npar = int(sys.argv[1]) if len(sys.argv) > 1 else 4; live = []
while jobs or live:
    live = [p for p in live if p.poll() is None]
    while jobs and len(live) < npar:
        out, cmd = jobs.pop(0)
        live.append(subprocess.Popen(cmd, cwd=str(ROOT), env=env, stdout=open(str(out)[:-5] + ".log", "w"),
                                     stderr=subprocess.STDOUT, creationflags=0x00004000 if os.name == "nt" else 0))
    time.sleep(5)
print("E5 done")
