import cv2, numpy as np, subprocess, sys, time
from letters import *; from burn import *; from sweep import *; from sweep2 import letter_layers
import pickle as _pk

SRC = "assets/source.mp4"
OUT = sys.argv[1]
START = int(sys.argv[2]) if len(sys.argv) > 2 else 0
END = int(sys.argv[3]) if len(sys.argv) > 3 else 10**9
ONLY = set(int(x) for x in sys.argv[4].split(',')) if len(sys.argv) > 4 and sys.argv[4] else None
FPS = 3554/63.2729; fps_str = '3554/63.2729'

ref = cv2.imread('assets/ref.png').astype(np.float32); plate = cv2.imread('assets/cleanplate.png').astype(np.float32)
H, W = ref.shape[:2]
Mm = np.load('assets/Mmask.npy').astype(np.uint8); Rm = np.load('assets/Rmask.npy').astype(np.uint8); Wf = np.load('assets/Wf.npy')
_He = np.load('assets/Wend.npy')            # accurate ECC tracking for frames 3330..3553
_Wm = np.median(_He[3390-3330:], 0)   # the board is still once the hands have left
Wf = Wf.copy(); Wf[3362:] = _Wm
ell = lambda k: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))

T = stamps(to_board(T_STROKES, tuple(np.array([472, 994]) + 16*D - 6*Rt)), rad=8.5)
S = stamps(to_board(S_STROKES, tuple(np.array([648, 764]) - 16*D), scale=0.88), rad=8.5)
newfull = np.maximum(render_mask(T, len(T), (H, W)), render_mask(S, len(S), (H, W)))
PM = cv2.dilate(Mm, ell(47)).astype(np.float32); PR = cv2.dilate(Rm, ell(47)).astype(np.float32)
G = np.maximum(np.maximum(PM, PR), (cv2.dilate((newfull > 0).astype(np.uint8), np.ones((41, 41), np.uint8)) > 0).astype(np.float32))
ys, xs = np.nonzero(G); x0, x1, y0, y1 = xs.min()-40, xs.max()+40, ys.min()-40, ys.max()+40
roi = (slice(y0, y1), slice(x0, x1)); rh, rw = y1-y0, x1-x0
tex = make_tex(rh, rw)
exM = cv2.dilate(Mm, ell(41))[roi].astype(np.float32); exR = cv2.dilate(Rm, ell(41))[roi].astype(np.float32)
PfM = cv2.GaussianBlur(PM, (0, 0), 4)[roi]; PfR = cv2.GaussianBlur(PR, (0, 0), 4)[roi]
Pf_all = np.maximum(PfM, PfR)[..., None]
plate_roi = ref[roi]*(1-Pf_all) + plate[roi]*Pf_all          # ref outside old letters, clean wood inside
static = np.dstack([plate_roi, PfM, ref[roi], PfR, G[roi], exM, exR]).astype(np.float32)   # 3+1+3+1+1+1+1 = 11

def prog(tt, pts): return float(np.interp(tt, [p[0] for p in pts], [p[1] for p in pts]))
M_PTS = [(24.3, 0), (25.1, .2), (26.2, .3), (27.2, .4), (28.8, .5), (29.4, .62), (31.0, .74), (31.5, .79), (32.0, .86), (32.6, .92), (33.6, 1)]
R_PTS = [(33.3, 0), (34.2, .3), (34.7, .42), (36.3, .56), (36.9, .7), (38.5, .84), (39.0, .88), (40.1, 1)]
M_START, R_START = 23.9, 32.9
NO_OCC_FROM = int(__import__("os").environ.get("NOOCC","3362"))

_PL = _pk.load(open('plan.pkl', 'rb'))
SLT, SLS = letter_layers(ref, plate, _PL['M']['strokes'], _PL['R']['strokes'], (x0, y0, rw, rh))
lcache = {}
def layers(nT, nS):
    key = (round(nT, 3), round(nS, 3))
    if key not in lcache:
        lcache.clear()
        lr = np.minimum(SLT.logratio(nT*SLT.total), SLS.logratio(nS*SLS.total))
        lcache[key] = np.dstack([lr, np.zeros_like(lr[..., :1])]).astype(np.float32)   # 4 channels
    return lcache[key]

def warp(img, M, size):
    return np.dstack([cv2.warpPerspective(np.ascontiguousarray(img[..., j:j+4]), M, size, flags=cv2.INTER_LINEAR)
                      for j in range(0, img.shape[2], 4)])[..., :img.shape[2]]

