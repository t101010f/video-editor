"""مونتاج "الصقر وحرف T يخرجون من النار" (v3): الصقر والحرف مفصولان عن خلفية الصورة ومتحركان،
مدموجان في مشهد الفيديو نفسه، ويغطيان الكلمة الأصلية.

الاستخدام:
    python3 scripts/fire_reveal.py Raw/fire.mp4 work/fire/asset Exports/out.mp4 [--preview t1,t2,...]

مجلد asset فيه طبقات RGBA بحجم الصورة الأصلية: wingL.png  wingR.png  core.png (الجسم + الحرف)
(تُصنع بإزالة الخلفية بالذكاء الاصطناعي rembg/isnet + مضلعات للجناحين — انظر fire_cutout.py)

  0 → 7.35     الأصل كما هو
  7.35 → 9.0   الصقر يخرج من نار الانفجار: يكبر، والجناحان ينفتحان من وضع مطوي، والنار فوقه تخف
  8.45 →       مكان الكلمة الأصلية = لوحة نظيفة (inpaint)
  ~8.2         حلقة نار تشتعل حوله وتكبر
  9.5          ضربة الصوت = وميض + لمعة ذهبية تمر على الحرف
  → النهاية    رفرفة خفيفة + نار متحركة + شرر، ممدودة EXTEND ثانية
"""
import subprocess
import sys

import cv2
import numpy as np

W, H, FPS = 1280, 720, 60
T_IN, T_FULL, T_HIT = 7.35, 9.0, 9.5
EXTEND = 2.5
WORD = (420, 195, 865, 478)
ANCHOR_IMG = (520, 670)        # مركز الحرف في الصورة الأصلية
ANCHOR_VID = (640, 325)        # مكانه في الفيديو
S = 0.58                       # الحجم النهائي
PIVOT_L, PIVOT_R = (430, 470), (610, 470)
FIRE_LOOP = (7.55, 8.45)


def read_frames(src):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                         stdout=subprocess.PIPE)
    out = []
    while True:
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3:
            break
        out.append(np.frombuffer(b, np.uint8).reshape(H, W, 3))
    return out


def load_layer(path):
    a = cv2.imread(path, cv2.IMREAD_UNCHANGED).astype(np.float32)
    return a[..., :3], a[..., 3] / 255


def clean_plate(frame):
    m = np.zeros((H, W), np.uint8)
    x0, y0, x1, y1 = WORD
    m[y0:y1, x0:x1] = 255
    plate = cv2.inpaint(frame, m, 9, cv2.INPAINT_TELEA).astype(np.float32)
    plate = (cv2.GaussianBlur(plate, (0, 0), 6) * 0.5 + plate * 0.5) * 0.8
    feather = cv2.GaussianBlur(m.astype(np.float32) / 255, (0, 0), 14)[..., None]
    return plate, feather


def screen(a, b):
    return 255 - (255 - a) * (255 - b) / 255


def ease_out(x):
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


def rot(rgb, a, pivot, ang):
    M = cv2.getRotationMatrix2D(pivot, ang, 1.0)
    sz = (rgb.shape[1], rgb.shape[0])
    return (cv2.warpAffine(rgb, M, sz, flags=cv2.INTER_LINEAR),
            cv2.warpAffine(a, M, sz, flags=cv2.INTER_LINEAR))


class Sparks:
    def __init__(self, n=120, seed=3):
        r = np.random.default_rng(seed)
        self.x = r.uniform(200, W - 200, n); self.y0 = r.uniform(0, H + 200, n)
        self.v = r.uniform(50, 180, n); self.sway = r.uniform(5, 30, n)
        self.ph = r.uniform(0, 6.28, n); self.size = r.uniform(1.0, 2.4, n); self.b = r.uniform(0.4, 1.0, n)

    def layer(self, t):
        lay = np.zeros((H, W, 3), np.float32)
        y = (self.y0 - self.v * t) % (H + 200) - 100
        x = self.x + self.sway * np.sin(t * 1.7 + self.ph)
        fade = np.clip(y / H, 0, 1) ** 0.6
        for xi, yi, si, bi, fi in zip(x, y, self.size, self.b, fade):
            if 0 <= yi < H:
                c = 255 * bi * fi
                cv2.circle(lay, (int(xi), int(yi)), int(round(si)), (c * 0.3, c * 0.72, c), -1, cv2.LINE_AA)
        return cv2.GaussianBlur(lay, (0, 0), 1.5) * 1.7


