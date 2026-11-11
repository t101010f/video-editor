"""تفريغ الكلام إلى نص بتوقيت كل كلمة (Whisper محلي، بدون حساب).

الاستخدام:
    python3 scripts/transcribe.py work/cut.mp4 work/transcript.json

يحتاج السماح بالدومين huggingface.co (و *.hf.co) لتحميل النموذج أول مرة.
"""
import json
import subprocess
import sys
from common import load_style


def main(src, dst, style_path=None):
    style = load_style(style_path)
    t = style.get("transcribe", {})
    lang = style["captions"].get("language", "ar")
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        raise SystemExit("faster-whisper غير مثبت — شغّل: bash setup.sh")
    try:
        model = WhisperModel(t.get("model", "small"), device="cpu", compute_type="int8")
    except Exception as e:  # غالباً حجب الشبكة
        raise SystemExit(
            "تعذّر تحميل نموذج Whisper. الحل: من claude.ai في المتصفح ← Settings ← Capabilities "
            "أضف الدومينات huggingface.co و *.hf.co ثم ابدأ جلسة جديدة.\n" + str(e)[:300])
    # نستخرج الصوت بـ FFmpeg مباشرة (أثبت من مكتبة av التي تتغير إصداراتها)
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-f", "s16le", "-ac", "1",
                          "-ar", "16000", "-"], capture_output=True, check=True).stdout
    audio = np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0
    segments, info = model.transcribe(audio, language=lang, word_timestamps=True,
                                      beam_size=t.get("beam_size", 5), vad_filter=True)
    words = []
    for seg in segments:
        for w in seg.words or []:
            txt = w.word.strip()
            if txt:
                words.append({"text": txt, "start": round(w.start, 3), "end": round(w.end, 3)})
        print(f"[{seg.start:6.1f}] {seg.text.strip()}")
    json.dump({"language": info.language, "words": words}, open(dst, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(f"✓ {len(words)} كلمة ← {dst}")


if __name__ == "__main__":
    main(*sys.argv[1:])
