"""فصل الصقر وحرف T عن خلفية الصورة إلى 3 طبقات (جناح أيسر، جناح أيمن، الجسم+الحرف) لتحريكها.

الاستخدام:
    pip install --break-system-packages "rembg[cpu]"
    python3 scripts/fire_cutout.py Raw/falcon_T.jpg work/fire/asset

- الجسم والحرف: إزالة خلفية بالذكاء الاصطناعي (rembg / isnet-general-use) + مضلعات.
- الجناحان: مضلعات يدوية (الذكاء الاصطناعي يحذفهما لأن لونهما قريب من النار)، والفراغات السوداء بين الريش تصير شفافة.
- المضلعات مكتوبة لهذه الصورة تحديداً (1040×1373). لصورة أخرى: ارسم شبكة إحداثيات واقرأها وعدّل النقاط.
"""
import sys

import cv2
import numpy as np


def main(src, out_dir):
    from rembg import new_session, remove
    from PIL import Image
    im = cv2.imread(src)
    h, w = im.shape[:2]
    isn = np.asarray(remove(Image.open(src), session=new_session("isnet-general-use")))[..., 3] / 255.0

    def poly(pts):
        m = np.zeros((h, w), np.float32)
        cv2.fillPoly(m, [np.array(pts, np.int32)], 1)
        return m

    def mir(pts):
        return [(w - 1 - x, y) for x, y in pts]

    wing_l = [(0, 288), (150, 282), (300, 320), (400, 400), (440, 470), (430, 620), (380, 740), (300, 790),
              (200, 790), (110, 720), (30, 640), (0, 610)]
    diag = [(285, 815), (420, 790), (440, 1070), (290, 1050)]
    core = np.maximum.reduce([poly([(190, 262), (865, 262), (865, 510), (190, 510)]),
                              poly([(330, 480), (715, 480), (715, 1085), (330, 1085)]),
                              poly(diag), poly(mir(diag))])
    yy, xx = np.mgrid[0:h, 0:w]
    core = np.maximum(core, (((xx - 525) / 155) ** 2 + ((yy - 650) / 270) ** 2 <= 1).astype(np.float32))
    dark = np.clip((im.max(2).astype(np.float32) - 28) / 40, 0, 1)
    soft = lambda m, s: cv2.GaussianBlur(m, (0, 0), s)
    fade = np.clip(np.minimum(xx, w - 1 - xx) / 120, 0, 1) ** 1.3
    layers = {"wingL": soft(poly(wing_l), 10) * dark * fade,
              "wingR": soft(poly(mir(wing_l)), 10) * dark * fade,
              "core": np.maximum(soft(core, 6) * np.maximum(dark, isn), isn ** 0.6)}
    for name, a in layers.items():
        cv2.imwrite(f"{out_dir}/{name}.png", np.dstack([im, (np.clip(a, 0, 1) * 255).astype(np.uint8)]))
        print(f"✓ {out_dir}/{name}.png")


if __name__ == "__main__":
    main(*sys.argv[1:])
