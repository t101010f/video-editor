"""Transfer a real pyrography stroke (burn ratio vs clean wood) along new paths."""
import numpy as np, cv2

HALF = 16  # half width of the strip (stroke + scorch halo)

def make_source(ref, plate, p0, p1, half=HALF):
    p0 = np.array(p0, float); p1 = np.array(p1, float)
    L = np.linalg.norm(p1-p0); t = (p1-p0)/L; n = np.array([-t[1], t[0]])
    ext = 14  # include the end caps
    ss = np.arange(-ext, L+ext); dd = np.arange(-half, half+1)
    S, Dd = np.meshgrid(ss, dd, indexing='xy')
    mx = (p0[0] + S*t[0] + Dd*n[0]).astype(np.float32); my = (p0[1] + S*t[1] + Dd*n[1]).astype(np.float32)
    r = cv2.remap(ref, mx, my, cv2.INTER_LINEAR); c = cv2.remap(plate, mx, my, cv2.INTER_LINEAR)
    lr = np.log((r+4)/(c+4))                           # log burn ratio (<=0 where burnt)
    lr = np.minimum(lr, 0.02)
    w = np.clip((half - np.abs(dd))/5, 0, 1)[:, None, None]   # fade at strip sides
    lr = lr*w
    # find actual stroke extent along s (where core is dark)
    core = lr[half-3:half+4].mean(axis=(0, 2))
    on = np.nonzero(core < -0.6)[0]
    return dict(lr=lr.astype(np.float32), s0=on[0], s1=on[-1], half=half)

def path_arclen(pts):
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1); return np.concatenate([[0], np.cumsum(seg)])

def resample(pts, step=1.0):
    cum = path_arclen(pts); L = cum[-1]; d = np.arange(0, L, step)
    return np.stack([np.interp(d, cum, pts[:, 0]), np.interp(d, cum, pts[:, 1])], 1), L

def src_s(s, L, src, cap=22):
    """map destination arc length -> source arc length (end caps kept, middle ping-pong tiled)."""
    a, b = src['s0'], src['s1']; mid0, mid1 = a+cap, b-cap; ml = mid1-mid0
    if s < cap: return a + s
    if s > L-cap: return b - (L - s)
    u = (s-cap) % (2*ml); u = u if u < ml else 2*ml-u
    return mid0 + u

class StrokeLayer:
    """Precomputes, for an ROI, per-pixel (stroke id, s, d) of the nearest point on each new stroke."""
    def __init__(self, strokes, src_list, roi_box):
        self.x0, self.y0, self.w, self.h = roi_box
        self.items = []
        for k, (pts, src) in enumerate(zip(strokes, src_list)):
            rp, L = resample(pts, 0.5)
            tang = np.gradient(rp, axis=0); tang /= np.linalg.norm(tang, axis=1, keepdims=True)+1e-9
            # nearest path point for every ROI pixel via distance transform labels
            img = np.ones((self.h, self.w), np.uint8)
            idx = np.round(rp - [self.x0, self.y0]).astype(int)
            ok = (idx[:, 0] >= 0) & (idx[:, 0] < self.w) & (idx[:, 1] >= 0) & (idx[:, 1] < self.h)
            lab_img = np.zeros((self.h, self.w), np.int32)
            for j in np.nonzero(ok)[0]:
                img[idx[j, 1], idx[j, 0]] = 0; lab_img[idx[j, 1], idx[j, 0]] = j
            dist, lab = cv2.distanceTransformWithLabels(img, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
            # map labels (numbered over zero pixels in scan order) back to path index
            zy, zx = np.nonzero(img == 0)
            lab2idx = np.zeros(lab.max()+1, np.int32); lab2idx[lab[zy, zx]] = lab_img[zy, zx]
            j = lab2idx[lab]
            yy, xx = np.mgrid[0:self.h, 0:self.w]
            P = np.stack([xx + self.x0, yy + self.y0], -1).astype(np.float32)
            v = P - rp[j]; n = np.stack([-tang[j, 1], tang[j, 0]], -1)
            d = (v*n).sum(-1); s = j*0.5
            # refine s by tangential offset (for pixels beyond the ends)
            s = s + (v*tang[j]).sum(-1)
            # source coordinates
            ssrc = np.vectorize(lambda q: src_s(q, L, src))(np.clip(s, -20, L+20).ravel()).reshape(s.shape) if False else None
            self.items.append(dict(s=s.astype(np.float32), d=d.astype(np.float32), L=L, src=src))
        # build source lookups lazily per stroke
        for it in self.items:
            s = it['s']; L = it['L']; src = it['src']
            sv = np.clip(s, -14, L+14)
            a, b = src['s0'], src['s1']; cap = 22; mid0, mid1 = a+cap, b-cap; ml = mid1-mid0
            u = np.mod(sv-cap, 2*ml); u = np.where(u < ml, u, 2*ml-u)
            ssrc = np.where(sv < cap, a+sv, np.where(sv > L-cap, b-(L-sv), mid0+u))
            it['mx'] = (ssrc + 14).astype(np.float32)          # strip x index (ext=14)
            it['my'] = (it['d'] + src['half']).astype(np.float32)
            lr = cv2.remap(src['lr'], it['mx'], it['my'], cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
            endm = np.clip((s+14)/4, 0, 1)*np.clip((L+14-s)/4, 0, 1)
            it['lr'] = lr*endm[..., None]

    def logratio(self, progress_len):
        """log ratio image for strokes drawn up to total arc length `progress_len` (strokes in order)."""
        out = np.zeros((self.h, self.w, 3), np.float32); acc = 0.0
        for it in self.items:
            L = it['L']; avail = progress_len - acc; acc += L
            if avail <= 0: break
            lr = it['lr']
            if avail < L:
                # burn exists only where s <= avail; soft front
                m = np.clip((avail - it['s'])/3.0 + 0.5, 0, 1)[..., None]
                lr = lr*m
            out = np.minimum(out, lr)
        return out

    @property
    def total(self): return sum(it['L'] for it in self.items)
