"""قص فترات الصمت من الفيديو.

الاستخدام:
    python3 scripts/cut_silence.py Raw/clip.mp4 work/cut.mp4
"""
import re
import sys
import tempfile
from common import load_style, run, duration, video_size


def detect_silences(src, db, min_sec):
    r = run(["ffmpeg", "-hide_banner", "-nostats", "-i", src, "-af",
             f"silencedetect=noise={db}dB:d={min_sec}", "-f", "null", "-"], capture=True)
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)]
    return list(zip(starts, ends + [None] * (len(starts) - len(ends))))


def keep_segments(silences, total, pad):
    keep, cur = [], 0.0
    for s, e in silences:
        e = total if e is None else e
        seg_end = min(total, s + pad)
        if seg_end - cur > 0.05:
            keep.append((cur, seg_end))
        cur = max(cur, e - pad)
    if total - cur > 0.05:
        keep.append((cur, total))
    return keep


def main(src, dst, style_path=None):
    cfg = load_style(style_path)["cut"]
    total = duration(src)
    if not cfg.get("enabled", True):
        run(["ffmpeg", "-y", "-hide_banner", "-i", src, "-c", "copy", dst])
        return
    sil = detect_silences(src, cfg["silence_db"], cfg["min_silence_sec"])
    segs = keep_segments(sil, total, cfg["keep_padding_sec"])
    kept = sum(e - s for s, e in segs)
    print(f"المدة الأصلية {total:.1f}ث ← بعد القص {kept:.1f}ث ({len(segs)} مقطع)")

    # زوم قفزة (punch-in) بأسلوب المراجع: الكادر واسع معظم الوقت، وعلى قصّة بعد
    # zoom_wide_min ثانية ينتقل لقطة قريبة يثبت عليها zoom_hold ثانية تقريباً ثم يرجع واسعاً
    z = float(cfg.get("punch_in_zoom", 1.0))
    wide_min = float(cfg.get("zoom_wide_min", 8.0))
    hold = float(cfg.get("zoom_hold", 2.5))
    w, h = video_size(src)
    # نقص منتصف الكادر (أعلى قليلاً حيث الوجه) ثم نرجّعه لنفس المقاس (concat يشترط مقاساً واحداً)
    zoom = (f",crop=iw/{z}:ih/{z}:(iw-iw/{z})/2:(ih-ih/{z})*0.35,scale={w}:{h},setsar=1"
            if z > 1.0 else ",setsar=1")
    zoomed, state_t, flags = False, 0.0, []
    for i, (s, e) in enumerate(segs):
        if z > 1.0 and i > 0:
            if not zoomed and state_t >= wide_min:
                zoomed, state_t = True, 0.0
            elif zoomed and state_t >= hold:
                zoomed, state_t = False, 0.0
        flags.append(zoomed)
        state_t += e - s
    if z > 1.0:
        print(f"لقطات قريبة: {sum(flags)} من {len(segs)} مقطع")
    parts = []
    for i, (s, e) in enumerate(segs):
        zf = zoom if flags[i] else ",setsar=1"
        parts.append(f"[0:v]trim={s:.3f}:{e:.3f},setpts=PTS-STARTPTS{zf}[v{i}];"
                     f"[0:a]atrim={s:.3f}:{e:.3f},asetpts=PTS-STARTPTS[a{i}];")
    concat = "".join(f"[v{i}][a{i}]" for i in range(len(segs)))
    graph = "".join(parts) + f"{concat}concat=n={len(segs)}:v=1:a=1[v][a]"
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
        f.write(graph)
        script = f.name
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", src,
         "-filter_complex_script", script, "-map", "[v]", "-map", "[a]",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "10",  # ملف وسيط: شبه بدون فقد
         "-c:a", "aac", "-b:a", "192k", dst])


if __name__ == "__main__":
    main(*sys.argv[1:])
