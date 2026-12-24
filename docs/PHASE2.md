# تشغيل المرحلة الثانية

## ما الذي تستطيع تجربته الآن؟

تكتب فكرة، فينتج Qwen خطة فعلية بالمشاهد والتوقيت ونص التعليق والمسار، ويعرض التطبيق الخطة قبل التنفيذ. عند الموافقة يستطيع تجميع ملفات MP4 تقدمها أنت مع تعليق محلي وترجمة. تُصدر المهارات أيضًا تعليمات جاهزة لمحركات المرحلة الثالثة. لا يوجد في المرحلة الثانية محرك يولّد مشهدًا جديدًا من الصفر. لا يستدعي البرنامج خدمة مدفوعة ولا يتطلب مفتاح مزوّد.

## تجربة سريعة على Windows x64

1. فك الحزمة في مجلد محلي جديد. احتفظ بمجلد المرحلة الأولى إذا سبق أن أدخلت عليه تغييرات. افتح مجلد `VideoAI` الذي يحتوي ملفات المشروع.
2. ثبّت Python 3.12 ‏64-bit مع مشغّل `py` إن لم يكن موجودًا. وفر قرابة 5 GB خالية قبل البدء. لا يلزم كرت شاشة منفصل.
3. شغّل `Setup_Phase2.cmd`. يستخدم بيئة افتراضية محلية. يحتاج أول إعداد إلى الإنترنت لتنزيل نحو 1.35 GB من الأدوات والأوزان بالإضافة إلى مكتبات Python. إذا توفر بناء FFmpeg محلي موثوق لديك يمكن استخدام الأوامر اليدوية وحذف خيار `--ffmpeg-win`.
4. شغّل `Demo_Phase2.cmd`. أدخل المسار الكامل لمقطع MP4 تملكه، ويفضّل مقطع صامت لا يقل عن 8 ثوانٍ، واكتب فكرة قصيرة بالإنجليزية. راجع المشهدين، ثم اضغط `y` لاعتماد الخطة. أي إجابة أخرى توقف التجميع. سترى مسار الناتج في النهاية داخل `private`. لا تستخدم اسم ملف الإعداد للنشر.
5. يكرر العرض السريع مدخل الفيديو مرتين، ويستبدل صوته بتعليق جديد. لتجربة مقطعين مختلفين استخدم الأوامر اليدوية. يحدّد المخرج موضوع الفيديو، أما محتوى اللقطة المرئية فيأتي من المقاطع التي زودته بها.

حتى الآن تم اختبار نواة بايثون على لينكس فقط. ملفات CMD أدوات للمطور وليست برنامج التثبيت النهائي. قد تتغير روابط الإصدارات الثنائية، خاصة بناء FFmpeg. عند تعذر رابط، لا تتجاوز التحقق من الشهادة أو البصمة. ثبّت أداة محلية موثوقة أو حدّث الإصدار وبصمته بعد المراجعة.

## الأوامر اليدوية

الأوامر من جذر المشروع داخل PowerShell. لا تستخدم اسم ملف خطة موجودًا في أمر جديد. ملفات العمل تبقى خارج Git.

```powershell
py -3.12 -m venv .venv
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install --only-binary=:all: -r requirements.txt -r requirements-voice.txt
& $py scripts/fetch_local.py --server --voice --ffmpeg-win
& $py -m backend.local cli doctor
& $py -m backend.local cli plan "Explain how a phone requests a file over Wi-Fi." --count 2 --seconds 16 --out state/plan.json
Get-Content state/plan.json -Encoding UTF8
```

يفحص `doctor` حالة أدوات المعالجة والخادم وملفات النطق. ظهور `render_engines: []` صحيح لهذه المرحلة. تبدأ أداة `backend.local` خدمة النموذج على الحلقة المحلية بمفتاح مؤقت وتوقفها بعد الأمر. إذا شغلت `backend.cli doctor` وحده دون خادم فسيظهر أن المخرج غير متاح.

تستطيع تعديل الحقول في ملف الخطة بواسطة محرر نصوص. بعد أي تعديل شغّل الأمر التالي، ثم راجع النسخة الجديدة. لا تعدّل معرف المشروع أو رقم النسخة يدويًا. إذا لم تعدل شيئًا تجاوز هذا الأمر.

```powershell
& $py -m backend.cli edit state/plan.json
```

