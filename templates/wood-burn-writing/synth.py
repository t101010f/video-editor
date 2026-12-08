"""Synthesize the T and S burning shots: real board + real stroke texture + real pen sprite moved along the letters."""
import cv2, numpy as np, pickle, sys, subprocess
from letters import *; from sweep import *; from sweep2 import letter_layers

ell = lambda k: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
ref = cv2.imread('assets/ref.png').astype(np.float32); plate = cv2.imread('assets/cleanplate.png').astype(np.float32)
GM = cv2.imread('assets/gmed.png').astype(np.float32); SF = cv2.imread('assets/sprite_frame.png').astype(np.float32)
H, W = ref.shape[:2]
Mm = np.load('assets/Mmask.npy').astype(np.uint8); Rm = np.load('assets/Rmask.npy').astype(np.uint8)
pen = np.load('assets/pen_mask3.npy').astype(np.uint8)
_inv = (1-pen).astype(np.uint8); _n, _l, _s, _c = cv2.connectedComponentsWithStats(_inv)
for _k in range(1, _n):
    if _s[_k, 4] < 25000 and _c[_k][0] > 800: pen[_l == _k] = 1
TIP0 = np.array([479.0, 1050.0])          # contact point of the wire in the sprite frame
PL = pickle.load(open('plan.pkl', 'rb'))

# ---------- clean board (no pen, nothing burnt except the big heart) ----------
B = ref.copy()
def blend_in(dst, src, mask, s=6):
    a = cv2.GaussianBlur(mask.astype(np.float32), (0, 0), s)[..., None]; return dst*(1-a) + src*a
m = np.zeros((H, W), np.uint8); m[835:1070, 985:] = 1; B = blend_in(B, GM, m)
# right-edge strip smeared in every source: copy wood from lower down
strip = np.zeros((H, W), np.uint8); strip[650:845, 990:] = 1
shifted = np.roll(B, -230, axis=0); B = blend_in(B, shifted, strip, 8)
old = cv2.dilate(((Mm+Rm) > 0).astype(np.uint8), ell(47)); B = blend_in(B, plate, old, 4)
sh = np.zeros((H, W), np.uint8); sh[770:925, 420:520] = 1; B = blend_in(B, plate, sh, 5)       # small hearts (drawn later)
lv = np.zeros((H, W), np.uint8); lv[985:1215, 545:815] = 1; B = blend_in(B, GM, lv, 6)         # 'Love' (drawn later)

REAL = cv2.imread('assets/board1334.png').astype(np.float32)
wire_zone = np.zeros((H, W), np.uint8); wire_zone[300:520, 800:] = 1
keepB = cv2.GaussianBlur(wire_zone.astype(np.float32), (0, 0), 12)[..., None]
B = REAL*(1-keepB) + B*keepB
# ---------- lighting of the sprite frame ----------
SFf = SF
gain = (SFf.mean(2)+1)/(B.mean(2)+1)
penD = cv2.dilate(pen, ell(31)) > 0
penD3 = cv2.dilate(pen, ell(5)) > 0
MRz = cv2.dilate(((Mm+Rm) > 0).astype(np.uint8), ell(31)) > 0
burntD = cv2.dilate((B.mean(2) < 125).astype(np.uint8), ell(31)) > 0
valid = ((~penD3) & ~MRz & ~burntD & (gain > .3) & (gain < 1.6)).astype(np.float32)
# ambient light: very smooth
ca = cv2.GaussianBlur(valid*(~penD), (0, 0), 60); Samb = cv2.GaussianBlur(gain*valid*(~penD), (0, 0), 60)/(ca+1e-4)
Samb = np.where(ca > 1e-3, Samb, 1)
# local shading (contains the pen shadow) relative to ambient
c1 = cv2.GaussianBlur(valid, (0, 0), 3); S1 = cv2.GaussianBlur(gain*valid, (0, 0), 3)/(c1+1e-4)
c8 = cv2.GaussianBlur(valid, (0, 0), 10); S8 = cv2.GaussianBlur(gain*valid, (0, 0), 10)/(c8+1e-4)
S1 = np.where(c1 > .25, S1, np.where(c8 > 1e-3, S8, Samb))
kdown = np.zeros((321, 61), np.uint8); kdown[:161, :] = 1   # reach 160px below and 30px sideways
near = cv2.GaussianBlur(((cv2.dilate(pen, kdown) > 0) | (cv2.dilate(pen, ell(41)) > 0)).astype(np.float32), (0, 0), 15)
near[:, :300] = 0                                 # left glove keeps its own shading
SH = np.clip(S1/np.maximum(Samb, 1e-3), .3, 1.0)
SH = cv2.GaussianBlur(SH, (0, 0), 1.5)  # pen shadow ratio
SH = SH*near + (1-near)
# left glove & anything else that is not the pen nor the board: from the sprite frame
other = ((np.abs(SFf - B*Samb[..., None]).mean(2) > 40) & (pen == 0)).astype(np.uint8)
other[:, 200:] = 0
other = cv2.morphologyEx(other, cv2.MORPH_CLOSE, ell(9))
other_a = cv2.GaussianBlur(other.astype(np.float32), (0, 0), 1.5)[..., None]
pen_a = cv2.GaussianBlur(pen.astype(np.float32), (0, 0), 0.8)

