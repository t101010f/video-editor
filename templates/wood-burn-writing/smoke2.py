import cv2, numpy as np
FPS = 3554/63.2729
def _sprite(seed):
    r = np.random.default_rng(seed); n = np.zeros((64, 128), np.float32)
    for s, a in ((32, .45), (16, .3), (8, .25)):
        g = r.random((64//s+3, 128//s+3)).astype(np.float32)
        n += a*cv2.resize(g, (g.shape[1]*s, g.shape[0]*s), interpolation=cv2.INTER_CUBIC)[:64, :128]
    yv, xv = np.mgrid[-1:1:64j, -1:1:128j]
    return np.clip((n-.3)*2.0, 0, 1)*np.exp(-(xv**2*1.5 + yv**2*3.0)*2.0)
SPR = [_sprite(i) for i in range(10)]
FLOW = np.array([1.0, 0.5]); FLOW /= np.linalg.norm(FLOW)       # real smoke drifts right and a little down
def make_parts(events, rng):
    """events: list of (frame, x, y, kind) kind='start' or 'cont'"""
    P = []
    for b, x, y, kind in events:
        n = rng.poisson(24) if kind == 'start' else rng.poisson(2.6)
        for _ in range(n):
            sp = rng.uniform(110, 220) if kind == 'start' else rng.uniform(60, 140)
            ang = np.arctan2(FLOW[1], FLOW[0]) + rng.normal(0, .22)
            v = np.array([np.cos(ang), np.sin(ang)])*sp/FPS + np.array([0, -rng.uniform(0, 12)])/FPS
            P.append(dict(b=b + (rng.integers(0, 30) if kind == 'start' else 0), life=(rng.uniform(1.4, 2.6) if kind == 'start' else rng.uniform(1.0, 1.9))*FPS,
                          p=np.array([x, y]) + rng.normal(0, 2, 2), v=v, s0=rng.uniform(5, 9), s1=rng.uniform(40, 80),
                          a=rng.uniform(.55, .8) if kind == 'start' else rng.uniform(.35, .55), spr=rng.integers(0, 10),
                          asp=rng.uniform(.3, .5), ang=np.degrees(ang), sw=rng.uniform(0, 6.28)))
    return P
def alpha(P, idx, W=1080, H=1920):
    A = None
    for p in P:
        age = idx - p['b']
        if age < 0 or age > p['life']: continue
        if A is None: A = np.zeros((H, W), np.float32)
        u = age/p['life']
        pos = p['p'] + p['v']*age*(1 - .35*u) + np.array([0, np.sin(p['sw'] + age*.15)*4*u])
        s = p['s0'] + (p['s1']-p['s0'])*np.sqrt(u)
        L = max(4, int(s*2.4)); Wd = max(2, int(s*p['asp']*1.6))
        spr = cv2.resize(SPR[p['spr']], (L, Wd))
        sz = int(np.hypot(L, Wd)) + 2
        M = cv2.getRotationMatrix2D((L/2, Wd/2), -p['ang'], 1.0); M[:, 2] += [(sz-L)/2, (sz-Wd)/2]
        spr = cv2.warpAffine(spr, M, (sz, sz))*p['a']*(1-u)**1.2*min(1, age/2 + .3)
        x0, y0 = int(pos[0]-sz/2), int(pos[1]-sz/2)
        xa, ya = max(0, x0), max(0, y0); xb, yb = min(W, x0+sz), min(H, y0+sz)
        if xa >= xb or ya >= yb: continue
        A[ya:yb, xa:xb] = 1-(1-A[ya:yb, xa:xb])*(1-spr[ya-y0:yb-y0, xa-x0:xb-x0])
    return A
COL = np.array([205, 210, 214], np.float32)
def apply(img, A):
    if A is None: return img
    A = cv2.GaussianBlur(A, (0, 0), 1.8)*0.92
    k = np.clip(A*2.5, 0, 1)[..., None]
    img = img*(1-k) + cv2.GaussianBlur(img, (0, 0), 1.8)*k
    return img*(1-A[..., None]) + COL*A[..., None]
