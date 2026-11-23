<!doctype html>
<html lang="ar" dir="rtl" data-resolution="portrait">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=1080, height=1920" />
<script src="assets/vendor/gsap.min.js"></script>
<style>
@font-face{font-family:"Cairo";src:url(assets/fonts/cairo-arabic-900-normal.woff2) format("woff2");font-weight:900}
@font-face{font-family:"Cairo";src:url(assets/fonts/cairo-arabic-700-normal.woff2) format("woff2");font-weight:700}
@font-face{font-family:"Tajawal";src:url(assets/fonts/Tajawal-Bold.ttf) format("truetype");font-weight:700}
@font-face{font-family:"Tajawal";src:url(assets/fonts/Tajawal-ExtraBold.ttf) format("truetype");font-weight:800}
:root{--bg:#0B0B0D;--ink:#F5F4F0;--red:#ED1C2E;--gray:#3A3A40;--muted:#9A9AA0}
*{margin:0;padding:0;box-sizing:border-box}
html,body{width:1080px;height:1920px;overflow:hidden;background:var(--bg)}
#root{width:100%;height:100%;position:relative;font-family:"Cairo";color:var(--ink);overflow:hidden}
#bg{position:absolute;inset:-80px;background:
  radial-gradient(900px 900px at 75% 20%,rgba(120,10,25,.32),transparent 70%),
  radial-gradient(800px 800px at 20% 85%,rgba(90,8,20,.28),transparent 70%),var(--bg)}
#grid{position:absolute;inset:0;background-image:
  linear-gradient(rgba(255,255,255,.035) 1px,transparent 1px),
  linear-gradient(90deg,rgba(255,255,255,.035) 1px,transparent 1px);background-size:90px 90px}
#grain{position:absolute;inset:-40px;opacity:.10;mix-blend-mode:overlay}
.bignum{position:absolute;font-weight:900;font-size:900px;line-height:1;color:transparent;
  -webkit-text-stroke:2px rgba(245,244,240,.06);left:-60px;bottom:60px;direction:ltr}
.scene{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;padding:0 130px}
.dev{justify-content:flex-start;padding:250px 90px 0}
.dev .lg{font-size:92px;white-space:nowrap}
.line{display:flex;flex-wrap:wrap;justify-content:center;gap:0 24px;overflow:hidden;padding:6px 0}
.w{display:inline-block}
.red{color:var(--red)}
.xl{font-size:150px;font-weight:900;line-height:1.25}
.lg{font-size:100px;font-weight:900;line-height:1.3}
.bar{height:12px;background:var(--red);border-radius:6px;width:520px;transform-origin:right center;margin:36px auto 0}
.yrow{display:flex;align-items:baseline;gap:26px;justify-content:center;height:150px;margin-top:-6px}
.year{font-family:"Tajawal";font-size:150px;font-weight:800;color:var(--red);line-height:1;direction:ltr;font-variant-numeric:tabular-nums}
.ylab{font-size:70px;font-weight:900;color:var(--ink)}
.frame{width:760px;height:500px;border:3px solid var(--red);border-radius:34px;margin-top:34px;overflow:hidden;
  background:linear-gradient(160deg,#16161a,#0e0e11);display:flex;align-items:center;justify-content:center}
.frame svg{width:620px;height:450px;fill:none;stroke:var(--ink);stroke-width:6;stroke-linecap:round;stroke-linejoin:round}
.frame svg .r{stroke:var(--red)}
.frame svg .dim{stroke:rgba(245,244,240,.45)}
.frame svg .th{stroke-width:10}
.frame svg .dash{stroke-dasharray:14 14}
.descbox{margin-top:40px;min-height:230px}
.desc{font-family:"Tajawal";font-size:60px;font-weight:700;line-height:1.45}
.uses{margin-top:18px;display:flex;flex-direction:column;align-items:center;gap:20px}
.ulab{font-size:44px;font-weight:700;color:var(--muted)}
.chips{display:flex;flex-wrap:wrap;gap:18px;justify-content:center;max-width:820px}
.chip{font-size:48px;font-weight:900;border:3px solid var(--gray);border-radius:999px;padding:6px 34px;background:rgba(255,255,255,.03)}
#wipe{position:absolute;top:0;bottom:0;right:0;width:1080px;background:var(--red)}
#flash{position:absolute;inset:0;background:var(--red);opacity:0}
</style>
</head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{{TOTAL}}" data-width="1080" data-height="1920">
  <div id="bgwrap" class="clip" data-start="0" data-duration="{{TOTAL}}" data-track-index="0" style="position:absolute;inset:0">
    <div id="bg"></div><div id="grid"></div>
    <svg id="grain" width="1160" height="2000"><filter id="n"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" seed="7"/></filter><rect width="100%" height="100%" filter="url(#n)"/></svg>
  </div>
{{SCENES}}
  <div id="wipewrap" class="clip" data-start="0" data-duration="{{TOTAL}}" data-track-index="2" style="position:absolute;inset:0;pointer-events:none">
    <div id="wipe"></div><div id="flash"></div>
  </div>
  <audio id="vo" class="clip" src="assets/sfx/vo.mp3" data-start="0" data-duration="{{VO_END}}" data-track-index="9" data-volume="1"></audio>
{{AUDIO}}
</div>
<script>
const tl = gsap.timeline({ paused: true });
const up  = (sel,t,d=.55)=>tl.fromTo(sel,{yPercent:110,opacity:0},{yPercent:0,opacity:1,duration:d,ease:"power4.out"},t);
const pop = (sel,t)=>tl.fromTo(sel,{scale:.6,opacity:0},{scale:1,opacity:1,duration:.4,ease:"back.out(1.8)"},t);
const counter=(sel,a,b,t,d)=>{const el=document.querySelector(sel);const o={v:a};
  tl.fromTo(o,{v:a},{v:b,duration:d,ease:"power2.out",onUpdate:()=>{el.textContent=Math.round(o.v)}},t);};
tl.set("#wipe",{scaleX:0},0);
tl.fromTo("#bg",{x:0,y:0},{x:-40,y:-30,duration:{{TOTAL}},ease:"none"},0);
tl.to("#grain",{x:-20,y:-15,duration:{{TOTAL}},ease:"steps(300)"},0);
{{JS}}
window.__timelines["main"] = tl;
tl.seek(0);
</script>
</body>
</html>
