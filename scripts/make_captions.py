"""تحويل التفريغ إلى كابشن متحرك (ASS) بستايل style.json.
كل سطر = مجموعة كلمات، والكلمة المنطوقة الآن تتلوّن وتكبر (pop).

الاستخدام:
    python3 scripts/make_captions.py work/transcript.json work/captions.ass
"""
import json
import re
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
    # اسم الخط كما يعرفه libass: "Tajawal" + Bold=-1 للوزن العادي/العريض،
    # و "Tajawal ExtraBold" / "Tajawal Black" للأوزان الأخرى (الاسم الخاطئ = خط بديل بصمت)
    weight = c.get("font_weight", "Bold")
    if weight in ("", "Regular", "Bold"):
        font, bold = c["font"], (-1 if weight == "Bold" else 0)
    else:
        font, bold = f'{c["font"]} {weight}', 0
    hi = ass_color(c["highlight_color"])
    kw = ass_color(c.get("keyword_color", c["highlight_color"]))
    pop, ms = c.get("pop_scale", 110), c.get("pop_ms", 120)
    mode = c.get("mode", "karaoke")          # karaoke = الكلمة الحالية تتلوّن | phrase = الجملة كاملة
    fade = c.get("fade_ms", 60)
    box = c.get("box", False)                # مربع خلف الكابشن
    border_style = 3 if box else 1
    outline_col = ass_color(c.get("box_color", "#0B1A3A")) if box else ass_color(c["outline_color"])
    outline = c.get("box_padding", 14) if box else c["outline"]
    header = style.get("header", {})

    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {out['width']}
PlayResY: {out['height']}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{font},{c['font_size']},{ass_color(c['primary_color'])},&H000000FF&,{outline_col},&H64000000&,{bold},0,0,0,100,100,0,0,{border_style},{outline},{c['shadow']},2,60,60,{c['position_from_bottom']},-1
Style: Name,{font},{c.get('title_size', 60)},&H00FFFFFF&,&H000000FF&,&H00000000&,&H78000000&,{bold},0,0,0,100,100,0,0,1,2,4,3,70,70,{c.get('title_from_bottom', 900)},-1
Style: Head,{font},{header.get('font_size', 44)},&H00FFFFFF&,&H000000FF&,&H00000000&,&H64000000&,{bold},0,0,0,100,100,0,0,1,2,1,{header.get('alignment', 9)},70,70,{header.get('margin_top', 110)},-1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

    def word_text(x):
        t = x["text"]
        if c.get("strip_punctuation", True):  # Whisper يضع نقطة بعد كل جملة
            t = t.rstrip(".")
        if c.get("uppercase_latin"):
            t = t.upper()
        # كلمة مفتاحية: تُكتب في التفريغ بين نجمتين *السكر* فتتلوّن دائماً
        m = re.match(r"^\*(.+)\*([.،,؟?!:]*)$", t)
        if m:
            return f"{{\\c{kw}}}{m.group(1)}{{\\r}}{m.group(2)}", True
        return t, False

    RLM = "\u200f"  # علامة اتجاه يمين←يسار حتى لا تنقلب الجملة إذا فيها كلمة إنجليزية
    lines = []
    if header.get("text") and words:
        lines.append(f"Dialogue: 1,{ts(0)},{ts(words[-1]['end'] + 1)},Head,,0,0,0,,{RLM}{header['text']}")
    data = json.load(open(src, encoding="utf-8"))
    for t in data.get("titles", []):  # اسم المتحدث أو عنوان جانبي
        sub = f"\\N{{\\fs{int(c.get('title_size', 60) * 0.65)}\\c&H00E6E6E6&}}{t['sub']}" if t.get("sub") else ""
        lines.append(f"Dialogue: 2,{ts(t['start'])},{ts(t['end'])},Name,,0,0,0,,"
                     f"{{\\fad(200,200)\\move(1040,{out['height'] - c.get('title_from_bottom', 900)},1010,"
                     f"{out['height'] - c.get('title_from_bottom', 900)},0,300)}}{RLM}{t['text']}{sub}")
    for g in group_words(words, c["words_per_line"], c["max_line_sec"]):
        if mode == "phrase":
            txt = " ".join(word_text(x)[0] for x in g)
            lines.append(f"Dialogue: 0,{ts(g[0]['start'])},{ts(g[-1]['end'] + 0.15)},Cap,,0,0,0,,"
                         f"{{\\fad({fade},0)}}{RLM}{txt}")
            continue
        for i, w in enumerate(g):
            start = w["start"] if i else g[0]["start"]
            end = g[i + 1]["start"] if i + 1 < len(g) else g[-1]["end"] + 0.15
            parts = []
            for j, x in enumerate(g):
                t, is_kw = word_text(x)
                if j == i and not is_kw:
                    t = (f"{{\\c{hi}\\t(0,{ms // 2},\\fscx{pop}\\fscy{pop})"
                         f"\\t({ms // 2},{ms},\\fscx100\\fscy100)}}{t}{{\\r}}")
                parts.append(t)
            intro = f"{{\\fad({fade},0)}}" if i == 0 else ""
            lines.append(f"Dialogue: 0,{ts(start)},{ts(end)},Cap,,0,0,0,,{intro}{RLM}{' '.join(parts)}")
    open(dst, "w", encoding="utf-8").write(head + "\n".join(lines) + "\n")
    print(f"✓ {len(lines)} حدث كابشن ← {dst}")


if __name__ == "__main__":
    main(*sys.argv[1:])
