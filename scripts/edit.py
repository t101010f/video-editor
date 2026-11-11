"""المونتاج الكامل بأمر واحد: قص الصمت ← تفريغ ← كابشن ← تصدير.

الاستخدام:
    python3 scripts/edit.py Raw/clip.mp4            # النتيجة في Exports/clip_edited.mp4
    python3 scripts/edit.py Raw/clip.mp4 --no-captions
    python3 scripts/edit.py Raw/clip.mp4 --no-cut
    python3 scripts/edit.py Raw/clip.mp4 --style styles/infographic.json
"""
import argparse
import json
from pathlib import Path

import cut_silence
import make_captions
import render
import transcribe
from common import ROOT, load_style


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("--no-cut", action="store_true")
    ap.add_argument("--no-captions", action="store_true")
    ap.add_argument("--transcript", help="استخدم تفريغاً جاهزاً (json) بدل Whisper")
    ap.add_argument("--style", help="ملف ستايل بديل")
    a = ap.parse_args()

    src = Path(a.src)
    name = src.stem
    work = ROOT / "work" / name
    work.mkdir(parents=True, exist_ok=True)
    style = load_style(a.style)
    style_path = a.style or str(ROOT / "style.json")

    if a.no_cut:
        style["cut"]["enabled"] = False
        style_path = str(work / "style.json")
        json.dump(style, open(style_path, "w", encoding="utf-8"), ensure_ascii=False)

    cut = work / "cut.mp4"
    cut_silence.main(str(src), str(cut), style_path)

    ass = None
    if not a.no_captions and style["captions"].get("enabled", True):
        tr = Path(a.transcript) if a.transcript else work / "transcript.json"
        if not a.transcript:
            transcribe.main(str(cut), str(tr), style_path)
        ass = work / "captions.ass"
        make_captions.main(str(tr), str(ass), style_path)

    out = ROOT / "Exports" / f"{name}_edited.mp4"
    render.main(str(cut), str(out), str(ass) if ass else None, style_path)


if __name__ == "__main__":
    main()
