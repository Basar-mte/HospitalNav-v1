"""Summary of the E1/E3/E4a revision campaign (results/revision/E1E3/*.json).

Per (driver, filter, non-yield fraction, actuation, mode), pooled over seeds:
SR, contact %, contact-at-rest %, robot-initiated contacts (|v_end| > 0.02 m/s and closing speed > 0
toward the nearest person), CVR_STAT, timeouts, and mean HOLD steps per episode (v3 only).
Then exact McNemar tests (paired episodes) of v3 variants against v2 at 100 % non-yield (H9).

usage: python ablations/revision/analyze_e1e3.py [results_dir]
"""
import collections, glob, json, os, sys
from math import comb

import numpy as np

D = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "..", "results", "revision", "E1E3")


def mcnemar(b10, b01):
    n = b10 + b01
    if n == 0:
        return 1.0
    m = min(b10, b01)
    return min(1.0, 2 * sum(comb(n, i) for i in range(m + 1)) / 2 ** n)


G = collections.defaultdict(list)
for f in glob.glob(os.path.join(D, "*.json")):
    parts = os.path.basename(f)[:-5].split("__")
    if len(parts) < 4:
        continue
    drv, flt, ny, act = parts[:4]
    mode = "geo" if len(parts) > 4 else "cult"
    G[(drv.rsplit("_s", 1)[0], flt, ny[2:], act[3:], mode)].append(json.load(open(f))["records"])

print("driver    filter ny   act      mode |     n    SR  cont  rest  toward  CVR_STAT  timeout  hold/ep")
for k in sorted(G):
    r = [x for run in G[k] for x in run]
    n = len(r)
    c = [x for x in r if x["end"] == "collision"]
    tow = sum(1 for x in c if abs(x["v_end"]) > 0.02 and (x.get("closing") or 0) > 0)
    rest = sum(1 for x in c if abs(x["v_end"]) <= 0.02)
    st = [x["cvr"] for x in r if x["task_id"] == "STAT_medicine"]
    hold = np.mean([(x.get("fstats") or {}).get("hold", 0) for x in r])
    print(f"{k[0]:9s} {k[1]:6s} {k[2]:4s} {k[3]:8s} {k[4]:4s} | {n:5d} {100*np.mean([x['success'] for x in r]):5.1f} "
          f"{100*len(c)/n:5.1f} {100*rest/n:5.1f} {tow:6d} {np.mean(st) if st else float('nan'):9.3f} "
          f"{100*np.mean([x['end'] == 'timeout' for x in r]):7.1f} {hold:8.1f}")

print("\nH9: exact McNemar, paired episodes, 100 % non-yield, against v2")
for drv in ("sac_cars", "residual"):
    for v3 in ("v3", "v3ah2", "v3ah2rec", "v3ah2stop", "v3ah2nobuf"):
        res = {}
        for key, fn in (("contact", lambda x: x["end"] == "collision"), ("success", lambda x: x["success"])):
            b10 = b01 = 0
            for s in range(3):
                fa = os.path.join(D, f"{drv}_s{s}__{v3}__ny1__act0-inf.json")
                fb = os.path.join(D, f"{drv}_s{s}__v2__ny1__act0-inf.json")
                if not (os.path.exists(fa) and os.path.exists(fb)):
                    continue
                for x, y in zip(json.load(open(fa))["records"], json.load(open(fb))["records"]):
                    b10 += fn(x) and not fn(y)
                    b01 += fn(y) and not fn(x)
            res[key] = (b10, b01, mcnemar(b10, b01))
        print(f"  {drv:9s} {v3:6s} contacts only-{v3} {res['contact'][0]} vs only-v2 {res['contact'][1]} "
              f"(p={res['contact'][2]:.2g}); success only-{v3} {res['success'][0]} vs only-v2 {res['success'][1]} "
              f"(p={res['success'][2]:.2g})")
