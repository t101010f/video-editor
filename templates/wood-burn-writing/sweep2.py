"""Map whole real burn strokes (with their real ends) onto new letter strokes."""
import numpy as np, cv2
from sweep import make_source, resample

class StrokeLayer2:
    def __init__(self, strokes, plans, roi_box):
        """plans[k]: list of (src, frac_from, frac_to) pieces in source-fraction units, concatenated along the dest stroke."""
        self.x0, self.y0, self.w, self.h = roi_box
        self.items = []
        yy, xx = np.mgrid[0:self.h, 0:self.w]
        P = np.stack([xx + self.x0, yy + self.y0], -1).astype(np.float32)
        for pts, plan in zip(strokes, plans):
            rp, L = resample(pts, 0.5)
            tang = np.gradient(rp, axis=0); tang /= np.linalg.norm(tang, axis=1, keepdims=True)+1e-9
            img = np.ones((self.h, self.w), np.uint8); lab_img = np.zeros((self.h, self.w), np.int32)
            idx = np.round(rp - [self.x0, self.y0]).astype(int)
            for j in range(len(rp)):
                x, y = idx[j]
                if 0 <= x < self.w and 0 <= y < self.h: img[y, x] = 0; lab_img[y, x] = j
            dist, lab = cv2.distanceTransformWithLabels(img, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
            zy, zx = np.nonzero(img == 0); l2i = np.zeros(lab.max()+1, np.int32); l2i[lab[zy, zx]] = lab_img[zy, zx]
            j = l2i[lab]
            v = P - rp[j]; n = np.stack([-tang[j, 1], tang[j, 0]], -1)
            d = (v*n).sum(-1); s = j*0.5 + (v*tang[j]).sum(-1)
            # piece lengths proportional to their source lengths
            plen = np.array([(b-a)*(src['s1']-src['s0']) for src, a, b in plan]); scale = L/plen.sum()
            bounds = np.concatenate([[0], np.cumsum(plen*scale)])
            lr = np.zeros((self.h, self.w, 3), np.float32); wsum = np.zeros((self.h, self.w), np.float32)
            X = 12.0   # crossfade half width
            for q, (src, a, b) in enumerate(plan):
                sa = src['s0'] + a*(src['s1']-src['s0']); sb = src['s0'] + b*(src['s1']-src['s0'])
                u = (s - bounds[q])/(bounds[q+1]-bounds[q])
                ss = sa + u*(sb-sa)
                if q == 0: ss = np.where(s < 0, sa + s, ss)
                if q == len(plan)-1: ss = np.where(s > L, sb + (s-L), ss)
                w = np.ones_like(s)
                if q > 0: w *= np.clip((s - bounds[q])/X + .5, 0, 1)
                if q < len(plan)-1: w *= np.clip((bounds[q+1] - s)/X + .5, 0, 1)
                mx = (ss + 14).astype(np.float32); my = (d + src['half']).astype(np.float32)
                piece = cv2.remap(src['lr'], mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
                lr += piece*w[..., None]; wsum += w
            lr /= np.maximum(wsum, 1e-4)[..., None]
            endm = np.clip((s+16)/4, 0, 1)*np.clip((L+16-s)/4, 0, 1)
            self.items.append(dict(s=s.astype(np.float32), d=d.astype(np.float32), L=L, lr=(lr*endm[..., None]).astype(np.float32)))
    def logratio(self, progress_len):
        out = np.zeros((self.h, self.w, 3), np.float32); acc = 0.0
        for it in self.items:
            L = it['L']; avail = progress_len - acc; acc += L
            if avail <= 0: break
            lr = it['lr']
            if avail < L: lr = lr*np.clip((avail - it['s'])/3.0 + 0.5, 0, 1)[..., None]
            out = np.minimum(out, lr)
        return out
    @property
    def total(self): return sum(it['L'] for it in self.items)

def build_sources(ref, plate):
    A = make_source(ref, plate, (406, 966), (504, 1070))
    Bs = make_source(ref, plate, (441, 920), (540, 999))
    return A, Bs

def letter_layers(ref, plate, Tstrokes, Sstrokes, roi):
    """Tstrokes = [bar, stem] in drawing order/direction, Sstrokes = [s]."""
    A, Bs = build_sources(ref, plate)
    def plans(strokes, first_src):
        out = []
        for k, s in enumerate(strokes):
            L = float(np.linalg.norm(np.diff(s, axis=0), axis=1).sum())
            a, b = (first_src, A if first_src is Bs else Bs) if k % 2 == 0 else (A if first_src is Bs else Bs, first_src)
            if L < 175: out.append([(a, 0, 1)])
            elif L < 260: out.append([(Bs, 0, .7), (A, .3, 1)])
            else: out.append([(A, 0, .55), (Bs, .2, .8), (A, .3, .8), (Bs, .45, 1)])
        return out
    SLT = StrokeLayer2(Tstrokes, plans(Tstrokes, Bs), roi)
    SLS = StrokeLayer2(Sstrokes, plans(Sstrokes, A), roi)
    return SLT, SLS
