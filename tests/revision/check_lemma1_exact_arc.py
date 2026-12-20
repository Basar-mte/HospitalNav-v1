import math, numpy as np
L=0.20; rng=np.random.default_rng(1)
def exact_closed(px,py,c,delta):
    """Lemma 1: arc length travelled by the reference point (start at origin, heading +x)
    until its distance to point (px,py) first drops to c. inf if never."""
    if math.hypot(px,py) <= c: return 0.0
    if abs(delta)<1e-9:
        if abs(py)>=c or px<=0: return math.inf
        return px-math.sqrt(c*c-py*py)
    Rs=L/math.tan(delta); R=abs(Rs); sg=1.0 if Rs>0 else -1.0
    rp=math.hypot(px,py-Rs)
    if rp + R <= c: return 0.0                       # whole circle within c (handled by first line too)
    if abs(rp-R) >= c: return math.inf               # never inside the band
    gam=(R*R+rp*rp-c*c)/(2*R*rp); a=math.acos(max(-1,min(1,gam)))
    phi0=math.atan2(-Rs,0.0)                         # polar angle of start point about the centre
    phix=math.atan2(py-Rs,px)
    d=(sg*(phix-phi0))%(2*math.pi)                   # angle to travel (in the driving sense) to face the point
    th=d-a
    if th<0: th=0.0                                  # cannot happen when start is clear, kept for safety
    return R*th
def brute(px,py,c,delta,n=400001):
    if abs(delta)<1e-9: s=np.linspace(0,30,n); cx,cy=s,0*s
    else:
        Rs=L/math.tan(delta); smax=2*math.pi*abs(Rs); s=np.linspace(0,smax,n); th=s/Rs
        cx,cy=Rs*np.sin(th),Rs*(1-np.cos(th))
    h=np.nonzero(np.hypot(cx-px,cy-py)<=c)[0]
    return s[h[0]] if len(h) else math.inf
worst=0; bad=0; n=0
for delta in [0.0,0.05,0.1,0.2,0.3,0.4,-0.3,0.5236,-0.5236]:
    for _ in range(300):
        px,py=rng.uniform(-1,3),rng.uniform(-2,2); c=rng.choice([0.28,0.65])
        if math.hypot(px,py)<=c+0.02: continue
        e,b=exact_closed(px,py,c,delta),brute(px,py,c,delta)
        n+=1
        if math.isinf(e)!=math.isinf(b): bad+=1; continue
        if not math.isinf(e): worst=max(worst,abs(e-b))
print(f"cases={n} inf-mismatch={bad} worst |closed-brute|={worst:.5f} m")
