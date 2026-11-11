"""مونتاج "الصقر وحرف T يخرجون من النار": بعد الانفجار تتحول خلفية الفيديو كاملة إلى عالم الصورة
(نار وتوهج)، والصورة تظهر كاملة بدون قص.

الاستخدام:
    python3 scripts/fire_reveal.py Raw/fire.mp4 Raw/falcon_T.jpg Exports/fire_falcon.mp4 [--preview t1,t2,...]

الطبقات بعد الانفجار (الأزمنة بالثواني من الفيديو الأصلي 1280×720 / 60fps):
  1) خلفية = نفس الصورة مكبّرة لتملأ الشاشة عرضاً، مموّهة ومتوهجة (أجنحتها الضبابية تكمل الأجنحة الحادة)
  2) الصورة كاملة بارتفاع الشاشة في المنتصف، حوافها الجانبية تذوب في الخلفية
  3) نار متحركة من لقطات الانفجار نفسها (ذهاب وإياب، بدون أي حرف من الكلمة الأصلية) أقوى على الأطراف
  4) شرر يتطاير للأعلى + وميض توهج على الضربة الصوتية

  0 → 7.35      الأصل كما هو
  7.35 → 7.85   أثناء وميض الانفجار تتحول الخلفية كاملة إلى خلفية الصورة
  7.35 → 8.9    الصقر يكبر من 55% إلى 100% ونار الانفجار فوقه تخف تدريجياً (يخرج من النار)
  9.5           ضربة الصوت الأصلية = وميض توهج
  → النهاية     تقريب بطيء + نار وتوهج متحرك، ممدودة EXTEND ثانية
"""
import subprocess
import sys

import cv2
import numpy as np

W, H, FPS = 1280, 720, 60
T_IN, T_FULL, T_HIT = 7.35, 8.9, 9.5
EXTEND = 2.5
FIRE_LOOP = (7.55, 8.45)    # مقطع نار الانفجار المستخدم كنار متحركة (قبل تشكّل أي حرف)


def read_frames(src):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                         stdout=subprocess.PIPE)
    frames = []
    while True:
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3:
            break
        frames.append(np.frombuffer(b, np.uint8).reshape(H, W, 3))
    return frames


def load_image(path):
    img = cv2.imread(path).astype(np.float32)
    h, w = img.shape[:2]
    # إزالة "#11": نملأ الزاوية من المنطقة المجاورة بدل اللون الأسود
    m = np.zeros((h, w), np.uint8)
    m[h - 70:h - 5, w - 110:w - 8] = 255
    img = cv2.inpaint(img.astype(np.uint8), m, 7, cv2.INPAINT_TELEA).astype(np.float32)
    return img


