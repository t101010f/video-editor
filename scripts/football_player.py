"""قالب «تصميم لكرة القدم للاعب» — إديت لاعب على إيقاع الموسيقى.

الستايل (مأخوذ من مرجع ثامر):
- كرت فيديو بعرض الشاشة وزوايا دائرية على خلفية داكنة جداً (بنفسجي غامق)
- قطع على الإيقاع: لقطات هادئة طويلة (4 ضربات) وتسريع في الأجزاء القوية (ضربة لكل لقطة)
- زوم بطيء مستمر (Ken Burns)، ودخول بضبابية + ومضة ضوء، وخروج بوميض وضبابية
- في القطع السريعة: ضربة زوم مع ضبابية حركة
- تلوين سينمائي: تباين، ظلال مائلة للبنفسجي/الأزرق، توهّج للإضاءات، تظليل أطراف، حبيبات خفيفة

الاستخدام:
  python3 scripts/football_player.py --clips Raw/player/*.mp4 --music Raw/song.mp3 -o Exports/player_edit.mp4
  [--name "اسم اللاعب"] [--start 0] [--max 45] [--beats-slow 4] [--beats-fast 1] [--order given|shuffle]
"""
import argparse, glob, os, subprocess, sys, wave
import numpy as np, cv2
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
W, H, FPS = 1080, 1920, 30
CW, CH = 1080, 992                      # الكرت (نسبة المرجع 480×441)
CY = (H - CH)//2
BG = np.array([7, 0, 8], np.float32)    # BGR خلفية المرجع
RADIUS = 22


# ---------------------------------------------------------------- الإيقاع
def load_audio(path, start, sr=22050):
    tmp = '/tmp/_fb_audio.wav'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(start), '-i', path, '-ac', '1', '-ar', str(sr), tmp], check=True)
    w = wave.open(tmp); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32)/32768
    return x, sr

def beat_grid(x, sr, hop=512):
    n = len(x)//hop
    e = np.sqrt(np.add.reduceat(x[:n*hop]**2, np.arange(0, n*hop, hop))/hop)
    on = np.maximum(0, np.diff(np.log(e + 1e-4), prepend=0))
    on = np.convolve(on, np.hanning(5)/np.hanning(5).sum(), 'same')
    t = np.arange(n)*hop/sr
    ac = np.correlate(on - on.mean(), on - on.mean(), 'full')[n-1:]
    lags = np.arange(len(ac))*hop/sr
    m = (lags > 0.33) & (lags < 1.2)
    period = lags[m][np.argmax(ac[m])]
    # الطور: أفضل إزاحة تجمع أكبر قوة onsets على الشبكة
    best, phase = -1, 0.0
    for ph in np.linspace(0, period, 40, endpoint=False):
        g = np.arange(ph, t[-1], period); s = np.interp(g, t, on).sum()
        if s > best: best, phase = s, ph
    beats = np.arange(phase, t[-1], period)
    energy = np.interp(beats, t, np.convolve(e, np.ones(int(sr/hop))/int(sr/hop), 'same'))
    return beats, period, energy

def plan_cuts(beats, energy, n_clips, max_dur, slow, fast, clip_lens=None):
    """يرجع قائمة (بداية، نهاية، سريع؟) بعدد اللقطات المتاحة."""
    es = np.convolve(energy, np.ones(5)/5, 'same')            # مناطق القوة المتصلة في الأغنية
    hi = np.percentile(es, 72)
    cuts, b = [], 0
    while b < len(beats)-1 and len(cuts) < n_clips:
        is_fast = es[b] >= hi and b > 4
        k = fast if is_fast else (slow + 1 if b == 0 else slow)
        if clip_lens is not None and len(beats) > 1:        # لقطة قصيرة: لا نمطّها أكثر من النصف
            per = beats[1] - beats[0]
            k = max(1, min(k, int(clip_lens[len(cuts)]/0.55/per)))
        e = min(b + k, len(beats)-1)
        if beats[e] > max_dur: break
        cuts.append((beats[b] if b else 0.0, beats[e], is_fast)); b = e
    return cuts


# ---------------------------------------------------------------- الشكل
yy, xx = np.mgrid[0:CH, 0:CW].astype(np.float32)
VIG = 1 - 0.42*np.clip(((xx-CW/2)/(CW*.62))**2 + ((yy-CH/2)/(CH*.62))**2, 0, 1)**1.4
def rounded_mask():
    m = np.zeros((CH*2, CW*2), np.uint8); r = RADIUS*2
    cv2.rectangle(m, (r, 0), (CW*2-r, CH*2), 255, -1); cv2.rectangle(m, (0, r), (CW*2, CH*2-r), 255, -1)
    for cx, cy in ((r, r), (CW*2-r, r), (r, CH*2-r), (CW*2-r, CH*2-r)): cv2.circle(m, (cx, cy), r, 255, -1, cv2.LINE_AA)
    return cv2.resize(m, (CW, CH), interpolation=cv2.INTER_AREA).astype(np.float32)/255