# ---------- letters ----------
src = make_source(ref, plate, (410, 967), (502, 1067))
RX0, RY0, RW, RH = 330, 600, 520, 560
TSTR = PL['M']['strokes']; SSTR = PL['R']['strokes']
SLT, SLS = letter_layers(ref, plate, TSTR, SSTR, (RX0, RY0, RW, RH))

# ---------- motion plan ----------
FPS = 3554/63.2729
SPEED = 38.0     # px/s while burning
def seg_burn(pts, speed=SPEED):
    rp, L = resample(pts, 1.0); n = max(2, int(L/speed*FPS))
    u = np.linspace(0, 1, n); u = u*u*(3-2*u)*.25 + u*.75          # slight ease in/out
    return [(np.interp(x*L, np.arange(len(rp)), rp[:, 0]) if False else rp[min(len(rp)-1, int(x*(len(rp)-1)))], x*L) for x in u], L
keys = []   # list of (tip xy, lift, tlen, slen)
def hold(p, n, lift, tl, sl):
    for _ in range(n): keys.append((np.array(p, float), lift, tl, sl))
def travel(p0, p1, n, tl, sl):
    for i in range(n):
        u = (i+1)/n; e = u*u*(3-2*u); lift = np.sin(np.pi*u)
        keys.append((np.array(p0)*(1-e) + np.array(p1)*e, lift, tl, sl))
brng = np.random.default_rng(5)
def burn(pts, tl0, sl0, which):
    rp, L = resample(pts, 1.0)
    n_est = int(L/SPEED*FPS)
    sp = np.convolve(brng.normal(0, 1, n_est*2+40), np.ones(25)/25, 'same')[20:]
    sp = SPEED/FPS*np.clip(1 + 1.6*sp, .35, 1.7)
    pauses = set(brng.integers(int(n_est*.2), int(n_est*.8), size=brng.integers(1, 3)))
    d = 0.0; k = 0
    while d < L:
        if k in pauses:
            for _ in range(int(brng.integers(6, 16))):
                keys.append((rp[min(len(rp)-1, int(round(d)))].copy(), 0.0, tl0 + (d if which == 'T' else 0), sl0 + (d if which == 'S' else 0)))
        d = min(L, d + sp[min(k, len(sp)-1)]); k += 1
        wob = max(0.0, d - 3.0*(0.5+0.5*np.sin(k*0.55)))    # tip scrubs back and forth a little
        j = min(len(rp)-1, int(round(wob)))
        keys.append((rp[j].copy(), 0.0, tl0 + (d if which == 'T' else 0), sl0 + (d if which == 'S' else 0)))
    return L
