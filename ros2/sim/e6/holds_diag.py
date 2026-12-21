import csv, glob, os, sys, statistics as st
for root in sys.argv[1:]:
    print("==", root)
    for d in sorted(glob.glob(os.path.join(root, "*shield-v3*"))):
        rows = list(csv.DictReader(open(os.path.join(d, "run.csv"))))
        rows = [r for r in rows if r["v3_stats"]]
        hold = [int(r["v3_stats"].split(";")[5]) for r in rows]
        # longest stretch in which hold increments every step
        best = (0, 0, 0); s = 0
        for i in range(1, len(rows)):
            if hold[i] > hold[i-1]:
                if i - s > best[0]: best = (i - s, s, i)
            else: s = i
        n, a, b = best
        seg = rows[a:b+1]
        pm = [float(r["ped_min_m"]) for r in seg if r["ped_min_m"] not in ("nan", "")]
        r0 = seg[0] if seg else rows[-1]
        print(f"{os.path.basename(d)[8:22]:14s} s{d[-2:]}  hold_frac {hold[-1]/len(rows):.2f}  longest hold {n/10:5.1f}s from t={float(r0['t']):5.1f} at ({float(r0['x']):.1f},{float(r0['y']):.1f})  ped_min med {st.median(pm) if pm else float('nan'):.2f} min {min(pm) if pm else float('nan'):.2f}  goal_d {float(rows[-1]['goal_dist']):.1f}")
