#!/usr/bin/env python3
"""Checks the smoke run and fixes the v3 actuator bounds for the whole campaign.

    python3 analysis/choose_v3_params.py SMOKE_RUN_DIR OUT_FILE DEFAULT_TL DEFAULT_AB

Exit 1 if the smoke run is unusable (no result, or run.csv without the E6 columns), with the
reason printed. Otherwise writes OUT_FILE with two lines, V3_TL=... and V3_AB=..., where:
  V3_TL = max(DEFAULT_TL, measured p90 latency rounded up to 0.1 s)
  V3_AB = DEFAULT_AB (0 = instantaneous) unless the measured deceleration (p10) is below
          10 m/s^2, then that p10 rounded down to 0.5 m/s^2 (a conservative braking bound).
Needs at least 3 stop events; with fewer, the defaults are kept and this is printed.
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analyze_e6 import read_run_csv, braking  # noqa: E402

import numpy as np  # noqa: E402


def main():
    run_dir, out, tl, ab = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
    res, csvp = os.path.join(run_dir, "result.json"), os.path.join(run_dir, "run.csv")
    if not os.path.exists(res) or not os.path.exists(csvp):
        print(f"SMOKE FAILED: no result.json/run.csv in {run_dir} (see its run.log)")
        return 1
    run = read_run_csv(csvp)
    if not run["has_vodom"] or not np.isfinite(run["v_odom"]).any():
        print("SMOKE FAILED: run.csv has no measured speed (v_odom) - the E6 logger was not used; "
              "rebuild the workspace (colcon build) and source ws/install/setup.bash")
        return 1
    if not run["v3_stats"]:
        print("SMOKE FAILED: no /v3_stats in run.csv - filter v3 did not run (shield_version:=3 not applied?)")
        return 1
    r = json.load(open(res))
    st = dict(zip(("nominal", "pullover", "intervene", "backup", "evade", "hold", "assist", "warn", "steps",
                   "recover"), (float(v) for v in run["v3_stats"].split(";"))))
    print(f"smoke run: outcome {r.get('outcome')}, contacts {(r.get('pedestrians') or {}).get('contacts')}, "
          f"v3 steps {st['steps']:.0f} (nominal {st['nominal']:.0f}, intervene {st['intervene']:.0f}, "
          f"hold {st['hold']:.0f})")
    ev = braking(run)
    msg = f"{len(ev)} stop events"
    if len(ev) >= 3:
        lat = float(np.percentile([e["latency"] for e in ev], 90))
        dec = float(np.percentile([e["decel"] for e in ev], 10))
        msg += f": latency p90 {lat:.2f} s, deceleration p10 {dec:.2f} m/s^2"
        tl = max(tl, math.ceil(lat * 10 - 1e-9) / 10)
        if dec < 10.0:
            ab = max(0.5, math.floor(dec * 2) / 2)
    else:
        msg += " (fewer than 3: defaults kept; the campaign analysis measures them again)"
    print(msg)
    with open(out, "w") as f:
        f.write(f"V3_TL={tl}\nV3_AB={ab}\n# {msg}\n")
    print(f"v3 actuator bounds for the campaign: t_l = {tl} s, a_b = {'inf' if ab == 0 else ab} m/s^2")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