LT0 = np.linalg.norm(np.diff(TSTR[0], axis=0), axis=1).sum()
start = TSTR[0][0] + np.array([35, -25])
hold(start, 6, 1.0, 0, 0)
travel(start, TSTR[0][0], 16, 0, 0)
hold(TSTR[0][0], 10, 0, 0, 0)
tl = 0.0
for q, st_ in enumerate(TSTR):
    if q > 0:
        travel(TSTR[q-1][-1], st_[0], 28, tl, 0)
        hold(st_[0], 8, 0, tl, 0)
    tl += burn(st_, tl, 0, 'T')
    hold(st_[-1], 10 if q == len(TSTR)-1 else 8, 0, tl, 0)
l1, l2 = tl, 0.0
travel(TSTR[-1][-1], SSTR[0][0], 60, l1+l2, 0)
hold(SSTR[0][0], 10, 0, l1+l2, 0)
sl = 0.0
for q, st_ in enumerate(SSTR):
    if q > 0:
        travel(SSTR[q-1][-1], st_[0], 26, l1+l2, sl)
        hold(st_[0], 8, 0, l1+l2, sl)
    sl += burn(st_, l1+l2, sl, 'S')
    hold(st_[-1], 10, 0, l1+l2, sl)
l3 = sl
end = SSTR[-1][-1] + np.array([60, -40])
travel(SSTR[-1][-1], end, 24, l1+l2, l3)

rng = np.random.default_rng(7)
jit = np.stack([np.convolve(rng.normal(0, 1, len(keys)+20), np.ones(9)/9, 'same')[10:-10] for _ in range(2)], 1)*1.2