MASK = rounded_mask()[..., None]
LUT = None
def make_lut():
    x = np.arange(256)/255.0
    s = x + 0.10*np.sin(2*np.pi*(x - .5))*(x*(1-x))*4          # منحنى S للتباين
    b = np.clip(s + 0.035*(1-x)**2, 0, 1); g = np.clip(s - 0.01*(1-x)**2, 0, 1); r = np.clip(s + 0.025*(1-x)**2 + 0.02*x**2, 0, 1)
    return [np.clip(c*255, 0, 255).astype(np.uint8) for c in (b, g, r)]

def grade(img):
    global LUT
    if LUT is None: LUT = make_lut()
    img = cv2.merge([cv2.LUT(c, l) for c, l in zip(cv2.split(img), LUT)]).astype(np.float32)
    gray = img.mean(2, keepdims=True); img = gray + (img - gray)*1.12          # تشبع
    bl = cv2.GaussianBlur(img, (0, 0), 1.6); img = img + 0.55*(img - bl)          # حدة
    hl = np.clip(img - 175, 0, None); img = img + 0.45*cv2.GaussianBlur(hl, (0, 0), 18)   # توهّج
    return img*VIG[..., None]

def cover(frame, z, cx=.5, cy=.42):
    h, w = frame.shape[:2]; s = max(CW/w, CH/h)*z
    nw, nh = int(round(w*s)), int(round(h*s))
    f = cv2.resize(frame, (nw, nh), interpolation=cv2.INTER_LINEAR if s > 1 else cv2.INTER_AREA)
    x0 = int(np.clip(cx*nw - CW/2, 0, nw-CW)); y0 = int(np.clip(cy*nh - CH/2, 0, nh-CH))
    return f[y0:y0+CH, x0:x0+CW]

def zoom_blur(img, amount):
    if amount < .01: return img
    acc = img.copy(); n = 5
    for i in range(1, n):
        s = 1 + amount*i/n; M = cv2.getRotationMatrix2D((CW/2, CH/2), 0, s)
        acc += cv2.warpAffine(img, M, (CW, CH), borderMode=cv2.BORDER_REFLECT)
    return acc/n

ease = lambda u: u*u*(3-2*u)


