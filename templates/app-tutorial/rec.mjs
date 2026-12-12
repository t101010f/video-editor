// مسجّل فيديوهات الشرح: يشغّل الواجهة الحقيقية ببيانات وهمية، ويضيف تعليقاً صوتياً وترجمة وإبرازاً للأزرار
import { createRequire } from 'node:module';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const pw = createRequire(import.meta.url)(process.env.PLAYWRIGHT_PATH || '/opt/npm-tools/node_modules/playwright');
import fs from 'node:fs';
import { execFileSync } from 'node:child_process';
const { chromium } = pw;
const D = path.dirname(fileURLToPath(import.meta.url));          // مجلد القالب
const FONTS = path.resolve(D, '../../fonts');                       // خطوط Tajawal في المستودع
const WORK = process.env.WORK || path.resolve(D, '../../work/app-tutorial');
const name = process.argv[2];
const { role, title, steps, setup } = (await import(D + '/scenes/' + name + '.mjs')).default;
const OUT = WORK + '/' + name; fs.rmSync(OUT, { recursive: true, force: true }); fs.mkdirSync(OUT + '/tts', { recursive: true });

// 1) التعليق الصوتي لكل خطوة
const durs = [];
steps.forEach((s, i) => {
  const wav = `${OUT}/tts/${i}.wav`;
  if (process.env.VOICE !== 'piper') execFileSync('edge-tts', [...(process.env.HTTPS_PROXY ? ['--proxy', process.env.HTTPS_PROXY] : []), '--voice', 'ar-SA-HamedNeural', '--rate=+8%', '--text', s.say, '--write-media', wav + '.raw.mp3']);
  else execFileSync('python3', ['-m', 'piper', '-m', process.env.PIPER_MODEL || '', '--length-scale', '0.8', '-f', wav + '.raw.mp3'], { input: s.say });
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', wav + '.raw.mp3', '-af',
    'silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse' + (process.env.VOICE !== 'piper' ? '' : ',atempo=1.1'), wav]);
  durs.push(parseFloat(execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', wav]).toString()));
});

const FONT_CSS = [[400,'Regular'],[500,'Medium'],[700,'Bold'],[800,'ExtraBold'],[900,'Black']]
  .map(([w, n]) => `@font-face{font-family:'Tajawal';font-weight:${w};src:url(/__f/Tajawal-${n}.ttf)}`).join('\n');
