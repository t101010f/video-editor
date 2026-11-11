"""مونتاج "الصقر وحرف T يخرجون من النار": يستبدل الشعار في نهاية فيديو انفجار النار بصورة.

الاستخدام:
    python3 scripts/fire_reveal.py Raw/fire.mp4 Raw/falcon_T.jpg Exports/fire_falcon.mp4 [--preview t1,t2,...]

الفكرة (الأزمنة بالثواني من الفيديو الأصلي 1280×720 / 60fps):
  0 → 7.35      الأصل كما هو (خيوط النار، الدخان، الانفجار)
  7.35 → 8.9    الصقر يكبر من 60% إلى 100% داخل النار، ونار الانفجار (بالتصوير البطيء) مدموجة فوقه وتخف
  8.5 →         مكان الكلمة الأصلية يُستبدل بلوحة نظيفة (inpaint) فلا يظهر أي حرف
  9.5           ضربة الصوت الأصلية = وميض توهج على الصقر
  9.5 → النهاية  تقريب بطيء + توهج حلقة النار، واللقطة الأخيرة ممدودة EXTEND ثانية (ذهاب وإياب)
"""
import subprocess
import sys

import cv2
import numpy as np

W, H, FPS = 1280, 720, 60
T_IN, T_FULL, T_HIT = 7.35, 8.9, 9.5
EXTEND = 2.5
WORD = (430, 200, 855, 476)          # x0,y0,x1,y1 منطقة الكلمة الأصلية
CENTER = (640, 318)                   # مكان مركز الصقر في الفيديو
SCALE = 0.55                          # حجم الصورة النهائي بالنسبة لأصلها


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


def falcon_asset(path):
    img = cv2.imread(path).astype(np.float32)
    h, w = img.shape[:2]
    img[h - 80:, w - 130:] = 0                                     # إزالة "#11"
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    # قناع دائري ناعم حول حلقة النار
    r = np.hypot(xx - 520, yy - 690)
    radial = np.clip((600 - r) / 160, 0, 1)
    # تلاشي ناعم عند حواف الصورة (الجناحان مقصوصان في الأصل)
    edge = np.clip(np.minimum(xx, w - 1 - xx) / 110, 0, 1) * np.clip(np.minimum(yy, h - 1 - yy) / 110, 0, 1)
    # قلب معتم صغير لجسم الصقر وساق T فقط (تفاصيلها الداكنة تبقى ظاهرة)
    core = np.clip((1.0 - np.hypot((xx - 520) / 170, (yy - 720) / 400)) / 0.15, 0, 1)
    lum = img.max(2)
    # الخلفية السوداء داخل الحلقة تصير شفافة فيظهر دخان الفيديو خلفها
    alpha = radial * edge * np.maximum(core, np.clip((lum - 22) / 45, 0, 1) ** 0.8)
    # الأجزاء المضيئة (النار والذهب) لتوهج الحلقة
    bright = np.clip((lum - 150) / 105, 0, 1)
    return img, alpha, bright


def clean_plate(frame):
    m = np.zeros((H, W), np.uint8)
    x0, y0, x1, y1 = WORD
    m[y0:y1, x0:x1] = 255
    plate = cv2.inpaint(frame, m, 9, cv2.INPAINT_TELEA)
    plate = (cv2.GaussianBlur(plate, (0, 0), 6) * 0.5 + plate * 0.5) * 0.72  # أغمق قليلاً ليبرز الصقر
    feather = cv2.GaussianBlur(m.astype(np.float32) / 255, (0, 0), 14)[..., None]
    return plate.astype(np.float32), feather


def ease_out(x):
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


