#!/usr/bin/env bash
# تجهيز أدوات المونتاج في بداية كل جلسة (البيئة السحابية تُمسح بعد كل جلسة).
# الاستخدام:  bash setup.sh
set -u
cd "$(dirname "$0")"
ok(){ echo "✓ $*"; }; warn(){ echo "⚠ $*"; }

# 1) FFmpeg — القص والتصدير والكابشن
if command -v ffmpeg >/dev/null; then ok "FFmpeg $(ffmpeg -version | head -1 | cut -d' ' -f3)"
else (apt-get install -y -qq ffmpeg >/dev/null 2>&1 && ok "FFmpeg (تم التثبيت)") || warn "FFmpeg غير متوفر"; fi

# 2) Whisper — التفريغ للكابشن + yt-dlp
# av==16.1.0: الإصدارات الأحدث (19+) لا تتوافق مع faster-whisper (خطأ metadata_errors)
pip install -q --break-system-packages faster-whisper yt-dlp "av==16.1.0" >/dev/null 2>&1 && ok "faster-whisper + yt-dlp" || warn "فشل تثبيت faster-whisper"

# 3) Remotion — الموشن جرافيك (motion/)
if command -v node >/dev/null; then
  (cd motion && npm install --silent --no-audit --no-fund >/dev/null 2>&1) && ok "Remotion" || warn "فشل تثبيت Remotion"
else warn "Node غير موجود — الموشن لن يعمل"; fi

# 4) Hyperframes — موشن بـ HTML (hyperframes/)
(cd hyperframes && npm install --silent --no-audit --no-fund >/dev/null 2>&1) && ok "Hyperframes $(cd hyperframes && npx hyperframes --version 2>/dev/null)" || warn "فشل تثبيت Hyperframes"

# 5) المتصفح الذي يستخدمه Remotion و Hyperframes (تحميل متصفح جديد محجوب)
CHROME=$(ls -d /opt/pw-browsers/chromium-*/chrome-linux64/chrome 2>/dev/null | tail -1)
if [ -n "$CHROME" ]; then
  ok "Chromium"
  echo "   للـ Hyperframes: export HYPERFRAMES_BROWSER_PATH=$CHROME HYPERFRAMES_NO_TELEMETRY=1"
else warn "Chromium غير موجود — Remotion/Hyperframes سيحاولان تحميل متصفح (محجوب غالباً)"; fi

# 6) yt-dlp: يوتيوب وتيك توك محجوبان من هنا — أرفق الفيديو في المحادثة بدلاً من ذلك
if curl -s -o /dev/null -m 6 https://www.youtube.com; then ok "الوصول إلى يوتيوب (yt-dlp يعمل)"; else warn "يوتيوب محجوب ← yt-dlp مثبت لكن لا يقدر ينزّل. أرفق الفيديوهات مباشرة"; fi

# 7) هل نموذج Whisper قابل للتحميل؟ (يحتاج السماح بـ huggingface.co و *.hf.co)
# نتحقق من الموقع الرئيسي ومن خوادم التحميل الفعلية (*.hf.co) لأن الملف يُحمَّل منها
HF_MAIN=$(curl -s -o /dev/null -m 8 -w "%{http_code}" https://huggingface.co/api/models/Systran/faster-whisper-small)
HF_CDN=0
for h in cas-bridge.xethub.hf.co cdn-lfs.hf.co us.aws.cdn.hf.co; do
  c=$(curl -s -o /dev/null -m 8 -w "%{http_code}" "https://$h/" 2>/dev/null); [ "$c" != "000" ] && HF_CDN=1
done
if [ "$HF_MAIN" = "200" ] && [ "$HF_CDN" = "1" ]; then
  ok "الوصول إلى huggingface وخوادم التحميل (الكابشن التلقائي يعمل)"
elif [ "$HF_MAIN" = "200" ]; then
  warn "huggingface.co مسموح لكن خوادم التحميل *.hf.co محجوبة ← أضف *.hf.co في Settings ← Capabilities"
else
  warn "huggingface محجوب ← الكابشن التلقائي لن يعمل. أضف huggingface.co و *.hf.co من claude.ai ← Settings ← Capabilities"
fi

mkdir -p Raw Reference Exports work SFX Voice
echo "   مؤثرات صوتية في SFX/: $(ls SFX 2>/dev/null | grep -vc '^\.gitkeep$') ملف"
echo "— جاهز —"