const SITE = process.env.SITE || 'http://127.0.0.1:8765';
const OVERLAY = `
(() => {
  const css = document.createElement('style'); css.textContent = \`
  #vcap{position:fixed;left:50%;transform:translateX(-50%);max-width:900px;width:max-content;bottom:70px;z-index:2147483646;background:rgba(10,25,60,.92);color:#fff;font:700 22px/1.6 Tajawal,sans-serif;
    padding:12px 16px;border-radius:16px;text-align:center;direction:rtl;box-shadow:0 8px 24px rgba(0,0,0,.35);transition:opacity .25s;opacity:0;pointer-events:none}
  #vring{position:fixed;z-index:2147483645;border:4px solid #ffb300;border-radius:14px;box-shadow:0 0 0 9999px rgba(0,0,0,.38),0 0 18px #ffb300;
    transition:all .35s ease;opacity:0;pointer-events:none}
  .vtap{position:fixed;z-index:2147483647;width:46px;height:46px;margin:-23px 0 0 -23px;border-radius:50%;background:rgba(255,179,0,.55);
    border:3px solid #fff;pointer-events:none;animation:vtap .6s ease-out forwards}
  @keyframes vtap{from{transform:scale(.4);opacity:1}to{transform:scale(1.6);opacity:0}}
  #vmark{position:fixed;left:12px;bottom:12px;z-index:2147483646;font:800 12px Tajawal,sans-serif;color:rgba(255,255,255,.95);background:rgba(10,25,60,.55);
    padding:3px 9px;border-radius:10px;pointer-events:none;direction:ltr}
  #vtitle{position:fixed;inset:0;z-index:2147483647;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:14px;
    background:linear-gradient(160deg,#0d2a66,#1f5fbf);color:#fff;font-family:Tajawal,sans-serif;direction:rtl;transition:opacity .4s;pointer-events:none}
  #vtitle .t1{font-size:26px;opacity:.85;font-weight:500} #vtitle .t2{font-size:52px;font-weight:900;text-align:center;padding:0 20px}
  #vfake{position:fixed;inset:0;z-index:2147483646;background:rgba(0,0,0,.45);display:flex;align-items:center;justify-content:center;direction:rtl}
  #vfake .b{background:#fff;border-radius:18px;padding:20px;width:420px;font:600 19px/1.6 Tajawal,sans-serif;color:#111;box-shadow:0 10px 40px rgba(0,0,0,.4)}
  #vfake .r{display:flex;gap:10px;justify-content:flex-start;margin-top:16px}
  #vfake button{font:700 16px Tajawal;padding:8px 20px;border-radius:10px;border:0}
  #vfake .ok{background:#1f5fbf;color:#fff} #vfake .no{background:#e8ecf3;color:#222}\`;
  document.head.appendChild(css);
  const mk = (id, html) => { const e = document.createElement('div'); e.id = id; if (html) e.innerHTML = html; document.body.appendChild(e); return e; };
  mk('vcap'); mk('vring'); mk('vmark', 'Nafl 2027');
  window.__v = {
    cap(t,top){ const c=document.getElementById('vcap'); c.style.bottom=top?'auto':'70px'; c.style.top=top?'90px':'auto'; if(!t){c.style.opacity=0;return;} c.textContent=t; c.style.opacity=1; },
    ring(sel,pad=6){ const r=document.getElementById('vring'); const e=sel&&document.querySelector(sel);
      if(!e){r.style.opacity=0;return;} const b=e.getBoundingClientRect();
      Object.assign(r.style,{left:(b.left-pad)+'px',top:(b.top-pad)+'px',width:(b.width+pad*2)+'px',height:(b.height+pad*2)+'px',opacity:1}); },
    tap(x,y){ const t=document.createElement('div'); t.className='vtap'; t.style.left=x+'px'; t.style.top=y+'px'; document.body.appendChild(t); setTimeout(()=>t.remove(),700); },
    title(a,b){ let t=document.getElementById('vtitle'); if(!t) t=mk('vtitle'); t.innerHTML='<div class="t1">'+a+'</div><div class="t2">'+b+'</div>'; t.style.opacity=1; },
    untitle(){ const t=document.getElementById('vtitle'); if(t){ t.style.opacity=0; setTimeout(()=>t.remove(),450);} },
    fake(msg){ mk('vfake','<div class="b">'+msg+'<div class="r"><button class="ok">موافق</button><button class="no">إلغاء</button></div></div>'); },
    unfake(){ const f=document.getElementById('vfake'); if(f) f.remove(); }
  };
  window.confirm = () => true; window.alert = () => {}; window.prompt = () => window.__promptVal || '20';
})();`;

