---
name: edit-video
description: مونتاج فيديو خام بستايل ثامر (قص الصمت، كابشن عربي متحرك، عنوان، تصدير 9:16). استخدمها عند "منتجلي الفيديو" أو أي طلب مونتاج.
---

# مونتاج فيديو

1. **التجهيز**: إذا لم يُشغَّل `bash setup.sh` في هذه الجلسة، شغّله.
2. **الملف**: انسخ الفيديو المرفق إلى `Raw/` باسم إنجليزي قصير بدون مسافات (مثل `Raw/clip1.mp4`).
3. **اقرأ الستايل**: `style.md` و`style.json`. إذا طلب ثامر شيئاً مختلفاً لهذا الفيديو فقط، انسخ style.json إلى `work/<name>/style.json` وعدّله ومرّره بـ `--style`.
3.4 **"بدون تعديل المقاس والجودة"**: انسخ style.json إلى `work/<name>/style.json` وضع `output.width/height/fps` = مقاس الأصل، و`crf` 8 للتصدير الوسيط ثم الدمج النهائي بـ `-preset slow -crf 12` (شبه بدون فقد). صغّر `font_size` بنسبة ارتفاع الفيديو (~46 لـ 720p أفقي). لا تضف شعارات ولا اسم إذا موجودة أصلاً في الكادر.
3.5 **افحص الخام أولاً** (شبكة لقطات + `select='gt(scene,0.3)'` + silencedetect):
   - **فيديو أفقي**: التصدير يقص منتصف الكادر إلى 9:16 — تأكد أن المتحدث في المنتصف. أي نص أو اسم على الأطراف سيضيع، فأعد كتابته كـ `titles` في transcript.json (اسم المتحدث يظهر جانبياً أول 3-4 ثوانٍ): `"titles": [{"text": "د. فلان", "sub": "التخصص", "start": 0.3, "end": 3.8}]`.
   - **شعارات في زوايا الفيديو الأفقي** تضيع بالقص ← حوّلها لبطاقات بيضاء بزوايا دائرية وضعها في أعلى الزوايا بنفس ترتيبها الأصلي:
     ```bash
     python3 scripts/logo_card.py Raw/x.mp4 9 X Y W H work/x/logos/left_card.png [mask=x0,y0,x1,y1]
     ffmpeg -i talk.mp4 -loop 1 -i left_card.png -loop 1 -i right_card.png -filter_complex \
       "[1]scale=270:-1,format=rgba,fade=in:st=0.2:d=0.4:alpha=1[l];[2]scale=225:-1,format=rgba,fade=in:st=0.2:d=0.4:alpha=1[r];[0][l]overlay=36:56:shortest=1[a];[a][r]overlay=W-w-36:62:shortest=1[v]" \
       -map "[v]" -map 0:a -c:a copy talk_logos.mp4
     ```
     افحص البطاقة بعينك: إذا ظهر شيء من الخلفية (ملصق، إطار باب) بيّضه بـ mask.
   - **شعارات محروقة في زوايا الكادر والمقاس الأصلي محفوظ** ← عطّل اللقطة القريبة (`punch_in_zoom: 1.0`) لأنها تقص الشعارات.
   - **شعار/خاتمة في النهاية**: افصلها قبل المونتاج (لا يُقص صمتها ولا يُقص كادرها)، ثم صدّرها بـ `pad` على خلفية بلونها واجمعها في الآخر بـ concat. انتبه لحواف سوداء رفيعة في الخاتمة (قصّها بـ crop).
   - **خلفية فاتحة** (معطف أبيض، جدار أبيض): كبّر الكابشن وزد الحدود في نسخة ستايل خاصة بالفيديو (`font_size` 78، `outline` 3.5، `outline_color` داكن).
4. **المونتاج**:
   ```bash
   python3 scripts/edit.py Raw/<name>.mp4
   ```
   - `--no-cut` إذا لا يريد قص الصمت. `--no-captions` بدون كابشن.
   - `--style styles/infographic.json` لفيديو شرح بالرسوم (انظر style.md). والافتراضي talking-head.
   - إذا فشل التفريغ بسبب huggingface: أخبر ثامر بالحل (Settings ← Capabilities) وقدّم نسخة بدون كابشن.
5. **راجع التفريغ**: اقرأ `work/<name>/transcript.json`. صحّح الكلمات الخاطئة الواضحة (أسماء، مصطلحات إنجليزية، اللهجة)، واختر **كلمة مفتاحية واحدة تقريباً لكل جملة** واكتبها بين نجمتين (`*السكر*`) لتتلوّن. ادمج الكلمات المكسورة (مثل "Ffm" + "Big" ← "FFmpeg") بجعل الأولى تأخذ نهاية الثانية وحذف الثانية. ثم:
   ```bash
   python3 scripts/make_captions.py work/<name>/transcript.json work/<name>/captions.ass
   python3 scripts/render.py work/<name>/cut.mp4 Exports/<name>_edited.mp4 work/<name>/captions.ass
   ```
6. **عنوان (اختياري)** إذا طلبه أو إذا style.md يقول ذلك:
   ```bash
   python3 scripts/add_intro.py Exports/<name>_edited.mp4 "العنوان" "سطر فرعي" Exports/<name>_final.mp4
   ```
7. **افحص بعينك**: استخرج 3-4 لقطات (`ffmpeg -ss T -i out.mp4 -frames:v 1 shot.png`) واقرأها. تأكد أن الكابشن مقروء ولا يغطي الوجه أو نصاً مهماً.
8. **سلّم**: أرسل الفيديو النهائي كملف، مع سطر واحد: المدة قبل/بعد وما تم.
9. **تعلّم**: إذا طلب تعديلاً ("الكابشن أكبر"، "قص أسرع") واعتمده، حدّث `style.md` + `style.json` واعمل commit + push.

## موشن إضافي
القوالب في `motion/src/`. لإضافة قالب جديد: أنشئ مكوّناً وسجّله في `Root.tsx`، ثم:
```bash
cd motion && npx remotion render src/index.ts <CompositionId> out/x.mp4 --props='{...}'
```
الرندر بطيء نسبياً (≈8 ثوانٍ لكل ثانية فيديو)، فاجعل الموشن مقاطع قصيرة تُدمج بـ FFmpeg بدل رندر الفيديو كاملاً في Remotion.
