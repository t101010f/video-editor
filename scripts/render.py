"""التصدير النهائي: ضبط القياس (9:16 افتراضياً) + حرق الكابشن + توحيد مستوى الصوت.

الاستخدام:
    python3 scripts/render.py work/cut.mp4 Exports/out.mp4 [work/captions.ass]
"""
import sys
from common import load_style, run, ROOT


def main(src, dst, ass=None, style_path=None):
    o = load_style(style_path)["output"]
    w, h = o["width"], o["height"]
    # يملأ الإطار ويقص الزائد (مناسب للريلز). للفيديو الأفقي داخل إطار عمودي عدّل هنا.
    vf = f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},setsar=1,fps={o['fps']}"
    if ass:
        fonts = (ROOT / "fonts").as_posix()
        vf += f",ass={ass}:fontsdir={fonts}"
    af = f"loudnorm=I={o['loudness_lufs']}:TP=-1.5:LRA=11"
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-stats", "-i", src,
         "-vf", vf, "-af", af, "-c:v", "libx264", "-preset", o["preset"], "-crf", o["crf"],
         "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
         "-movflags", "+faststart", dst])
    print(f"✓ تم التصدير ← {dst}")


if __name__ == "__main__":
    main(*sys.argv[1:])