class Ring:
    """حلقة نار مرسومة: دائرة متوهجة سماكتها وسطوعها يتذبذبان مع الزاوية والزمن."""

    def __init__(self):
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        self.cx, self.cy = ANCHOR_VID[0], ANCHOR_VID[1] + 12
        self.r = np.hypot(xx - self.cx, yy - self.cy)
        self.ang = np.arctan2(yy - self.cy, xx - self.cx)

    def layer(self, t, prog, fire_tex):
        """حلقة من نار حقيقية: قناع دائري متذبذب × نسيج لهب الانفجار المتحرك."""
        if prog <= 0:
            return np.zeros((H, W, 3), np.float32)
        R = 300 * (0.55 + 0.45 * ease_out(prog))
        n = (0.6 + 0.25 * np.sin(self.ang * 7 + t * 5.0) + 0.15 * np.sin(self.ang * 13 - t * 8.3)
             + 0.1 * np.sin(self.ang * 23 + t * 11.0))
        d = self.r - R
        band = np.exp(-(np.abs(d) / (10 + 14 * n)) ** 2)
        # ألسنة لهب للخارج وللأعلى أطول
        up = np.clip(-np.sin(self.ang), 0, 1)
        tongues = np.exp(-(np.maximum(d, 0) / (18 + 55 * np.clip(n - 0.45, 0, 1) * (0.6 + up))) ** 2) * (d > 0)
        m = np.clip(band + 0.8 * tongues * np.clip(n - 0.4, 0, 1) * 2, 0, 1) * min(1.0, prog * 1.5)
        tex = cv2.resize(fire_tex, None, fx=1.0, fy=1.0)
        warm = np.array([40, 150, 255], np.float32)
        layer = m[..., None] * (0.45 * warm + 0.9 * tex)
        core = np.exp(-(np.abs(d) / 3.0) ** 2) * min(1.0, prog * 1.5) * (0.5 + 0.5 * n)
        return layer + core[..., None] * np.array([120, 220, 255], np.float32)

    def backlight(self, t, k):
        """توهج ناري خلف الصقر."""
        e = np.exp(-(((self.r * 0 + (np.cos(self.ang) * self.r)) / 300) ** 2
                     + ((np.sin(self.ang) * self.r) / 260) ** 2))
        fl = 1 + 0.12 * np.sin(t * 6.1) + 0.08 * np.sin(t * 15.3)
        return (e * k * fl)[..., None] * np.array([25, 105, 230], np.float32)