def background(img):
    """خلفية تملأ الشاشة: الصورة نفسها مكبّرة للعرض، مموّهة، متوهجة."""
    h, w = img.shape[:2]
    s = W / w * 1.08
    big = cv2.resize(img, None, fx=s, fy=s, interpolation=cv2.INTER_LINEAR)
    cy = int(690 * s)                       # مركز حلقة النار
    y0 = max(0, min(big.shape[0] - H, cy - H // 2))
    x0 = (big.shape[1] - W) // 2
    big = big[y0:y0 + H, x0:x0 + W]
    blur = cv2.GaussianBlur(big, (0, 0), 12)
    glow = cv2.GaussianBlur(big, (0, 0), 45)
    # داكن مثل خلفية الصورة: النار تبقى نار والأسود يبقى أسود، مع توهج خفيف
    bg = blur * 0.62 + glow * 0.30
    bg = 255 * (bg / 255) ** 1.25
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    vig = 1.05 - 0.6 * np.clip(np.hypot((xx - W / 2) / (W * 0.6), (yy - H / 2) / (H * 0.8)), 0, 1) ** 1.5
    return np.clip(bg * vig[..., None], 0, 255)


def foreground(img, scale):
    """الصورة كاملة بارتفاع الشاشة × scale، بحواف جانبية ناعمة."""
    h, w = img.shape[:2]
    s = H / h * scale
    fg = cv2.resize(img, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    fh, fw = fg.shape[:2]
    yy, xx = np.mgrid[0:fh, 0:fw].astype(np.float32)
    fx = max(8.0, 0.2 * fw)
    fy = max(4.0, 0.05 * fh)
    a = np.clip(np.minimum(xx, fw - 1 - xx) / fx, 0, 1) * np.clip(np.minimum(yy, fh - 1 - yy) / fy, 0, 1)
    a = a ** 1.4
    L = np.zeros((H, W, 3), np.float32)
    A = np.zeros((H, W), np.float32)
    ox, oy = (W - fw) // 2, (H - fh) // 2
    x0, y0, x1, y1 = max(ox, 0), max(oy, 0), min(ox + fw, W), min(oy + fh, H)
    L[y0:y1, x0:x1] = fg[y0 - oy:y1 - oy, x0 - ox:x1 - ox]
    A[y0:y1, x0:x1] = a[y0 - oy:y1 - oy, x0 - ox:x1 - ox]
    return L, A


def screen(a, b):
    return 255 - (255 - a) * (255 - b) / 255


def ease_out(x):
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


class Sparks:
    """شرر صغير يصعد ويتلاشى."""

    def __init__(self, n=140, seed=3):
        r = np.random.default_rng(seed)
        self.x = r.uniform(0, W, n)
        self.y0 = r.uniform(0, H + 200, n)
        self.v = r.uniform(40, 170, n)
        self.sway = r.uniform(5, 30, n)
        self.ph = r.uniform(0, 6.28, n)
        self.size = r.uniform(1.0, 2.6, n)
        self.b = r.uniform(0.45, 1.0, n)

    def layer(self, t):
        lay = np.zeros((H, W, 3), np.float32)
        y = (self.y0 - self.v * t) % (H + 200) - 100
        x = self.x + self.sway * np.sin(t * 1.7 + self.ph)
        fade = np.clip(y / H, 0, 1) ** 0.6
        for xi, yi, si, bi, fi in zip(x, y, self.size, self.b, fade):
            if 0 <= yi < H:
                c = 255 * bi * fi
                cv2.circle(lay, (int(xi), int(yi)), int(round(si)), (c * 0.35, c * 0.75, c), -1, cv2.LINE_AA)
        return cv2.GaussianBlur(lay, (0, 0), 1.6) * 1.6


def compose(t, frames, n, bg, img, sparks, side):
    i = min(int(round(t * FPS)), n - 1)
    orig = frames[i].astype(np.float32)
    if t < T_IN:
        return orig
    # 1) الخلفية: تتحول من الفيديو إلى عالم الصورة أثناء وميض الانفجار، مع تقريب بطيء وتذبذب توهج
    m = ease_out((t - T_IN) / 0.5)
    zoom = 1 + 0.03 * max(0.0, t - T_IN) / 5.7
    b = cv2.warpAffine(bg, cv2.getRotationMatrix2D((W / 2, H / 2), 0, zoom), (W, H),
                       borderMode=cv2.BORDER_REFLECT)
    flick = 1 + 0.07 * np.sin(t * 7.3) + 0.05 * np.sin(t * 17.9 + 0.7)
    out = orig * (1 - m) + np.clip(b * flick, 0, 255) * m
    # 2) نار متحركة من لقطات الانفجار (ذهاب وإياب) — أقوى على الأطراف وأخف خلف الصقر
    a0, a1 = int(FIRE_LOOP[0] * FPS), int(FIRE_LOOP[1] * FPS)
    span = a1 - a0
    k = int((t - T_IN) * FPS * 0.6) % (2 * span)
    fi = a0 + (k if k < span else 2 * span - k)
    fire = frames[fi].astype(np.float32)
    fire *= np.clip((fire.max(2) - 110) / 100, 0, 1)[..., None]   # اللهب فقط، بدون الدخان
    fire *= np.array([0.55, 0.85, 1.0], np.float32)                 # تدفئة اللون (إزالة الأخضر)
    w_fire = 0.30 + 0.70 * (1 - ease_out((t - T_IN) / 1.8))
    out = screen(out, fire * (w_fire * side)[..., None])
    # 3) الصقر والحرف: الصورة كاملة تكبر من 55% إلى 100% ثم تقريب بطيء جداً
    grow = ease_out((t - T_IN) / (T_FULL - T_IN))
    scale = 0.55 + 0.45 * grow + 0.03 * max(0.0, t - T_HIT) / 3.6
    L, A = foreground(img, scale)
    hit = np.exp(-((t - T_HIT) / 0.2) ** 2)
    L = np.clip(L * (1 + 0.4 * hit), 0, 255)
    op = np.clip((t - T_IN) / 0.4, 0, 1)
    A3 = (A * op)[..., None]
    out = out * (1 - A3) + L * A3
    # 4) نار الانفجار الكاملة فوق الصقر في البداية ثم تخف (يخرج من النار)
    over = (1 - ease_out((t - T_IN) / (T_FULL + 0.3 - T_IN))) ** 1.4
    if over > 0.01:
        ft = T_IN + (t - T_IN) * 0.6
        out = screen(out, frames[min(int(round(ft * FPS)), n - 1)].astype(np.float32) * over)
    # 5) توهج + شرر
    bright = np.clip((out.max(2) - 170) / 85, 0, 1)[..., None]
    glow = cv2.GaussianBlur(out * bright, (0, 0), 20) * (0.25 + 0.5 * hit)
    out = screen(out, np.clip(glow, 0, 255))
    out = screen(out, np.clip(sparks.layer(t) * m, 0, 255))
    return np.clip(out, 0, 255)


def main(src, img_path, dst, *rest):
    frames = read_frames(src)
    n = len(frames)
    img = load_image(img_path)
    bg = background(img)
    sparks = Sparks()
    xx = np.arange(W, dtype=np.float32)
    side = np.tile(0.35 + 0.65 * np.clip(np.abs(xx - W / 2) / (W * 0.32), 0, 1), (H, 1))
    total = n / FPS + EXTEND
    if rest and rest[0] == "--preview":
        for t in [float(x) for x in rest[1].split(",")]:
            cv2.imwrite(f"{dst}_{t:.2f}.png", compose(t, frames, n, bg, img, sparks, side).astype(np.uint8))
        return
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24",
                            "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", src,
                            "-filter_complex", f"[1:a]apad=pad_dur={EXTEND},atrim=0:{total:.3f},"
                                               f"afade=t=out:st={total - 2.2:.3f}:d=2.2[a]",
                            "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-preset", "medium",
                            "-crf", "14", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                            "-movflags", "+faststart", dst], stdin=subprocess.PIPE)
    for k in range(int(round(total * FPS))):
        enc.stdin.write(compose(k / FPS, frames, n, bg, img, sparks, side).astype(np.uint8).tobytes())
        if k % 120 == 0:
            print(f"{k / FPS:5.1f}s / {total:.1f}s", flush=True)
    enc.stdin.close()
    enc.wait()
    print(f"✓ {dst}")


if __name__ == "__main__":
    main(*sys.argv[1:])