def place(img, alpha, bright, scale):
    s = SCALE * scale
    im = cv2.resize(img, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    a = cv2.resize(alpha, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    b = cv2.resize(bright, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    # نقطة الارتكاز في الصورة الأصلية (مركز الصقر/T) ← CENTER
    ax, ay = 520 * s, 660 * s
    ox, oy = int(round(CENTER[0] - ax)), int(round(CENTER[1] - ay))
    L = np.zeros((H, W, 3), np.float32); A = np.zeros((H, W), np.float32); B = np.zeros((H, W), np.float32)
    x0, y0 = max(ox, 0), max(oy, 0)
    x1, y1 = min(ox + im.shape[1], W), min(oy + im.shape[0], H)
    sx0, sy0 = x0 - ox, y0 - oy
    L[y0:y1, x0:x1] = im[sy0:sy0 + y1 - y0, sx0:sx0 + x1 - x0]
    A[y0:y1, x0:x1] = a[sy0:sy0 + y1 - y0, sx0:sx0 + x1 - x0]
    B[y0:y1, x0:x1] = b[sy0:sy0 + y1 - y0, sx0:sx0 + x1 - x0]
    return L, A, B


def screen(a, b):
    return 255 - (255 - a) * (255 - b) / 255


def compose(t, frames, n_orig, plate, feather, asset, rng):
    img, alpha, bright = asset
    # 1) الخلفية: الأصل، أو ذهاب وإياب على آخر ثانية للتمديد
    i = int(round(t * FPS))
    if i >= n_orig:
        k = i - n_orig
        loop = 20  # آخر ثلث ثانية فقط: وهج الأفق ثابت فيه
        ph = k % (2 * loop)
        i = n_orig - 1 - (ph if ph < loop else 2 * loop - ph)
    base = frames[min(i, n_orig - 1)].astype(np.float32)
    if t < T_IN:
        return base
    # 2) إخفاء الكلمة الأصلية
    wgt = np.clip((t - 8.45) / 0.3, 0, 1)
    if wgt > 0:
        base = base * (1 - feather * wgt) + plate * feather * wgt
    # 3) الصقر: يكبر من 60% إلى 100% ثم تقريب بطيء جداً
    grow = ease_out((t - T_IN) / (T_FULL - T_IN))
    scale = 0.6 + 0.4 * grow + 0.035 * max(0.0, t - T_HIT) / 3.5
    L, A, B = place(img, alpha, bright, scale)
    op = np.clip((t - T_IN) / 0.35, 0, 1)
    # وميض عند الضربة + توهج متذبذب للحلقة
    hit = np.exp(-((t - T_HIT) / 0.18) ** 2)
    flick = 1 + 0.06 * np.sin(t * 9.1) + 0.04 * np.sin(t * 23.7 + 1.3) + 0.03 * rng.standard_normal()
    gain = 1 + 0.45 * hit + (flick - 1) * B * (t > T_FULL)
    L = np.clip(L * (gain if np.isscalar(gain) else gain[..., None]), 0, 255)
    A3 = (A * op)[..., None]
    out = base * (1 - A3) + L * A3
    # توهج (bloom) خفيف حول الأجزاء المضيئة
    glow = cv2.GaussianBlur(L * (B * op)[..., None], (0, 0), 18) * (0.35 + 0.6 * hit)
    out = screen(out, np.clip(glow, 0, 255))
    # 4) نار الانفجار بالتصوير البطيء فوق الصقر وتخف تدريجياً (يخرج من النار)
    if t < T_FULL + 0.35:
        ft = T_IN + (t - T_IN) * 0.72
        fire = frames[min(int(round(ft * FPS)), n_orig - 1)].astype(np.float32)
        w_fire = (1 - ease_out((t - T_IN) / (T_FULL + 0.35 - T_IN))) ** 1.3
        out = screen(out, fire * w_fire)
    return np.clip(out, 0, 255)


def main(src, img_path, dst, *rest):
    frames = read_frames(src)
    n = len(frames)
    plate, feather = clean_plate(frames[-1])
    asset = falcon_asset(img_path)
    rng = np.random.default_rng(7)
    total = n / FPS + EXTEND
    if rest and rest[0] == "--preview":
        for t in [float(x) for x in rest[1].split(",")]:
            cv2.imwrite(f"{dst}_{t:.2f}.png", compose(t, frames, n, plate, feather, asset, rng).astype(np.uint8))
        return
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24",
                            "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", src,
                            "-filter_complex", f"[1:a]apad=pad_dur={EXTEND},atrim=0:{total:.3f},"
                                               f"afade=t=out:st={total - 2.2:.3f}:d=2.2[a]",
                            "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-preset", "medium",
                            "-crf", "14", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                            "-movflags", "+faststart", dst], stdin=subprocess.PIPE)
    for k in range(int(round(total * FPS))):
        enc.stdin.write(compose(k / FPS, frames, n, plate, feather, asset, rng).astype(np.uint8).tobytes())
        if k % 120 == 0:
            print(f"{k / FPS:5.1f}s / {total:.1f}s", flush=True)
    enc.stdin.close()
    enc.wait()
    print(f"✓ {dst}")


if __name__ == "__main__":
    main(*sys.argv[1:])