# ---------------------------------------------------------------- الإخراج
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--clips', nargs='+', required=True); ap.add_argument('--music', required=True)
    ap.add_argument('-o', '--out', default=str(ROOT/'Exports/football_player.mp4'))
    ap.add_argument('--name', default=''); ap.add_argument('--mark', default='', help='حقوق صغيرة تحت الكرت بتدرّج متحرك أسود ← أحمر دموي')
    ap.add_argument('--start', type=float, default=0)
    ap.add_argument('--max', type=float, default=60); ap.add_argument('--beats-slow', type=int, default=4)
    ap.add_argument('--beats-fast', type=int, default=1); ap.add_argument('--order', default='given')
    ap.add_argument('--preview', action='store_true', help='معاينة 540×960')
    a = ap.parse_args()
    clips = [c for p in a.clips for c in sorted(glob.glob(p))]
    if a.order == 'shuffle': np.random.default_rng(1).shuffle(clips)
    if not clips: sys.exit('ما فيه لقطات')

    x, sr = load_audio(a.music, a.start)
    beats, period, energy = beat_grid(x, sr)
    lens = []
    for cp in clips:
        cp_ = cv2.VideoCapture(cp); lens.append(cp_.get(cv2.CAP_PROP_FRAME_COUNT)/(cp_.get(cv2.CAP_PROP_FPS) or 30)); cp_.release()
    cuts = plan_cuts(beats, energy, len(clips), a.max, a.beats_slow, a.beats_fast, lens)
    total = cuts[-1][1]
    print(f'الإيقاع {60/period:.0f} BPM — {len(cuts)} لقطة — {total:.1f} ث')

    canvas_bg = np.empty((H, W, 3), np.float32); canvas_bg[:] = BG
    name_layer = None
    if a.name:
        from PIL import Image, ImageDraw, ImageFont
        font = ImageFont.truetype(str(ROOT/'fonts/Tajawal-Bold.ttf'), 54, layout_engine=ImageFont.Layout.RAQM)
        im = Image.new('L', (W, 140), 0); d = ImageDraw.Draw(im)
        bb = d.textbbox((0, 0), a.name, font=font, direction='rtl' if any('؀' <= ch <= 'ۿ' for ch in a.name) else None)
        d.text(((W-(bb[2]-bb[0]))/2 - bb[0], 40), a.name, font=font, fill=255,
               direction='rtl' if any('؀' <= ch <= 'ۿ' for ch in a.name) else None)
        name_layer = np.asarray(im).astype(np.float32)/255
    mark = None
    if a.mark:
        from PIL import Image, ImageDraw, ImageFont
        mf = ImageFont.truetype(str(ROOT/'fonts/Tajawal-ExtraBold.ttf'), 44, layout_engine=ImageFont.Layout.RAQM)
        RW_, RH_ = 440, 190                               # منطقة الكتابة + لهب فوقها
        im = Image.new('L', (RW_, RH_), 0); d = ImageDraw.Draw(im)
        bb = d.textbbox((0, 0), a.mark, font=mf); tw = bb[2]-bb[0]; th = bb[3]-bb[1]
        d.text(((RW_-tw)/2 - bb[0], RH_ - th - 22 - bb[1]), a.mark, font=mf, fill=255)
        ma = np.asarray(im).astype(np.float32)/255
        edge = np.clip(cv2.dilate(ma, np.ones((5, 5), np.uint8)) - ma, 0, 1)
        g0 = np.random.default_rng(9).random((RH_*3//6 + 40, RW_//6 + 4)).astype(np.float32)
        noise_tile = cv2.resize(g0, (g0.shape[1]*6, g0.shape[0]*12), interpolation=cv2.INTER_CUBIC)
        g1 = np.random.default_rng(10).random((RH_*3//3 + 60, RW_//3 + 4)).astype(np.float32)
        noise_tile2 = cv2.resize(g1, (g1.shape[1]*3, g1.shape[0]*6), interpolation=cv2.INTER_CUBIC)
        mark = dict(a=ma, edge=edge, x=(W-RW_)//2, y=CY+CH-RH_-26, w=RW_, h=RH_, tx0=(RW_-tw)/2, tw=max(tw, 1),
                    n1=noise_tile, n2=noise_tile2)
    BLACK = np.array([10, 10, 12], np.float32); BLOOD = np.array([8, 8, 138], np.float32)   # BGR: أحمر دموي
    FIRE = np.array([[0, 0, 0], [6, 6, 110], [10, 30, 200], [30, 120, 255], [140, 220, 255]], np.float32)  # BGR
    def fire_col(v):
        v = np.clip(v, 0, 1)*(len(FIRE)-1); i = np.minimum(v.astype(int), len(FIRE)-2); f = (v - i)[..., None]
        return FIRE[i]*(1-f) + FIRE[i+1]*f
    def draw_mark(out, t):
        m = mark; h, w = m['h'], m['w']; x, y = m['x'], m['y']
        reg = out[y:y+h, x:x+w]
        # --- لهب يطلع من الحروف
        sc1 = int(t*90) % (m['n1'].shape[0] - h); sc2 = int(t*150) % (m['n2'].shape[0] - h)
        dx = int(t*70)
        n = 0.6*np.roll(m['n1'][sc1:sc1+h, :w], -dx, axis=1) + 0.4*np.roll(m['n2'][sc2:sc2+h, :w], -dx*2, axis=1)
        # جبهة النار تمشي على الكلمة من اليسار لليمين وتعيد
        P = 2.6; pos = -0.25 + 1.5*((t % P)/P)
        xs = (np.arange(w, dtype=np.float32) - m['tx0'])/m['tw']
        band = np.exp(-((xs - pos)/0.22)**2)
        trail = np.where(xs < pos, np.exp(-(pos - xs)/0.55), 0)
        kk = np.clip(np.maximum(band, trail), 0, 1)
        src = cv2.GaussianBlur(m['a'], (0, 0), 2.5)
        heat = src.copy()
        for k in range(2, 96, 3):                          # الحرارة تطلع لفوق وتضعف
            sh = np.zeros_like(src); sh[:-k] = src[k:]
            heat = np.maximum(heat, sh*np.exp(-k/42))
        nn = np.clip((n - .5)*2.2 + .5, 0, 1)
        flame = np.clip((heat - (1 - nn)*0.5)*3.6, 0, 1)    # ألسنة لهب متقطعة حسب الضوضاء
        flame = cv2.GaussianBlur(flame, (0, 0), 1.2)*(0.06 + 0.94*band)[None, :]
        fc = fire_col(flame)
        vis = np.clip(kk*1.25, 0, 1)[None, :, None]                 # الكلمة شفافة وتظهر مع النار
        sh_ = cv2.GaussianBlur(m['a'], (0, 0), 4)[..., None]*0.55*vis   # ظل خفيف للقراءة
        reg = reg*(1 - sh_)
        reg = 255 - (255 - reg)*(1 - fc/255*np.clip(flame*1.6, 0, 1)[..., None]) + fc*0.35*flame[..., None]
        # --- لون الكلمة: تدرّج يتحرك أسود ← أحمر دموي
        hot = band[None, :, None]*np.array([30, 90, 255], np.float32)   # الحرف تحت النار يتوهج
        col = BLACK*(1-kk[None, :, None]) + BLOOD*kk[None, :, None] + hot*0.55
        e = m['edge'][..., None]*0.6*vis; reg = reg*(1-e) + np.array([20, 30, 120], np.float32)*e
        al = m['a'][..., None]*vis; reg = reg*(1-al) + col*al
        out[y:y+h, x:x+w] = np.clip(reg, 0, 255)
    rng = np.random.default_rng(3)

    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    vtmp = '/tmp/_fb_video.mp4'
    ow, oh = (540, 960) if a.preview else (W, H)
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-vf', f'scale={ow}:{oh}', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', vtmp],
                          stdin=subprocess.PIPE)
    for ci, (t0, t1, fast) in enumerate(cuts):
        dur = t1 - t0; nfr = int(round(t1*FPS)) - int(round(t0*FPS))
        cap = cv2.VideoCapture(clips[ci]); sfps = cap.get(cv2.CAP_PROP_FPS) or 30; slen = cap.get(cv2.CAP_PROP_FRAME_COUNT)/sfps
        speed = min(1.0, max(.5, slen/dur)) if slen < dur else (0.8 if not fast and slen >= dur/0.8 else 1.0)
        need = dur*speed; s0 = max(0.0, (slen - need)/2)
        cap.set(cv2.CAP_PROP_POS_MSEC, s0*1000); cur_t = s0 - 1/sfps; frame = None
        tin = .14 if fast else .32; tout = .10 if fast else .16
        for k in range(nfr):
            u = k/FPS; st = s0 + u*speed
            while cur_t + 1/sfps <= st + 1e-6 or frame is None:
                ok, f = cap.read()
                if not ok: break
                frame = f; cur_t += 1/sfps
            z = 1.0 + 0.075*u/dur
            if fast: z += 0.16*(1 - ease(min(1, u/.28)))
            img = grade(cover(frame, z))
            # دخول: ضبابية + ومضة
            if u < tin:
                p = 1 - ease(u/tin)
                if fast: img = zoom_blur(img, .10*p)
                img = cv2.GaussianBlur(img, (0, 0), .1 + 11*p) if p > .02 else img
                img = img + (255 - img)*.55*p**1.5
            # خروج: وميض وضبابية
            r = dur - u
            if r < tout:
                p = ease(1 - r/tout)
                img = cv2.GaussianBlur(img, (0, 0), .1 + 8*p) if p > .02 else img
                img = img + (255 - img)*.45*p**2
            img = img + rng.normal(0, 3.2, (CH, CW, 1)).astype(np.float32)
            out = canvas_bg.copy()
            out[CY:CY+CH] = out[CY:CY+CH]*(1-MASK) + img*MASK
            if name_layer is not None:
                y = CY + CH + 40; out[y:y+140] = out[y:y+140]*(1-name_layer[..., None]*.9) + 235*name_layer[..., None]*.9
            if mark is not None: draw_mark(out, (int(round(t0*FPS)) + k)/FPS)
            ff.stdin.write(np.clip(out, 0, 255).astype(np.uint8).tobytes())
        cap.release()
        print(f'  لقطة {ci+1}/{len(cuts)} {"⚡" if fast else ""} {dur:.2f}ث', flush=True)
    ff.stdin.close(); ff.wait()
    fo = max(0.5, min(2.0, total*.08))
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', vtmp, '-ss', str(a.start), '-t', f'{total:.3f}', '-i', a.music,
                    '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k',
                    '-af', f'afade=t=in:d=0.3,afade=t=out:st={total-fo:.3f}:d={fo:.3f}', '-shortest', '-movflags', '+faststart', a.out], check=True)
    print('✅', a.out)

if __name__ == '__main__':
    main()
