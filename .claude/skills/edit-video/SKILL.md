---
name: edit-video
description: مونتاج فيديو خام بستايل ثامر (قص الصمت، كابشن عربي متحرك، عنوان، تصدير 9:16). استخدمها عند "منتجلي الفيديو" أو أي طلب مونتاج.
---

# مونتاج فيديو

1. **التجهيز**: إذا لم يُشغَّل `bash setup.sh` في هذه الجلسة، شغّله.
2. **الملف**: انسخ الفيديو المرفق إلى `Raw/` باسم إنجليزي قصير بدون مسافات (مثل `Raw/clip1.mp4`).
3. **اقرأ الستايل**: `STYLE.md` و`style.json`. إذا طلب ثامر شيئاً مختلفاً لهذا الفيديو فقط، انسخ style.json إلى `work/<name>/style.json` وعدّله ومرّره بـ `--style`.
4. **المونتاج**:
   ```bash
   python3 scripts/edit.py Raw/<name>.mp4
   ```
   - `--no-cut` إذا لا يريد قص الصمت. `--no-captions` بدون كابشن.
   - `--style styles/infographic.json` لفيديو شرح بالرسوم (انظر STYLE.md). والافتراضي talking-head.
   - إذا فشل التفريغ بسبب huggingface: أخبر ثامر بالحل (Settings ← Capabilities) وقدّم نسخة بدون كابشن.
5. **راجع التفريغ**: اقرأ `work/<name>/transcript.json`. صحّح الكلمات الخاطئة الواضحة (أسماء، مصطلحات إنجليزية، اللهجة)، واختر **كلمة مفتاحية واحدة تقريباً لكل جملة** واكتبها بين نجمتين (`*السكر*`) لتتلوّن. ادمج الكلمات المكسورة (مثل "Ffm" + "Big" ← "FFmpeg") بجعل الأولى تأخذ نهاية الثانية وحذف الثانية. ثم:
   ```bash
   python3 scripts/make_captions.py work/<name>/transcript.json work/<name>/captions.ass
   python3 scripts/render.py work/<name>/cut.mp4 Exports/<name>_edited.mp4 work/<name>/captions.ass
   ```
6. **عنوان (اختياري)** إذا طلبه أو إذا STYLE.md يقول ذلك:
   ```bash
   python3 scripts/add_intro.py Exports/<name>_edited.mp4 "العنوان" "سطر فرعي" Exports/<name>_final.mp4
   ```
7. **افحص بعينك**: استخرج 3-4 لقطات (`ffmpeg -ss T -i out.mp4 -frames:v 1 shot.png`) واقرأها. تأكد أن الكابشن مقروء ولا يغطي الوجه أو نصاً مهماً.
8. **سلّم**: أرسل الفيديو النهائي كملف، مع سطر واحد: المدة قبل/بعد وما تم.
9. **تعلّم**: إذا طلب تعديلاً ("الكابشن أكبر"، "قص أسرع") واعتمده، حدّث `STYLE.md` + `style.json` واعمل commit + push.

## موشن إضافي
القوالب في `motion/src/`. لإضافة قالب جديد: أنشئ مكوّناً وسجّله في `Root.tsx`، ثم:
```bash
cd motion && npx remotion render src/index.ts <CompositionId> out/x.mp4 --props='{...}'
```
الرندر بطيء نسبياً (≈8 ثوانٍ لكل ثانية فيديو)، فاجعل الموشن مقاطع قصيرة تُدمج بـ FFmpeg بدل رندر الفيديو كاملاً في Remotion.