# ---------- smoke from the burning point ----------
srng = np.random.default_rng(11)
def smoke_sprite(seed):
    r = np.random.default_rng(seed); n = np.zeros((96, 96), np.float32)
    for s, a in ((24, .5), (12, .3), (6, .2)):
        g = r.random((96//s+3, 96//s+3)).astype(np.float32)
        n += a*cv2.resize(g, (g.shape[1]*s, g.shape[0]*s), interpolation=cv2.INTER_CUBIC)[:96, :96]
    yv, xv = np.mgrid[-1:1:96j, -1:1:96j]
    fall = np.exp(-(xv**2*2.2 + yv**2*1.2)*2.5)
    return np.clip((n-.35)*2.2, 0, 1)*fall
SPR = [smoke_sprite(i) for i in range(8)]
burning = [False]*len(keys)
for i in range(1, len(keys)):
    burning[i] = keys[i][1] == 0 and (keys[i][2] > 0 or keys[i][3] > 0) and keys[i-1][1] == 0 and np.linalg.norm(keys[i][0]-keys[i-1][0]) < 6
import smoke2
_ev = []
for i in range(len(keys)):
    if burning[i]:
        _ev.append((i, keys[i][0][0], keys[i][0][1], 'start' if (i > 0 and not burning[i-1]) else 'cont'))
SPARTS = smoke2.make_parts(_ev, srng)
SMOKE_COL = np.array([214, 222, 228], np.float32)
SMOKE_ON = True

yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
def first_times(which):
    L = int((SLT if which == 'T' else SLS).total) + 5
    tf = np.full(L+1, 10**9, np.int64); best = 0.0
    for i, k in enumerate(keys):
        v = k[2] if which == 'T' else k[3]
        if v > best:
            tf[int(best):int(v)+1] = np.minimum(tf[int(best):int(v)+1], i); best = v
    return tf
TF = {'T': first_times('T'), 'S': first_times('S')}
def aged_lr(SL, which, length, idx):
    out = np.zeros((RH, RW, 3), np.float32); acc = 0.0; tf = TF[which]
    for it in SL.items:
        L = it['L']; avail = length - acc
        if avail <= 0: acc += L; continue
        sg = np.clip(it['s'] + acc, 0, len(tf)-1).astype(np.int64)
        age = (idx - tf[sg]).astype(np.float32)/FPS
        f = np.clip(0.55 + 0.45*age/0.8, 0.55, 1.0)
        m = np.clip((avail - it['s'])/3.0 + 0.5, 0, 1) if avail < L else 1.0
        lr = it['lr']*(f*m)[..., None] if np.ndim(m) else it['lr']*f[..., None]
        out = np.minimum(out, lr); acc += L
    return out
PIV = np.array([1010.0, 560.0])
rot_noise = np.convolve(rng.normal(0, 1, len(keys)+80), np.ones(41)/41, 'same')[40:-40]
flick = np.convolve(rng.normal(0, 1, len(keys)+40), np.ones(15)/15, 'same')[20:-20]
def theta(idx):
    tip = keys[idx][0]
    return np.deg2rad(4.0*rot_noise[idx] + 0.012*(tip[0]-TIP0[0]) - 0.006*(tip[1]-TIP0[1]))
def affine(th, d):
    R = np.array([[np.cos(th), -np.sin(th)], [np.sin(th), np.cos(th)]])
    t = PIV - R@PIV + d
    return np.hstack([R, t[:, None]]).astype(np.float32)
def pen_layer(tip, lift, th):
    R = np.array([[np.cos(th), -np.sin(th)], [np.sin(th), np.cos(th)]])
    tip0r = R@(TIP0-PIV)+PIV
    d = tip - tip0r + np.array([0, -7*lift])
    A = affine(th, d)
    ps = cv2.warpAffine(SFf, A, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    pa = cv2.warpAffine(pen_a.astype(np.float32), A, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    As = affine(th, d + np.array([4*lift, 12*lift]))
    shd = cv2.warpAffine(SH.astype(np.float32), As, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=1.0)
    return ps, pa, shd
grng = np.random.default_rng(99)
def render(idx):
    tip, lift, tl, sl = keys[idx]
    tip = tip + jit[idx]
    th = theta(idx)
    prev = keys[max(0, idx-1)][0] + jit[max(0, idx-1)]
    spd = np.linalg.norm(tip - prev)
    nsub = 1 if spd < 2.5 else min(5, int(spd/1.5))
    lr = np.minimum(aged_lr(SLT, 'T', tl, idx), aged_lr(SLS, 'S', sl, idx))
    base = B.copy(); base[RY0:RY0+RH, RX0:RX0+RW] *= np.exp(lr)
    acc_ps = 0; acc_pa = 0; acc_sh = 0
    for s in range(nsub):
        u = (s+1)/nsub
        t_ = prev*(1-u) + tip*u if nsub > 1 else tip
        ps, pa, shd = pen_layer(t_, lift, th)
        acc_ps = acc_ps + ps*pa[..., None]; acc_pa = acc_pa + pa; acc_sh = acc_sh + shd
    pa = acc_pa/nsub; shd = acc_sh/nsub
    ps = acc_ps/np.maximum(acc_pa, 1e-4)[..., None]
    img = base*Samb[..., None]*shd[..., None]
    img = img*(1-other_a) + SFf*other_a
    img = img*(1-pa[..., None]) + ps*pa[..., None]
    img = smoke2.apply(img, smoke2.alpha(SPARTS, idx) if SMOKE_ON else None)
    img = img*(1 + 0.006*flick[idx])
    g = grng.normal(0, 2.3, (H, W)).astype(np.float32)
    img = img + cv2.GaussianBlur(g, (0, 0), 0.6)[..., None]
    return np.clip(img, 0, 255).astype(np.uint8)

if __name__ == '__main__':
    out = sys.argv[1]; only = [int(x) for x in sys.argv[2].split(',')] if len(sys.argv) > 2 else None
    print('frames', len(keys), 'seconds', len(keys)/FPS)
    if only:
        for i in only: cv2.imwrite(f'syn_{i}.png', render(i))
    else:
        ff = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', '3554/63.2729', '-i', '-',
                               '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
        for i in range(len(keys)): ff.stdin.write(render(i).tobytes())
        ff.stdin.close(); ff.wait(); print('done')
