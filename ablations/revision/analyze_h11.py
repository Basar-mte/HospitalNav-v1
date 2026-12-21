"""H11 (method change M-4, progress search): v3ah2recprog against v3ah2rec on paired episodes.

Per setting and driver (pooled over seeds 0-2): success, contacts, robot-initiated contacts (as in
analyze_e1e3.py: |v_end| > 0.02 m/s and closing > 0), hold steps per episode, progress manoeuvres per
episode, and exact McNemar tests on success. Verdict against the criteria frozen in REVISION_LOG (H11).

usage: python ablations/revision/analyze_h11.py [results_dir]
"""
import json, os, sys
from math import comb

import numpy as np


def mcnemar(b10, b01):
    """Exact two-sided McNemar test (as in analyze_e1e3.py)."""
    n = b10 + b01
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(comb(n, i) for i in range(min(b10, b01) + 1)) / 2 ** n)

D = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "..", "results", "revision", "E1E3")
SETTINGS = [("ny1", "act0-inf", "non-yield 100 %", True), ("ny0", "act0.2-1", "slow braking (0.2, 1)", True),
            ("ny0", "act0.3-0.5", "slow braking (0.3, 0.5)", True), ("ny0", "act0-inf", "nominal", False)]


def recs(drv, s, flt, ny, act):
    f = os.path.join(D, f"{drv}_s{s}__{flt}__{ny}__{act}.json")
    return json.load(open(f))["records"] if os.path.exists(f) else None


def toward(r):
    return sum(1 for x in r if x["end"] == "collision" and abs(x["v_end"]) > 0.02 and (x.get("closing") or 0) > 0)


verdict_a, gains, nominal_drop = True, [], []
print(f"{'setting':25s} {'driver':9s} |  n   SR base  SR prog  diff  McNemar(only-prog/only-base, p) | contacts base/prog | "
      f"robot-init base/prog | hold/ep base/prog | progress/ep")
for ny, act, label, stressed in SETTINGS:
    pool = dict(b=[], p=[])
    for drv in ("sac_cars", "residual"):
        B, P = [], []
        for s in range(3):
            b, p = recs(drv, s, "v3ah2rec", ny, act), recs(drv, s, "v3ah2recprog", ny, act)
            if b is None or p is None:
                continue
            B += b; P += p
        if not P:
            print(f"{label:25s} {drv:9s} | missing"); continue
        pool["b"] += B; pool["p"] += P
        b10 = sum(1 for x, y in zip(P, B) if x["success"] and not y["success"])
        b01 = sum(1 for x, y in zip(P, B) if y["success"] and not x["success"])
        sb, sp = 100 * np.mean([x["success"] for x in B]), 100 * np.mean([x["success"] for x in P])
        tb, tp = toward(B), toward(P)
        verdict_a &= tp == 0
        print(f"{label:25s} {drv:9s} | {len(P):4d} {sb:7.1f} {sp:8.1f} {sp - sb:+5.1f}  {b10:4d}/{b01:<4d} p={mcnemar(b10, b01):.2g}"
              f" | {sum(x['end'] == 'collision' for x in B):5d}/{sum(x['end'] == 'collision' for x in P):<5d}"
              f" | {tb:3d}/{tp:<3d} | {np.mean([x['fstats']['hold'] for x in B]):6.1f}/{np.mean([x['fstats']['hold'] for x in P]):<6.1f}"
              f" | {np.mean([x['fstats'].get('progress', 0) for x in P]):.2f}")
        if stressed:
            gains.append((label, drv, sp - sb, mcnemar(b10, b01)))
        else:
            nominal_drop.append((drv, sb - sp))
    B, P = pool["b"], pool["p"]
    if P:
        b10 = sum(1 for x, y in zip(P, B) if x["success"] and not y["success"])
        b01 = sum(1 for x, y in zip(P, B) if y["success"] and not x["success"])
        d = 100 * (np.mean([x["success"] for x in P]) - np.mean([x["success"] for x in B]))
        print(f"{label:25s} {'POOLED':9s} | {len(P):4d} diff {d:+.1f} points, McNemar {b10}/{b01} p={mcnemar(b10, b01):.2g}")
        if stressed:
            gains.append((label, "pooled", d, mcnemar(b10, b01)))

ok_b = any(g >= 3 and p < 0.05 for _, drv, g, p in gains if drv == "pooled")
ok_c = all(dr <= 1 for _, dr in nominal_drop)
print(f"\nH11 (a) zero robot-initiated contacts: {verdict_a}")
print(f"H11 (b) a stressed setting gains >= 3 points pooled with p < 0.05: {ok_b}")
print(f"H11 (c) nominal success not lower by > 1 point per driver: {ok_c}  {nominal_drop}")
print("H11:", "SUPPORTED -> run Gazebo (run_E6_progress.sh)" if verdict_a and ok_b and ok_c else "REFUTED -> drop M-4")