// 2) التسجيل
const browser = await chromium.launch();
const ctx = await browser.newContext({ viewport: { width: 1280, height: 720 }, deviceScaleFactor: 1.5, locale: 'ar-SA', timezoneId: 'Asia/Riyadh' });
await ctx.route('**/*', r => {
  const u = r.request().url();
  if (u.includes('data-layer.js')) return r.fulfill({ contentType: 'application/javascript', body: fs.readFileSync(D + '/mock-data-layer.js', 'utf8') });
  if (u.includes('fonts.googleapis.com')) return r.fulfill({ contentType: 'text/css', body: FONT_CSS });
  if (u.includes('/__f/')) return r.fulfill({ contentType: 'font/ttf', body: fs.readFileSync(FONTS + '/' + u.split('/__f/')[1]) });
  if (u.includes('googleusercontent.com')) return r.fulfill({ contentType: 'image/png', body: fs.readFileSync(D + '/logo.png') });
  if (u.startsWith(SITE)) return r.continue();
  return r.abort();
});
const page = await ctx.newPage();
const t0 = Date.now();
fs.mkdirSync(OUT + '/frames', { recursive: true });
const frames = []; let fi = 0;
const cdp = await ctx.newCDPSession(page);
cdp.on('Page.screencastFrame', async f => {
  const fn = OUT + '/frames/' + String(fi++).padStart(6, '0') + '.jpg';
  fs.writeFileSync(fn, Buffer.from(f.data, 'base64'));
  frames.push({ t: f.metadata.timestamp * 1000 - t0, fn });
  try { await cdp.send('Page.screencastFrameAck', { sessionId: f.sessionId }); } catch (_) {}
});
await cdp.send('Page.startScreencast', { format: 'jpeg', quality: 88, maxWidth: 1920, maxHeight: 1080, everyNthFrame: 1 });
page.on('pageerror', e => console.log('PAGEERR', e.message));
await page.goto(SITE + '/index.html?role=' + role);
await page.waitForTimeout(1200);
await page.evaluate(OVERLAY);
await page.evaluate(() => { if (window.state) state.pollInterval = 600000; });

const h = {
  page, sleep: ms => page.waitForTimeout(ms),
  async login() { await page.evaluate(() => { dom.loginUsername.value = 'x'; dom.loginPassword.value = 'y'; return doLogin(); }); await page.waitForTimeout(900); },
  async show(sel) { await page.evaluate(s => { const e = document.querySelector(s); if (e) e.scrollIntoView({ block: 'center', behavior: 'smooth' }); }, sel); await page.waitForTimeout(450); await page.evaluate(s => __v.ring(s), sel); },
  async ring(sel) { await page.evaluate(s => __v.ring(s), sel); },
  async unring() { await page.evaluate(() => __v.ring(null)); },
  async tap(sel, { click = true } = {}) {
    const loc = page.locator(sel).first(); await loc.scrollIntoViewIfNeeded(); const b = await loc.boundingBox();
    await page.evaluate(([x, y]) => __v.tap(x, y), [b.x + b.width / 2, b.y + b.height / 2]); await page.waitForTimeout(250);
    if (click) await loc.click(); },
  async fakeConfirm(msg, ms = 1300) { await page.evaluate(m => __v.fake(m), msg); await page.waitForTimeout(ms);
    const b = await page.locator('#vfake .ok').boundingBox(); await page.evaluate(([x, y]) => __v.tap(x, y), [b.x + b.width / 2, b.y + b.height / 2]);
    await page.waitForTimeout(350); await page.evaluate(() => __v.unfake()); },
  async type(sel, text) { await page.locator(sel).first().fill(''); await page.locator(sel).first().type(text, { delay: 70 }); }
};
if (setup) await setup(h);

await page.evaluate(([a, b]) => __v.title(a, b), [title[0], title[1]]);
const marks = [];
const tStartVid = (Date.now() - t0) / 1000;
for (let i = 0; i < steps.length; i++) {
  const s = steps[i];
  if (i === 1) await page.evaluate(() => __v.untitle());
  const ts = (Date.now() - t0) / 1000; marks.push(ts);
  await page.evaluate(([t, tp]) => __v.cap(t, tp), [s.cap || s.say, !!s.top]);
  const p = s.act ? s.act(h) : Promise.resolve();
  const minMs = durs[i] * 1000 + (s.gap ?? 150);
  await Promise.all([p, page.waitForTimeout(minMs)]);
}
await page.evaluate(() => { __v.cap(''); __v.ring(null); });
await page.waitForTimeout(700);
const tEnd = (Date.now() - t0) / 1000;
await cdp.send('Page.stopScreencast').catch(() => {});
const vpath = '';
fs.writeFileSync(OUT + '/frames.json', JSON.stringify(frames.map(f => ({ t: f.t / 1000, fn: f.fn }))));
await ctx.close(); await browser.close();
fs.writeFileSync(OUT + '/timing.json', JSON.stringify({ tStartVid, marks, durs, tEnd, vpath }));
console.log('recorded', name, tEnd - tStartVid);