بعد القراءة والموافقة، استخدم ملفين تملكهما، واحدًا لكل مشهد. يحدد المسار الصريح للمصدر محتوى كل مشهد، ويمكن إدخال نفس الملف مرتين. تبقى نتيجة التجميع في مجلد الحالة ويُنسخ ملف التصدير إلى الوجهة المختارة.

```powershell
& $py -m backend.cli approve state/plan.json
$first = Read-Host "First MP4 path"
$second = Read-Host "Second MP4 path"
& $py -m backend.cli assemble state/plan.json "$first" "$second" --voice kokoro --captions soft --out private/result.mp4
```

- `--reference` مع أمر التخطيط يرفع مرجعًا. تُستخدم الأنواع والوصف النصي في التوجيه. لا تتضمن النسخة الحالية تحليلًا دلاليًا تلقائيًا للبكسلات. تُحدّد المراجع بمعرّفات، ويُختار أول مرجع ملائم افتراضيًا، ويمكن للمراجع تغييره.
- `--mode` يفرض `programmatic` أو `generative`، أو يترك القرار على `auto` أو `hybrid`. لا يجبر الخيار الهجين وجود مسارين إذا كان الأنسب مسارًا واحدًا.
- `--voice kokoro` يشغّل نطقًا إنجليزيًا عبر ONNX. يستعمل `--voice flite` بديلًا عند وجود مرشح Flite. يمكن اختيار `--language ar` عند التخطيط و`--voice off` عند التجميع. أضف ملف WAV مرخصًا اختياريًا باستخدام `--wav`، ويعامل كخلفية منخفضة المستوى لا كتعليق متزامن تلقائيًا. لا يوجد دعم صوت عربي آلي مؤكد.
- خيارات الترجمة `soft` كمسار نصي، و`burn` عند توفر libass والخطوط، و`off`. لإعادة مشهد أضف `--retry-scene 1` إلى أمر التجميع مع مسار إخراج جديد. تُعاد تبعياته وتُستعمل الأجزاء الأخرى من الذاكرة المؤقتة.
- الحد الأعلى 8 مشاهد و120 ثانية للخطة و128 MiB و300 ثانية لكل مدخل و16 أصلًا لكل مشروع. يقبل الرفع MP4 وWAV وPNG وJPEG فقط. تعالج النسخة الإخراج بدقة معاينة 480p و24 إطارًا في الثانية. إذا كان المصدر أقصر من المشهد يُمدد آخر إطار، وإذا كان أطول يُقص. عند تجاوز مدة التعليق يُطلب تعديل الخطة.
- صيغة التجربة الافتراضية MPEG-4 Part 2 وAAC داخل MP4. لا تدّعي هذه النسخة توافق جميع أجهزة Android. اختبر `$env:VIDEOAI_ENCODER="h264_mf"` مع مرمّز Windows متوافق. لا يُضمّن x264 في حزمة التوزيع المخططة.

## خدمة الجهاز والشبكة

```powershell
& $py -m backend.local serve
```

الخدمة على الحلقة المحلية بمنفذ 8765. اقرأ الرمز محليًا في نافذة PowerShell ثانية، ولا تنسخه للمحادثة. استخدم مستخدمًا واحدًا على الجهاز واحفظ مجلد الحالة في مكان خاص. لا تشغل أمر التجميع وخدمة API على نفس مجلد الحالة في آن واحد.

```powershell
$headers = @{Authorization = "Bearer " + (Get-Content state/host.token -Raw)}
Invoke-RestMethod -Uri "http://127.0.0.1:8765/v1/capabilities" -Headers $headers
```

للتجربة على شبكة موثوقة فقط أوقف الوضع السابق وشغّل الأمر التالي. تحدد عنوانًا خاصًا لبطاقة الشبكة المحلية. تصدر الخدمة شهادة محلية وتعرض بصمتها ورمزًا لمرة واحدة صالحًا لدقيقتين. يتعين التحقق من البصمة على العميل قبل إرسال الرمز. لا تعرّض الخدمة للإنترنت. لم يُختبر عميل الهاتف بعد.

```powershell
$ip = Read-Host "Private IPv4 address of the PC"
& $py -m backend.local serve --lan $ip
```

