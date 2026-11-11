"""التصدير النهائي: ضبط القياس (9:16 افتراضياً) + حرق الكابشن + توحيد مستوى الصوت.

الاستخدام:
    python3 scripts/render.py work/cut.mp4 Exports/out.mp4 [work/captions.ass]
"""
import sys
from pathlib import Path
from common import load_style, run, ROOT


def check_fonts(src, vf, ass):
    """يتأكد أن الكابشن يستخدم خطوط مجلد fonts/ فعلاً وليس خطاً بديلاً من النظام."""
    import re
    import subprocess
    # نفحص عند أول سطر كابشن (قبله لا يُختار أي خط)
    m = re.search(r"^Dialogue: \d+,(\d+):(\d+):([\d.]+)", open(ass, encoding="utf-8").read(), re.M)
    t = int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3]) + 0.2 if m else 0
    r = subprocess.run(["ffmpeg", "-v", "verbose", "-i", src, "-ss", str(t), "-frames:v", "1", "-vf", vf,
                        "-f", "null", "-"], capture_output=True, text=True)
    picked = set(re.findall(r"fontselect: \(([^)]*)\) -> ([^,]+)", r.stderr))
    local = {p.stem for p in (ROOT / "fonts").glob("*.ttf")}
    bad = [(want, got) for want, got in picked if Path(got).stem not in local and got not in local]
    if bad:
        print("⚠ تحذير: الخط المطلوب غير موجود، استُخدم خط بديل:", bad)
    elif picked:
        print("✓ الخط:", ", ".join(sorted({Path(g).stem for _, g in picked})))


def main(src, dst, ass=None, style_path=None):
    o = load_style(style_path)["output"]
    w, h = o["width"], o["height"]
    # يملأ الإطار ويقص الزائد (مناسب للريلز). للفيديو الأفقي داخل إطار عمودي عدّل هنا.
    vf = f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},setsar=1,fps={o['fps']}"
    if ass:
        fonts = (ROOT / "fonts").as_posix()
        vf += f",ass={ass}:fontsdir={fonts}"
    if ass:
        check_fonts(src, vf, ass)
    af = f"loudnorm=I={o['loudness_lufs']}:TP=-1.5:LRA=11"
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-stats", "-i", src,
         "-vf", vf, "-af", af, "-c:v", "libx264", "-preset", o["preset"], "-crf", o["crf"],
         "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
         "-movflags", "+faststart", dst])
    print(f"✓ تم التصدير ← {dst}")


if __name__ == "__main__":
    main(*sys.argv[1:])