def process(f, i):
    t = i/FPS
    nT = prog(t, M_PTS); nS = prog(t, R_PTS)
    onM = 1.0 if t >= M_START else 0.0; onR = 1.0 if t >= R_START else 0.0
    if not onM and not onR: return f                      # nothing drawn yet: frame is already clean wood
    Hm = Wf[i] @ np.array([[1, 0, x0], [0, 1, y0], [0, 0, 1]], np.float32)   # roi -> frame
    cs = cv2.perspectiveTransform(np.float32([[[0, 0]], [[rw, 0]], [[0, rh]], [[rw, rh]]]), Hm).reshape(-1, 2)
    bx0, by0 = np.maximum(np.floor(cs.min(0)).astype(int)-10, 0); bx1, by1 = np.minimum(np.ceil(cs.max(0)).astype(int)+10, [W, H])
    Mb = np.array([[1, 0, -bx0], [0, 1, -by0], [0, 0, 1]], np.float32) @ Hm
    size = (bx1-bx0, by1-by0)
    st = warp(static, Mb, size); lw = warp(layers(nT, nS), Mb, size)
    plate_w, PM_w, ref_w, PR_w, Gw = st[..., :3], st[..., 3], st[..., 4:7], st[..., 7], st[..., 8]
    ex = np.maximum(st[..., 9]*onM, st[..., 10]*onR) > .5
    Pw = np.maximum(PM_w*onM, PR_w*onR)
    lr_w = lw[..., :3]
    fr = f[by0:by1, bx0:bx1].astype(np.float32)
    inG = Gw > .5
    # occluders outside the old letters: anything that is not wood (chroma), very dark, or much darker than the wood
    sf = fr.sum(2, keepdims=True)+1; sp = plate_w.sum(2, keepdims=True)+1
    dch = np.abs(fr/sf - plate_w/sp).sum(2)
    occ_out = ((dch > .06) | (fr.max(2) < 55)) & inG & ~ex
    # shading gain from visible wood
    valid = (~occ_out & ~ex & (plate_w.mean(2) > 20) & (cv2.dilate(inG.astype(np.uint8), np.ones((61, 61), np.uint8)) > 0)).astype(np.float32)
    gain = (fr.mean(2)+1)/(plate_w.mean(2)+1)
    valid *= ((plate_w.max(2) > 120) & (gain > .35) & (gain < 1.5))
    gv = gain*valid
    c10 = cv2.GaussianBlur(valid, (0, 0), 10); g10 = cv2.GaussianBlur(gv, (0, 0), 10)/(c10+1e-4)
    c40 = cv2.GaussianBlur(valid, (0, 0), 40); g40 = np.where(c40 > 1e-3, cv2.GaussianBlur(gv, (0, 0), 40)/(c40+1e-4), 1)
    w = np.clip(c10/.3, 0, 1); gs = np.clip(g10*w + g40*(1-w), .3, 1.4)[..., None]
    # occluders over the old letters: differ from both the clean wood and the burnt letter
    k5 = np.ones((5, 5), np.uint8)
    lum = fr.mean(2); lp = plate_w.mean(2)*gs[..., 0]; lr = ref_w.mean(2)*gs[..., 0]
    lo = np.minimum(cv2.erode(lr, k5), lp) - 35; hi = np.maximum(cv2.dilate(lr, k5), lp) + 35
    sr = ref_w.sum(2, keepdims=True)+1
    dch_r = cv2.erode(np.abs(fr/sf - ref_w/sr).sum(2), k5)
    occ_in = (((np.minimum(dch, dch_r) > .09) | (lum < lo) | (lum > hi)) & ex).astype(np.uint8)
    occ_in = cv2.morphologyEx(occ_in, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)).astype(bool)
    # thin dark structures (the wire) that the expected board does not have
    lb = cv2.GaussianBlur(lum, (0, 0), 6)
    thin = (lum < 0.78*lb) & (lum < 140) & inG
    rl = ref_w.mean(2); redge = np.abs(rl - cv2.GaussianBlur(rl, (0, 0), 6)) > 18
    thin &= ~cv2.dilate(redge.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
    occ = (occ_out | occ_in | (thin & ~ex)).astype(np.uint8)
    occ = cv2.morphologyEx(occ, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    ncc, lcc, scc, _ = cv2.connectedComponentsWithStats(occ)
    keep = np.zeros_like(occ)
    for q in range(1, ncc):
        if scc[q, 4] >= 40: keep[lcc == q] = 1
    occ = keep
    # bridge the wire across old dark letters: directional closing along the wire orientation
    ys_, xs_ = np.nonzero(occ & inG.astype(np.uint8))
    if len(xs_) > 300:
        cov = np.cov(np.stack([xs_, ys_]).astype(np.float32)); ev, evec = np.linalg.eigh(cov)
        dv = evec[:, 1]; Lk = 41
        kern = np.zeros((Lk, Lk), np.uint8)
        cv2.line(kern, (int(Lk//2 - dv[0]*Lk/2), int(Lk//2 - dv[1]*Lk/2)), (int(Lk//2 + dv[0]*Lk/2), int(Lk//2 + dv[1]*Lk/2)), 1, 1)
        bridged = cv2.morphologyEx(occ, cv2.MORPH_CLOSE, kern)
        occ = occ | (bridged & ex.astype(np.uint8))
    if i >= NO_OCC_FROM: occ[:] = 0          # pen and hands have left the board
    occ = cv2.GaussianBlur(cv2.dilate(occ, np.ones((3, 3), np.uint8)).astype(np.float32), (0, 0), 1.2)
    vis = (1-occ)[..., None]
    kP = Pw[..., None]*vis
    out = fr*(1-kP) + plate_w*gs*kP
    out = out*np.exp(lr_w*vis)
    g = f.copy(); g[by0:by1, bx0:bx1] = np.clip(out, 0, 255).astype(np.uint8)
    return g

n_end = min(END, len(Wf))
ff = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', fps_str, '-i', '-',
                       '-ss', f'{START/FPS:.4f}', '-t', f'{(n_end-START)/FPS:.4f}', '-i', SRC,
                       '-map', '0:v', '-map', '1:a?', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p',
                       '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', OUT], stdin=subprocess.PIPE)
cap = cv2.VideoCapture(SRC); i = 0; t0 = time.time()
while i < n_end:
    if i < START or (ONLY is not None and i not in ONLY):
        if not cap.grab(): break
        i += 1; continue
    ok, f = cap.read()
    if not ok: break
    ff.stdin.write(process(f, i).tobytes())
    if i % 300 == 0: print(i, round(time.time()-t0), flush=True)
    i += 1
ff.stdin.close(); ff.wait(); print('done', OUT, i, round(time.time()-t0))