def compose(t, frames, n, plate, feather, layers, sparks, ring, side):
    i = int(round(t * FPS))
    if i >= n:                                   # تمديد: ذهاب وإياب على آخر ثلث ثانية
        k = i - n; loop = 20; ph = k % (2 * loop)
        i = n - 1 - (ph if ph < loop else 2 * loop - ph)
    base = frames[min(i, n - 1)].astype(np.float32)
    if t < T_IN:
        return base
    wgt = np.clip((t - 8.45) / 0.3, 0, 1)
    if wgt > 0:
        base = base * (1 - feather * wgt) + plate * feather * wgt
    out = base
    # نار متحركة على الأطراف (من لقطات الانفجار نفسها، بدون حروف)
    a0, a1 = int(FIRE_LOOP[0] * FPS), int(FIRE_LOOP[1] * FPS)
    span = a1 - a0
    k = int((t - T_IN) * FPS * 0.6) % (2 * span)
    fire = frames[a0 + (k if k < span else 2 * span - k)].astype(np.float32)
    fire *= np.clip((fire.max(2) - 110) / 100, 0, 1)[..., None]
    fire *= np.array([0.5, 0.82, 1.0], np.float32)
    w_side = 0.18 + 0.5 * (1 - ease_out((t - T_IN) / 2.0))
    out = screen(out, fire * (w_side * side)[..., None])
    # توهج ناري خلف الصقر + حلقة من نار حقيقية
    out = screen(out, np.clip(ring.backlight(t, 0.75 * np.clip((t - T_IN) / 0.8, 0, 1)), 0, 255))
    tex = frames[a0 + ((k + span // 2) % span)].astype(np.float32)
    tex *= np.clip((tex.max(2) - 90) / 120, 0, 1)[..., None]
    out = screen(out, np.clip(ring.layer(t, (t - 8.0) / 1.0, tex), 0, 255))
    # الصقر: الجناحان ينفتحان من 28° ثم رفرفة خفيفة
    grow = ease_out((t - T_IN) / (T_FULL - T_IN))
    fold = 28 * (1 - ease_out((t - T_IN - 0.2) / (T_FULL - T_IN)))
    flap = 3.2 * np.sin(2 * np.pi * (t - T_FULL) / 1.7) * np.clip((t - T_FULL) / 0.6, 0, 1)
    (cr, ca), (lr, la), (rr, ra) = layers["core"], layers["wingL"], layers["wingR"]
    lr2, la2 = rot(lr, la, PIVOT_L, fold + flap)
    rr2, ra2 = rot(rr, ra, PIVOT_R, -(fold + flap))
    # لمعة ذهبية تمر على الحرف بعد الضربة
    cr2 = cr
    sw = (t - T_HIT) / 0.9
    if 0 <= sw <= 1:
        hh, ww = cr.shape[:2]
        yy, xx = np.mgrid[0:hh, 0:ww].astype(np.float32)
        pos = -300 + sw * (ww + hh * 0.5 + 600)
        band = np.exp(-((xx + yy * 0.5 - pos) / 55) ** 2)
        gold = np.clip((cr.max(2) - 120) / 100, 0, 1)
        cr2 = cr + (band * gold)[..., None] * np.array([90, 150, 170], np.float32)
    rgb = lr2 * la2[..., None]
    a = la2
    for lrgb, la_ in [(rr2, ra2), (cr2, ca)]:
        rgb = rgb * (1 - la_[..., None]) + lrgb * la_[..., None]
        a = a + la_ * (1 - a)
    hit = np.exp(-((t - T_HIT) / 0.2) ** 2)
    rgb = rgb * (1 + 0.35 * hit)
    s = S * (0.55 + 0.45 * grow) * (1 + 0.025 * max(0.0, t - T_HIT) / 3.6)
    small = cv2.resize(np.dstack([rgb, a * 255]), None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    sh, sw_ = small.shape[:2]
    ox = int(round(ANCHOR_VID[0] - ANCHOR_IMG[0] * s)); oy = int(round(ANCHOR_VID[1] - ANCHOR_IMG[1] * s))
    x0, y0, x1, y1 = max(ox, 0), max(oy, 0), min(ox + sw_, W), min(oy + sh, H)
    patch = small[y0 - oy:y1 - oy, x0 - ox:x1 - ox]
    pa = (patch[..., 3:] / 255) * np.clip((t - T_IN) / 0.35, 0, 1)
    region = out[y0:y1, x0:x1]
    out[y0:y1, x0:x1] = region * (1 - pa) + np.clip(patch[..., :3], 0, 255) * pa
    # نار الانفجار فوق الصقر في البداية ثم تخف (يخرج من النار)
    over = (1 - ease_out((t - T_IN) / (T_FULL + 0.2 - T_IN))) ** 1.4
    if over > 0.01:
        ft = T_IN + (t - T_IN) * 0.6
        out = screen(out, frames[min(int(round(ft * FPS)), n - 1)].astype(np.float32) * over)
    # توهج + شرر
    bright = np.clip((out.max(2) - 175) / 80, 0, 1)[..., None]
    out = screen(out, np.clip(cv2.GaussianBlur(out * bright, (0, 0), 18) * (0.3 + 0.5 * hit), 0, 255))
    out = screen(out, np.clip(sparks.layer(t) * np.clip((t - T_IN) / 0.6, 0, 1), 0, 255))
    return np.clip(out, 0, 255)


def main(src, asset_dir, dst, *rest):
    frames = read_frames(src)
    n = len(frames)
    plate, feather = clean_plate(frames[-1])
    layers = {k: load_layer(f"{asset_dir}/{k}.png") for k in ("core", "wingL", "wingR")}
    sparks, ring = Sparks(), Ring()
    xx = np.arange(W, dtype=np.float32)
    side = np.tile(0.25 + 0.75 * np.clip(np.abs(xx - W / 2) / (W * 0.35), 0, 1), (H, 1))
    total = n / FPS + EXTEND
    args = (frames, n, plate, feather, layers, sparks, ring, side)
    if rest and rest[0] == "--preview":
        for t in [float(x) for x in rest[1].split(",")]:
            cv2.imwrite(f"{dst}_{t:.2f}.png", compose(t, *args).astype(np.uint8))
        return
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24",
                            "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", src,
                            "-filter_complex", f"[1:a]apad=pad_dur={EXTEND},atrim=0:{total:.3f},"
                                               f"afade=t=out:st={total - 2.2:.3f}:d=2.2[a]",
                            "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-preset", "medium",
                            "-crf", "14", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                            "-movflags", "+faststart", dst], stdin=subprocess.PIPE)
    for k in range(int(round(total * FPS))):
        enc.stdin.write(compose(k / FPS, *args).astype(np.uint8).tobytes())
        if k % 120 == 0:
            print(f"{k / FPS:5.1f}s / {total:.1f}s", flush=True)
    enc.stdin.close()
    enc.wait()
    print(f"✓ {dst}")


if __name__ == "__main__":
    main(*sys.argv[1:])
