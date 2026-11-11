"""أدوات مشتركة للسكربتات."""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_style(path=None):
    p = Path(path) if path else ROOT / "style.json"
    return json.loads(p.read_text(encoding="utf-8"))


def run(cmd, capture=False):
    print("▶", " ".join(str(c) for c in cmd)[:300])
    r = subprocess.run([str(c) for c in cmd], capture_output=capture, text=True)
    if r.returncode != 0:
        if capture:
            print(r.stderr[-3000:])
        raise SystemExit(f"فشل الأمر: {cmd[0]}")
    return r


def duration(path):
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=nw=1:nk=1", path], capture=True)
    return float(r.stdout.strip())


def video_size(path):
    r = run(["ffprobe", "-v", "error", "-select_streams", "v:0",
             "-show_entries", "stream=width,height", "-of", "csv=p=0", path], capture=True)
    w, h = r.stdout.strip().split(",")[:2]
    return int(w), int(h)