| العملية | الطلب |
|---|---|
| الاقتران وإلغاء جهاز | `POST /v1/pair` مع `code`، ثم `DELETE /v1/devices/{device_id}` من المضيف عند الحاجة. |
| إنشاء واختيار المشروع | `POST /v1/projects` مع `idea, duration_ms, count, language, aspect_ratio, mode`. تعيد `GET /v1/projects` مشاريع صاحب الرمز. |
| رفع ملف | `POST /v1/assets?project_id=...&description=...` ببايتات الملف مباشرة مع Content-Length. قائمة الأصول عبر `GET /v1/projects/{pid}/assets`. |
| تخطيط ومراجعة | `POST /v1/projects/{pid}/plans` ينتظر المخرج. ثم `GET /v1/plans/{pid}` و`PUT /v1/plans/{pid}` مع الخطة كاملة ثم `POST /v1/plans/{pid}/approve` مع رقم `revision`. |
| التنفيذ | `POST /v1/jobs` مع `project_id, revision, request_key, clips, voice, captions`. ترتيب معرّفات المقاطع يطابق ترتيب المشاهد. بدون مقاطع تظهر الأوامر وحالة `blocked`، ويُمنع الادعاء بأن المحركات أنتجت وسائط. |
| التقدم والتحكم | `GET /v1/jobs/{jid}` و`GET /v1/projects/{pid}/jobs` و`POST /v1/jobs/{jid}/cancel` و`POST /v1/jobs/{jid}/scenes/{scene}/retry`. |
| التنزيل | `GET /v1/artifacts/{jid}` مع دعم Range. يمكن طلب `?kind=captions` للترجمة إن أُنشئت. |

هناك عامل تجميع واحد بحجز ملف حصري لكل مجلد حالة، ويستعيد أعمال التشغيل غير المنتهية عند إعادة التشغيل. الإلغاء تعاوني عند حدود الخطوات، وقد يواصل برنامج خارجي الخطوة الحالية حتى انتهائها أو بلوغ المهلة. مهلة الوسائط تسمح بمحاولتين إضافيتين. يُطلب تصحيح خطة المخرج مرة واحدة عند فشل التحقق البنيوي. لا توجد إعادة محاولة تلقائية غير محدودة.

## إعادة الاختبارات

```powershell
$env:VIDEOAI_TEST_CLIP = Read-Host "Absolute path to an MP4 you own"
$env:VIDEOAI_LIVE = "1"
& $py -m backend.local test
```

تشغيل `python -m unittest discover -s tests -v` دون إعداد المتطلبات يتخطى الاختبارات التي تحتاج نموذجًا أو صوتًا أو فيديو. لا يعد الاختبار المتخطى ناجحًا. تضم [نتائج التشغيل المسجلة](evidence/tests.txt) الاختبارات الفعلية. تشرح [قياسات التجميع](evidence/local-run.json) حدود التجربة. يجب إعادة التحقق عند نقل الكود لمنصة أو إصدار مختلف.

## الإيداع والنشر

بعد التأكد من أن فرعي GitHub ما زالا عند نسخة المرحلة الأولى، يعمل سكربت النشر الخارجي من الحزمة المرفقة على دفع الفرعين والوسم معًا دون دفع قسري. الأوامر التالية لتوثيق إنشاء الإصدار من فرع التطوير فقط. لا تعِد إنشاء التزامات أو وسوم موجودة في النسخة الجاهزة.

```powershell
git switch feature/local-director
git add -- backend pipeline skills scripts tests docs README.md THIRD_PARTY_LICENSES.md .gitignore requirements.txt requirements-voice.txt Setup_Phase2.cmd Demo_Phase2.cmd
git diff --cached --check
git commit -m "feat: deliver the local director, skills, assembly and tests"
git switch dev
git merge --ff-only feature/local-director
git switch main
git merge --ff-only dev
git tag -a v0.2.0 -m "Phase 2 local director, skills and media pipeline"
```

للمستودع الجاهز المرفق يكفي النشر والتحقق من المعرّفات التالية، بعد فحص الوجهة أولًا.

```powershell
git remote get-url origin
git ls-remote origin refs/heads/main refs/heads/dev refs/tags/v0.2.0
git push --atomic origin main dev refs/tags/v0.2.0
git ls-remote origin refs/heads/main refs/heads/dev 'refs/tags/v0.2.0^{}'
git rev-parse HEAD
```
