#!/usr/bin/env python3
"""يولّد index.html لموشن «أنواع الأشعة» (ستايل 7) من بيانات المشاهد المضبوطة على توقيت التعليق الصوتي."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))

VO_END = 55.88
TOTAL = 58.6

ICONS = {
 # أشعة سينية: صورة صدر (عمود فقري + أضلاع)
 "xray": '''<rect x="60" y="20" width="280" height="260" rx="14" class="dim"/>
  <path d="M200 40 V260" class="th"/>
  <path d="M195 70 C150 70 115 85 100 115 M205 70 C250 70 285 85 300 115"/>
  <path d="M195 100 C145 100 110 118 96 150 M205 100 C255 100 290 118 304 150"/>
  <path d="M195 130 C142 130 108 150 96 185 M205 130 C258 130 292 150 304 185"/>
  <path d="M195 160 C145 160 112 180 104 215 M205 160 C255 160 288 180 296 215"/>
  <path d="M195 190 C150 190 122 208 116 240 M205 190 C250 190 278 208 284 240"/>
  <path d="M150 40 C170 52 185 56 195 56 M250 40 C230 52 215 56 205 56" class="r"/>''',
 # أشعة صوتية: مجس + حزمة مروحية
 "us": '''<path d="M170 20 h60 v50 c0 14 -10 22 -30 22 c-20 0 -30 -8 -30 -22 z"/>
  <path d="M188 20 v-12 h24 v12"/>
  <path d="M200 92 L90 260 M200 92 L310 260" class="dim"/>
  <path d="M130 200 A100 100 0 0 0 270 200" class="r"/>
  <path d="M112 228 A130 130 0 0 0 288 228" class="r"/>
  <path d="M150 172 A70 70 0 0 0 250 172" class="r"/>
  <ellipse cx="200" cy="215" rx="28" ry="18"/>''',
 # أشعة مقطعية: حلقة الجهاز + السرير
 "ct": '''<circle cx="200" cy="140" r="115"/>
  <circle cx="200" cy="140" r="62"/>
  <circle cx="200" cy="140" r="88" class="r dash"/>
  <path d="M40 210 h320 M70 210 v40 M330 210 v40" />
  <rect x="120" y="186" width="200" height="22" rx="8" class="dim"/>''',
 # رنين مغناطيسي: جسم الجهاز + النفق + خطوط المجال
 "mri": '''<rect x="80" y="30" width="240" height="200" rx="40"/>
  <circle cx="200" cy="130" r="58"/>
  <path d="M110 70 C60 100 60 160 110 190 M290 70 C340 100 340 160 290 190" class="r"/>
  <path d="M95 50 C25 95 25 165 95 210 M305 50 C375 95 375 165 305 210" class="r dim"/>
  <path d="M30 250 h340 M60 250 v30 M340 250 v30"/>
  <rect x="140" y="160" width="180" height="20" rx="8" class="dim"/>''',
}

# كل جهاز: البداية، العنوان، السنة، عدّاد، الوصف (جمل بتوقيتها)، الاستخدامات
DEVICES = [
 dict(id="x", icon="xray", start=2.30, title="الأشعة السينية", t_title=2.36, year=1895, yfrom=1800, t_year=4.08, ylabel="",
      desc=[("أشعة تخترق الجسم،", 6.27, False), ("فتظهر العظام بيضاء في الصورة", 7.88, False)],
      t_uses=10.16, uses=[("أشعة الصدر", 11.06), ("كشف الكسور", 12.04), ("أشعة الأسنان", 13.02)]),
 dict(id="u", icon="us", start=14.20, title="الأشعة الصوتية", t_title=14.28, year=1950, yfrom=1895, t_year=16.22, ylabel="الخمسينات",
      desc=[("موجات صوتية عالية التردد", 17.02, False), ("ترتد من الأعضاء وتكوّن صورة،", 19.54, False), ("بدون أشعة", 22.02, True)],
      t_uses=22.96, uses=[("متابعة الحمل", 24.00), ("فحص البطن", 25.06), ("تصوير القلب", 26.04)]),
 dict(id="c", icon="ct", start=27.02, title="الأشعة المقطعية", t_title=27.10, year=1971, yfrom=1950, t_year=29.36, ylabel="",
      desc=[("أشعة سينية من زوايا كثيرة،", 31.46, False), ("والكمبيوتر يحوّلها لشرائح مقطعية للجسم", 34.06, False)],
      t_uses=37.64, uses=[("إصابات الرأس", 38.68), ("الجلطات", 39.64), ("فحص الصدر والبطن", 40.40)]),
 dict(id="m", icon="mri", start=41.86, title="الرنين المغناطيسي", t_title=41.94, year=1977, yfrom=1971, t_year=44.10, ylabel="",
      desc=[("مغناطيس قوي وموجات راديو", 46.34, False), ("تعطي صور دقيقة للأنسجة،", 48.64, False), ("بدون أشعة", 50.82, True)],
      t_uses=51.74, uses=[("الدماغ", 53.14), ("العمود الفقري", 53.74), ("المفاصل", 54.78)]),
]

scenes_html, js, audio = [], [], []
def A(id_, src, start, dur, vol, track):
    audio.append(f'<audio id="{id_}" class="clip" src="assets/sfx/{src}" data-start="{start:.2f}" data-duration="{dur:.2f}" data-track-index="{track}" data-volume="{vol}"></audio>')

# مشهد الافتتاح
scenes_html.append('''<div id="s0" class="scene clip" data-start="0" data-duration="2.3" data-track-index="1">
  <div class="line"><span class="w lg" id="h1">كيف</span><span class="w lg" id="h2">صرنا</span><span class="w lg" id="h3">نشوف</span></div>
  <div class="line"><span class="w xl" id="h4">داخل</span><span class="w xl red" id="h5">الجسم؟</span></div>
  <div class="bar" id="h6"></div></div>''')
js.append('''up("#h1",0.0,.4); up("#h2",0.25,.4); up("#h3",0.6,.4);
tl.fromTo("#h4",{scale:1.5,opacity:0},{scale:1,opacity:1,duration:.3,ease:"power4.out"},1.0);
tl.fromTo("#h5",{scale:1.5,opacity:0},{scale:1,opacity:1,duration:.3,ease:"power4.out"},1.40);
tl.fromTo("#h6",{scaleX:0},{scaleX:1,duration:.35,ease:"power3.out"},1.45);
tl.fromTo("#s0",{x:0},{x:12,duration:.05,yoyo:true,repeat:5,ease:"none"},1.42);
tl.to("#s0",{opacity:0,duration:.2},2.08);''')
A("a_riser", "riser.wav", 0, 1.45, 0.45, 10)
A("a_imp0", "impact1.wav", 1.28, 1.0, 0.55, 11)

wipe_times = []
for i, d in enumerate(DEVICES):
    end = DEVICES[i+1]["start"] if i+1 < len(DEVICES) else VO_END
    dur = end - d["start"]; s = d["start"]; k = d["id"]
    wipe_times.append(s)
    desc = "".join(f'<div class="line dl"><span class="w desc{" red" if red else ""}" id="{k}d{j}">{txt}</span></div>' for j,(txt,_,red) in enumerate(d["desc"]))
    chips = "".join(f'<span class="chip" id="{k}u{j}">{u}</span>' for j,(u,_) in enumerate(d["uses"]))
    ylab = f'<span class="ylab" id="{k}yl">{d["ylabel"]}</span>' if d["ylabel"] else ""
    scenes_html.append(f'''<div id="s{k}" class="scene dev clip" data-start="{s:.2f}" data-duration="{dur:.2f}" data-track-index="1">
  <div data-layout-allow-overflow class="bignum" id="{k}n">0{i+1}</div>
  <div class="line"><span class="w lg" id="{k}t">{d["title"]}</span></div>
  <div class="yrow"><span class="year" id="{k}y">{d["yfrom"]}</span>{ylab}</div>
  <div class="frame" id="{k}f"><svg viewBox="0 0 400 290" id="{k}i">{ICONS[d["icon"]]}</svg></div>
  <div class="descbox">{desc}</div>
  <div class="uses"><span class="ulab" id="{k}ul">تستخدم في</span><div class="chips">{chips}</div></div>
</div>''')
    j = []
    j.append(f'tl.fromTo("#{k}n",{{opacity:0,x:60}},{{opacity:1,x:0,duration:1,ease:"power2.out"}},{s+.05:.2f});')
    j.append(f'up("#{k}t",{d["t_title"]+.05:.2f},.5);')
    j.append(f'tl.fromTo("#{k}y",{{opacity:0}},{{opacity:.35,duration:.3}},{d["t_title"]+.3:.2f});')
    j.append(f'counter("#{k}y",{d["yfrom"]},{d["year"]},{d["t_year"]-1.0:.2f},1.0);')
    j.append(f'tl.to("#{k}y",{{opacity:1,duration:.15}},{d["t_year"]-.1:.2f});')
    j.append(f'tl.fromTo("#{k}y",{{scale:1}},{{scale:1.12,duration:.18,yoyo:true,repeat:1,ease:"power2.out"}},{d["t_year"]:.2f});')
    if d["ylabel"]:
        j.append(f'up("#{k}yl",{d["t_year"]:.2f},.4);')
    j.append(f'tl.fromTo("#{k}f",{{opacity:0,y:60,scale:.92}},{{opacity:1,y:0,scale:1,duration:.7,ease:"power3.out"}},{d["t_title"]+.35:.2f});')
    j.append(f'tl.fromTo("#{k}i",{{scale:1}},{{scale:1.08,duration:{dur-0.6:.2f},ease:"none"}},{d["t_title"]+.35:.2f});')
    j.append(f'tl.fromTo("#{k}i path, #{k}i circle, #{k}i rect, #{k}i ellipse",{{strokeDasharray:900,strokeDashoffset:900}},{{strokeDashoffset:0,duration:1.4,stagger:.06,ease:"power2.inOut"}},{d["t_title"]+.45:.2f});')
    for jj,(txt,t,red) in enumerate(d["desc"]):
        j.append(f'up("#{k}d{jj}",{t-.05:.2f},.5);')
    j.append(f'up("#{k}ul",{d["t_uses"]:.2f},.4);')
    for jj,(u,t) in enumerate(d["uses"]):
        j.append(f'pop("#{k}u{jj}",{t-.05:.2f});')
        j.append(f'tl.to("#{k}u{jj}",{{borderColor:"#ED1C2E",duration:.12}},{t+.05:.2f}).to("#{k}u{jj}",{{borderColor:"#3A3A40",duration:.5}},{t+.6:.2f});')
        A(f"a_{k}c{jj}", "click.mp3", t-.14, 0.6, 0.35, 13 + jj % 2)
    j.append(f'tl.to("#s{k}",{{opacity:0,duration:.22}},{end-.24:.2f});')
    js.append("\n".join(j))
    # مؤثرات المشهد: انتقال + بيب للسنة
    A(f"a_{k}wh", "whoosh1.wav" if i % 2 == 0 else "whoosh2.wav", s-.28, 1.0 if i % 2 == 0 else 0.7, 0.55, 12)
    A(f"a_{k}bp", "beep.wav", d["t_year"]-.45, 0.9, 0.35, 15)

# الختام
scenes_html.append(f'''<div id="se" class="scene clip" data-start="{VO_END:.2f}" data-duration="{TOTAL-VO_END:.2f}" data-track-index="1">
  <div class="line"><span class="w xl" id="e1">ونستمر</span></div>
  <div class="line"><span class="w xl" id="e2">نشوف</span><span class="w xl red" id="e3">أبعد</span></div>
  <div class="bar" id="e4"></div></div>''')
js.append(f'''tl.fromTo("#e1",{{scale:1.4,opacity:0}},{{scale:1,opacity:1,duration:.3,ease:"power4.out"}},{VO_END+.05:.2f});
tl.fromTo("#e2",{{scale:1.4,opacity:0}},{{scale:1,opacity:1,duration:.3,ease:"power4.out"}},{VO_END+.3:.2f});
tl.fromTo("#e3",{{scale:1.6,opacity:0}},{{scale:1,opacity:1,duration:.3,ease:"power4.out"}},{VO_END+.48:.2f});
tl.fromTo("#e4",{{scaleX:0}},{{scaleX:1,duration:.4,ease:"power3.out"}},{VO_END+.5:.2f});
tl.set("#flash",{{opacity:.35}},{VO_END+.48:.2f}).to("#flash",{{opacity:0,duration:.5}},{VO_END+.48:.2f});
tl.fromTo("#se",{{scale:1.06}},{{scale:1,duration:.7,ease:"power3.out"}},{VO_END+.48:.2f});''')
A("a_end", "impact3.wav", VO_END+.48-.48+0.0, TOTAL-VO_END, 0.9, 11)

# المسح الأحمر بين المشاهد
for n,t in enumerate(wipe_times + [VO_END]):
    js.append(f'''tl.set("#wipe",{{transformOrigin:"right center",scaleX:0}},{t-.29:.2f}).to("#wipe",{{scaleX:1,duration:.26,ease:"power3.in"}},{t-.28:.2f})
  .set("#wipe",{{transformOrigin:"left center"}},{t-.01:.2f}).to("#wipe",{{scaleX:0,duration:.3,ease:"power3.out"}},{t:.2f});''')
A("a_endwh", "whoosh2.wav", VO_END-.28, 0.7, 0.55, 12)

tpl = open(os.path.join(HERE, "src", "page.tpl"), encoding="utf-8").read()
html = (tpl.replace("{{TOTAL}}", f"{TOTAL}").replace("{{VO_END}}", f"{VO_END}")
          .replace("{{SCENES}}", "\n".join(scenes_html)).replace("{{AUDIO}}", "\n".join(audio))
          .replace("{{JS}}", "\n".join(js)))
open(os.path.join(HERE, "index.html"), "w", encoding="utf-8").write(html)
print("✓ index.html")
