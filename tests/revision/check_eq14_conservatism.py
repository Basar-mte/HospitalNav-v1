import sys, math, numpy as np
sys.path.insert(0, '.')
from navstack import swept_filter as S
rng = np.random.default_rng(0)
L, R0 = S.WHEELBASE, S.ROBOT_RADIUS
def exact(px, py, clear, delta, smax=20.0, n=40001):
    # brute force: robot centre moves along the arc; first arc length where |c(s)-x| <= clear
    s = np.linspace(0, smax, n)
    if abs(delta) < 1e-3:
        cx, cy = s, 0*s
    else:
        rt = L/math.tan(delta); th = s/rt
        cx, cy = rt*np.sin(th), rt*(1-np.cos(th))
    d = np.hypot(cx-px, cy-py)
    hit = np.nonzero(d <= clear)[0]
    return s[hit[0]] if len(hit) else math.inf
res = []
for delta in [0.0, 0.1, 0.2, 0.3, 0.4, 0.5236]:
    worst = 0; worst_rel=0; nonc = 0; cnt = 0
    for _ in range(400):
        px, py = rng.uniform(-0.5, 3.0), rng.uniform(-2.0, 2.0)
        if math.hypot(px, py) < 0.6: continue
        for rad in (0.0, 0.25):
            clear = R0 + rad + (S.MARGIN_LAT_PED if rad > 0 else S.MARGIN_LAT)
            if math.hypot(px,py) <= clear + 0.02: continue
            a = S._free_arc(np.array([[px, py]]), np.array([rad]), delta)
            # code's inband points with theta in [0,2pi): compare only first-revolution contacts
            e = exact(px, py, clear, delta, smax=min(20.0, 2*math.pi*abs(L/math.tan(delta))) if abs(delta)>1e-3 else 20.0)
            if math.isinf(a) and math.isinf(e): continue
            cnt += 1
            if math.isinf(e): continue
            if math.isinf(a): nonc += 1; worst = max(worst, 99); continue
            err = a - e     # >0: code claims more free distance than exists (NON-conservative)
            if err > 1e-3: nonc += 1
            worst = max(worst, err)
    res.append((delta, cnt, nonc, worst))
for r in res: print("delta=%.3f rad  cases=%d  non-conservative=%d  worst overshoot=%.3f m" % r)
