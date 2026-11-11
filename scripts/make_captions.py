"""تحويل التفريغ إلى كابشن متحرك (ASS) بستايل style.json.
كل سطر = مجموعة كلمات، والكلمة المنطوقة الآن تتلوّن وتكبر (pop).

الاستخدام:
    python3 scripts/make_captions.py work/transcript.json work/captions.ass
"""
import json
import sys
from common import load_style


def ass_color(hex_color):
    h = hex_color.lstrip("#")
    r, g, b = h[0:2], h[2:4], h[4:6]
    return f"&H00{b}{g}{r}&".upper()


def ts(sec):
    sec = max(0.0, sec)
    h = int(sec // 3600); m = int(sec % 3600 // 60); s = sec % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def group_words(words, n, max_sec):
    groups, cur = [], []
    for w in words:
        if cur and (len(cur) >= n or w["end"] - cur[0]["start"] > max_sec
                    or w["start"] - cur[-1]["end"] > 0.6):
            groups.append(cur); cur = []
        cur.append(w)
        if w["text"][-1:] in ".!?،؟":
            groups.append(cur); cur = []
    if cur:
        groups.append(cur)
    return groups


def main(src, dst, style_path=None):
    style = load_style(style_path)
    c, out = style["captions"], style["output"]
    words = json.load(open(src, encoding="utf-8"))["words"]
    font = f'{c["font"]} {c.get("font_weight", "")}'.strip()
    hi = ass_color(c["highlight_color"])
    pop, ms = c.get("pop_scale", 110), c.get("pop_ms", 120)

    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {out['width']}
PlayResY: {out['height']}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{font},{c['font_size']},{ass_color(c['primary_color'])},&H000000FF&,{ass_color(c['outline_color'])},&H64000000&,0,0,0,0,100,100,0,0,1,{c['outline']},{c['shadow']},2,60,60,{c['position_from_bottom']},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []
    for g in group_words(words, c["words_per_line"], c["max_line_sec"]):
        for i, w in enumerate(g):
            start = w["start"] if i else g[0]["start"]
            end = g[i + 1]["start"] if i + 1 < len(g) else g[-1]["end"] + 0.15
            parts = []
            for j, x in enumerate(g):
                t = x["text"].upper() if c.get("uppercase_latin") else x["text"]
                if j == i:
                    t = (f"{{\\c{hi}\\t(0,{ms // 2},\\fscx{pop}\\fscy{pop})"
                         f"\\t({ms // 2},{ms},\\fscx100\\fscy100)}}{t}{{\\r}}")
                parts.append(t)
            intro = "{\\fad(60,0)}" if i == 0 else ""
            lines.append(f"Dialogue: 0,{ts(start)},{ts(end)},Cap,,0,0,0,,{intro}{' '.join(parts)}")
    open(dst, "w", encoding="utf-8").write(head + "\n".join(lines) + "\n")
    print(f"✓ {len(lines)} حدث كابشن ← {dst}")


if __name__ == "__main__":
    main(*sys.argv[1:])
