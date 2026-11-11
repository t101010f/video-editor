"""يستخرج شعاراً ثابتاً من زاوية الفيديو الأصلي ويحوّله إلى بطاقة بيضاء بزوايا دائرية (PNG شفاف)
لوضعه في الفيديو العمودي عندما يضيع بقص الكادر.

الاستخدام:
    python3 scripts/logo_card.py Raw/clip.mp4 TIME X Y W H out.png [mask=x0,y0,x1,y1]
    (X Y W H بإحداثيات الفيديو الأصلي؛ mask منطقة تُبيَّض داخل القص لإزالة شيء من الخلفية)
"""
import subprocess
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def make_card(im, dst, mask=None, scale=2.2, radius=28):
    a = np.asarray(im.convert("RGB")).astype(np.float32)
    # 1) تسطيح الخلفية: تقدير الجدار محلياً ثم القسمة عليه ← أبيض متساوٍ
    lum = Image.fromarray(a.max(2).astype(np.uint8))
    bg = lum.filter(ImageFilter.MaxFilter(21)).filter(ImageFilter.GaussianBlur(10))
    a = np.clip(a / np.maximum(np.asarray(bg, np.float32)[..., None], 60) * 255 * 1.03, 0, 255)
    # 2) أي بكسل رمادي (بدون لون: جدار، ظل، إطار باب) ← أبيض تماماً. الشعارات ملوّنة فتبقى
    sat = a.max(2) - a.min(2)
    lum = a.mean(2)
    w = np.clip((lum - 80) / 60, 0, 1) * np.clip((38 - sat) / 18, 0, 1)
    a = a * (1 - w[..., None]) + 255 * w[..., None]
    if mask:
        x0, y0, x1, y1 = mask
        a[y0:y1, x0:x1] = 255
    im = Image.fromarray(a.astype(np.uint8))
    im = im.resize((int(im.width * scale), int(im.height * scale)), Image.LANCZOS)
    im = im.filter(ImageFilter.UnsharpMask(2, 60, 2))
    pad = 16
    W, H = im.width + 2 * pad, im.height + 2 * pad
    out = Image.new("RGBA", (W + 16, H + 16), (0, 0, 0, 0))
    sh = Image.new("L", out.size, 0)
    ImageDraw.Draw(sh).rounded_rectangle((8, 10, W + 8, H + 10), radius, fill=70)
    out.paste((0, 0, 0, 255), (0, 0), sh.filter(ImageFilter.GaussianBlur(6)))
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, W - 1, H - 1), radius, fill=255)
    card = Image.new("RGB", (W, H), (255, 255, 255))
    card.paste(im, (pad, pad))
    out.paste(card, (8, 8), m)
    out.save(dst)
    print(f"✓ {dst} {out.size}")


def main(video, t, x, y, w, h, dst, mask=None):
    tmp = dst + ".raw.png"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", t, "-i", video, "-frames:v", "1",
                    "-vf", f"crop={w}:{h}:{x}:{y}", tmp], check=True)
    m = tuple(int(v) for v in mask.split("=")[1].split(",")) if mask else None
    make_card(Image.open(tmp), dst, m)


if __name__ == "__main__":
    main(*sys.argv[1:])
