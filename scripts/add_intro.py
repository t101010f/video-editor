"""يضيف بطاقة عنوان (من Remotion) في بداية الفيديو.

الاستخدام:
    python3 scripts/add_intro.py Exports/clip_edited.mp4 "العنوان" "سطر فرعي" Exports/clip_final.mp4
"""
import json
import subprocess
import sys
from common import ROOT, load_style, run, video_size


def main(src, title, subtitle, dst):
    o = load_style()["output"]
    accent = load_style()["captions"]["highlight_color"]
    motion = ROOT / "motion"
    intro = motion / "out" / "intro.mp4"
    props = json.dumps({"title": title, "subtitle": subtitle, "accent": accent}, ensure_ascii=False)
    r = subprocess.run(["npx", "remotion", "render", "src/index.ts", "TitleCard", str(intro),
                        f"--props={props}"], cwd=motion)
    if r.returncode:
        raise SystemExit("فشل رندر بطاقة العنوان")
    w, h = video_size(src)
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
         "-i", intro, "-f", "lavfi", "-t", "3", "-i", "anullsrc=r=48000:cl=stereo", "-i", src,
         "-filter_complex",
         f"[0:v]scale={w}:{h},setsar=1,fps={o['fps']}[iv];[2:v]setsar=1,fps={o['fps']}[mv];"
         f"[1:a]atrim=0:2.5[ia];[iv][ia][mv][2:a]concat=n=2:v=1:a=1[v][a]",
         "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", o["preset"], "-crf", o["crf"],
         "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", dst])
    print(f"✓ ← {dst}")


if __name__ == "__main__":
    main(*sys.argv[1:])
