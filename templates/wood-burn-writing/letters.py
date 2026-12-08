import numpy as np, cv2

D = np.array([0.68, 0.73]); D /= np.linalg.norm(D)      # local "down" on the board (in the main shot)
Rt = np.array([D[1], -D[0]])                             # local "right"

def catmull(pts, n=24):
    pts = np.array(pts, float); P = np.vstack([pts[0], pts, pts[-1]]); out = []
    for i in range(1, len(P)-2):
        p0, p1, p2, p3 = P[i-1], P[i], P[i+1], P[i+2]
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(.5*((2*p1) + (-p0+p2)*t + (2*p0-5*p1+4*p2-p3)*t*t + (-p0+3*p1-3*p2+p3)*t**3))
    out.append(pts[-1]); return np.array(out)

# letters in local upright units (cap height ~130), slight hand-drawn wobble
T_STROKES = [catmull([(-48, -60), (-10, -64), (28, -67), (52, -65)]),
             catmull([(4, -63), (2, -10), (-1, 30), (-4, 64)])]
S_STROKES = [catmull([(46, -44), (30, -62), (2, -68), (-28, -60), (-46, -38), (-38, -14), (-10, -2),
                      (24, 10), (46, 32), (42, 56), (16, 68), (-18, 66), (-48, 46)])]

def to_board(strokes, center, scale=1.0, slant=0.18):
    out = []
    for s in strokes:
        x = s[:, 0] - slant*s[:, 1]      # italic slant like the original hand lettering
        y = s[:, 1]
        pts = np.array(center)[None] + scale*(x[:, None]*Rt[None] + y[:, None]*D[None])
        out.append(pts)
    return out

def stamps(strokes, step=1.5, rad=7.5):
    """Brush stamps along the strokes in drawing order: list of (x, y, r) and their cumulative length."""
    res = []
    for s in strokes:
        seg = np.linalg.norm(np.diff(s, axis=0), axis=1); L = seg.sum(); cum = np.concatenate([[0], np.cumsum(seg)])
        for d in np.arange(0, L, step):
            x = np.interp(d, cum, s[:, 0]); y = np.interp(d, cum, s[:, 1])
            taper = min(1, .6 + .4*min(d, L-d)/14)
            res.append((x, y, rad*taper))
    return np.array(res)

def render_mask(st, upto, shape, ox=0, oy=0, ss=2):
    """Anti-aliased mask of the first `upto` stamps, in an ROI of `shape` at (ox, oy)."""
    h, w = shape; m = np.zeros((h*ss, w*ss), np.uint8)
    for x, y, r in st[:upto]:
        cv2.circle(m, (int(round((x-ox)*ss)), int(round((y-oy)*ss))), int(round(r*ss)), 255, -1, lineType=cv2.LINE_AA)
    return cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32)/255
