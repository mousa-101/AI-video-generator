# سجل تدقيق التراخيص والمواد

**النطاق في 25 ديسمبر 2026** — هذه مراجعة للمصادر المنشورة عند اختيار التقنيات. في الوسم الأول لم تُضمّن مكتبات تشغيل خارجية أو أوزان أو أصوات أو خطوط أو وسائط. أداة الفحص تستعمل مكتبة Python القياسية وGit المثبّتين على الجهاز. لا تعني مراجعة صفحة المشروع أن ملفًا ثنائيًا محددًا أو تبعياته قد نال موافقة التوزيع.

## كيف نقرأ القرار؟

- **أصلي** يعني أن الرخصة تغطي الملفات التي يملك المساهمون حق ترخيصها.
- **مرشح** يعني أن الرخصة المنشورة تسمح مبدئيًا بالاستخدام المقصود مع التزامات. يُثبّت الإصدار والبصمة والنصوص قبل إدخاله فعليًا.
- **مشروط** يعني عدم إدراج الملف في التوزيع حتى استيفاء الشرط الموضح، حتى لو كان تحميله مجانيًا.
- **بناء فقط** يعني أن الأداة خارج حزمة المستخدم. يُفحص أي جزء تنسخه إلى الناتج النهائي على حدة.

## النواة والواجهات

| المكوّن والمصدر | الرخصة المنشورة | القرار والالتزام |
|---|---|---|
| [Video.ai](LICENSE) و[نص MIT](https://opensource.org/license/mit) | MIT | أصلي. إبقاء إشعار الحقوق والإذن في النسخ والأجزاء الجوهرية. لا تشمل أوراق الجامعة أو ملفات الآخرين. |
| [CPython 3.12](https://docs.python.org/3.12/license.html) | PSF-2.0 وإشعارات ضمن التوزيع | مرشح. تضمين نص الرخصة والأجزاء الإضافية من توزيعة Windows وأي تعديلات. |
| [SQLite core](https://sqlite.org/copyright.html) | ملك عام وفق المؤلفين | مرشح. استعمال النواة عبر مكتبة Python. لا إضافات تجارية. |
| [FastAPI](https://github.com/fastapi/fastapi/blob/master/LICENSE) و[Pydantic](https://github.com/pydantic/pydantic/blob/main/LICENSE) | MIT لكل مشروع | مرشح. رخصة وإشعار كل مكتبة بما فيها نواة التحقق المجمعة. |
| [Starlette](https://github.com/Kludex/starlette/blob/main/LICENSE.md) و[Uvicorn](https://github.com/Kludex/uvicorn/blob/main/LICENSE.md) | BSD-3-Clause | مرشح. إرفاق النص والإعفاء، وتجنب الإيحاء بتأييد أصحاب الحقوق. استخدام الحد الأدنى من الإضافات. |
| [cryptography](https://github.com/pyca/cryptography/blob/main/LICENSE) | Apache-2.0 أو BSD-3-Clause | مشروط. لاستخدام شهادات الاقتران نختار مسار Apache ونفحص OpenSSL وما يرافق الحزمة. |
| [Flutter](https://github.com/flutter/flutter/blob/master/LICENSE) و[Dart](https://github.com/dart-lang/sdk/blob/main/LICENSE) | BSD-3-Clause | مرشح. حفظ إشعارات المحرك والإضافات والرخص المجمعة وعرضها من شاشة التراخيص. |
| [Kotlin](https://github.com/JetBrains/kotlin) | Apache-2.0 للنواة | مرشح. جسر Android محلي. تدقيق مكتبات وقت التشغيل وما يضيفه Gradle. |
| [Noto Sans](https://github.com/google/fonts/blob/main/ofl/notosans/OFL.txt) و[Noto Sans Arabic](https://github.com/google/fonts/blob/main/ofl/notosansarabic/OFL.txt) | SIL OFL-1.1 | مرشحان دون تعديل. إرفاق نص كل خط وإشعاراته، ومراعاة الأسماء المحجوزة وعدم بيع الخط منفردًا. |
| عناصر التحكم والأيقونات | MIT للعناصر الأصلية | أصلي عند التنفيذ. تجنّب أصول منصات أخرى. افحص أي حزمة أيقونات أو خط يضيفه قالب Flutter تلقائيًا أو أزله. |

## الاستدلال والوسائط

| المكوّن والمصدر | الرخصة المنشورة | القرار والالتزام |
|---|---|---|
| [llama.cpp](https://github.com/ggml-org/llama.cpp/blob/master/LICENSE) | MIT | مرشح. حزمة CPU محلية، مع إشعار المشروع ومراجعة الأجزاء المجمّعة. |
| [Qwen2.5-1.5B-Instruct-GGUF](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/blob/main/LICENSE) | Apache-2.0 | مرشح لملف Q4_K_M من الناشر فقط. لا ينطبق الحكم على جميع أحجام Qwen. |
| [SmolVLM-256M-Instruct](https://huggingface.co/HuggingFaceTB/SmolVLM-256M-Instruct) | Apache-2.0 | مرشح لتحليل المدخلات. تدقيق ملفات المعالج والرموز والمكونات المرفقة. |
| [Wan T2V 1.3B](https://huggingface.co/Wan-AI/Wan2.1-T2V-1.3B-Diffusers) و[Wan VACE 1.3B](https://huggingface.co/Wan-AI/Wan2.1-VACE-1.3B-diffusers) | Apache-2.0 حسب بطاقتي الأوزان | مرشحان. توثيق كل ملف والمشفّر وVAE والرموز وقراءة تنبيهات الاستخدام. التحقق من الإصدار منفصل عن [مرجع VACE](https://github.com/ali-vilab/VACE). |
| [Diffusers](https://github.com/huggingface/diffusers/blob/main/LICENSE) و[Transformers](https://github.com/huggingface/transformers/blob/main/LICENSE) و[Accelerate](https://github.com/huggingface/accelerate/blob/main/LICENSE) | Apache-2.0 | مرشحة. تتيح محرك Wan وتحميل المكونات عند الحاجة. حفظ التراخيص وملفات NOTICE إن وجدت وتحديد التعديلات. |
| [Safetensors](https://github.com/safetensors/safetensors/blob/main/LICENSE) و[SentencePiece](https://github.com/google/sentencepiece/blob/master/LICENSE) | Apache-2.0 | مرشحان لتحميل الأوزان والرموز. لا تشغيل لشيفرة مستودع بعيد تلقائيًا. |
| [PyTorch](https://github.com/pytorch/pytorch/blob/main/LICENSE) | BSD-3-Clause للنواة ورخص إضافية للحزم | مشروط. مراجعة عجلات CPU وGPU كل على حدة، وتجنب توزيع برامج تشغيل أو حزم تسريع مغلقة ضمن USB. |
| [Optimum Quanto](https://github.com/huggingface/optimum-quanto) | Apache-2.0 | مشروط باختبار التكميم والتبعيات والمساحة والجودة. لا أوزان محوّلة من طرف مجهول. |
| [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) و[كود Kokoro](https://github.com/hexgrad/kokoro/blob/main/LICENSE) و[Misaki](https://github.com/hexgrad/misaki/blob/main/LICENSE) | Apache-2.0 للمشاريع والأوزان المعلنة | مشروط. مراجعة ملف الصوت الإنجليزي المقترح `af_heart` وحقوق الصوت وقواميس النطق وأي مكونات تلقائية. لا نضمّن eSpeak NG أو غيره دون تدقيق مستقل. إذا تعذر التخليص يبقى اختبار TTS مفتوحًا. |
| [FFmpeg وffprobe](https://ffmpeg.org/legal.html) | LGPL-2.1-or-later للبناء المحدود | مشروط. حفظ إعدادات البناء والكود المطابق وتعليمات الاستبدال والإشعارات. لا يُعتمد ملف عشوائي من الإنترنت. |
| [libass](https://github.com/libass/libass/blob/master/COPYING) | ISC | مشروط. يتيح الترجمة وتخطيط النص. تدقيق FreeType وHarfBuzz وFriBidi وأي مكتبات مرتبطة في البناء الفعلي. |
| H.264 وAAC وترميزات النظام | شروط مستقلة حسب الترميز والأقاليم | مشروط. استخدام مرمّز نظام متاح دون شراء. لا يُقدّم ضمان بإعفاء الاستخدام التجاري عالميًا من حقوق براءات الترميز. |
| ملفات المستخدم والصوت والمؤثرات | حقوق مالكها أو CC0 موثّق للأصول المختارة | لا أصول خارجية مضمّنة. لا موسيقى افتراضية ولا مكتبة مؤثرات مجهولة. إثبات حق الاستعمال والتعديل والنشر قبل أي مثال موزّع. |

## أدوات التطوير والتقارير

| المصدر | الرخصة أو النطاق | الإجراء |
|---|---|---|
| [Git](https://git-scm.com/about/free-and-open-source) و[GitHub CLI](https://github.com/cli/cli/blob/trunk/LICENSE) | GPL-2.0 لـGit وMIT لأداة gh | بناء فقط. أدوات منفصلة. لا يلزم حساب GitHub لتشغيل المنتج. |
| [Visual Studio Community](https://visualstudio.microsoft.com/vs/community/) و[أدوات Windows](https://docs.flutter.dev/platform-integration/windows/setup) | استعمال مجاني ضمن أهلية وشروط Microsoft | بناء فقط. ليست أدوات مفتوحة المصدر بالكامل. لا توزيع للمثبت، وفحص رخص ملفات تشغيل C++ المضافة. |
| [Android SDK/NDK](https://developer.android.com/studio/terms) | اتفاقية أدوات Android ورخص مكونات | بناء فقط. لا إرفاق SDK أو صور الأنظمة. تدقيق الأدوات الأصلية التي تدخل APK. |
| [pytest](https://github.com/pytest-dev/pytest/blob/main/LICENSE) | MIT | بناء فقط. لا يُشحن مع بيئة العميل. |
| [Mermaid](https://github.com/mermaid-js/mermaid/blob/develop/LICENSE) و[Mermaid CLI](https://github.com/mermaid-js/mermaid-cli/blob/master/LICENSE) | MIT | أدوات المرحلة السادسة فقط. لا متصفح أو حزمة Node في تطبيق المستخدم. يلزم حسم تعليمات الرسوم أولًا. |

## شروط الإفراج عن الملف الفعلي

1. تثبيت الإصدارات ومعرّفات المراجعات لكل منصة. إنشاء قائمة لكل اعتماد مباشر ومتعدٍّ من ملفات القفل ومن فحص مجلد Windows ومحتويات APK وبيان الأوزان. تسجّل لكل عنصر هوية وتجزئة SHA-256 ومصدرًا ونص الرخصة وتاريخ المراجعة ومكان النسخ وقرار الشحن.
2. إرفاق نصوص الرخص وحقوق المؤلفين وملفات NOTICE المطبقة، ووصف التعديلات على المواد المشتقة. مراجعة [شروط Apache-2.0](https://www.apache.org/licenses/LICENSE-2.0) و[OFL](https://openfontlicense.org/) لكل عنصر. استبعاد كل رخصة مجهولة أو بحثية فقط أو غير تجارية أو موزع غير مأذون.
3. تكوين FFmpeg على أساس `--disable-gpl --disable-nonfree --disable-version3 --enable-shared --disable-static` ثم تدقيق التبعيات المفعّلة وإخراج `ffmpeg -buildconf` و`ffmpeg -L`. لا نضيف x264 أو x265 أو مكتبات غير متوافقة. تُقدّم الشيفرة المطابقة والتعديلات ووصفات البناء ووسيلة إعادة الربط والاستبدال. يتطلب Android تحققًا من إمكان إعادة بناء الحزمة بمكتبة معدلة وتوقيعها بمفتاح المستخدم. لا ينشر مفتاح المطور.
4. مراجعة عيّنات العرض منفردة من حيث مصدر الوسائط والأصوات والإذن بتصوير الأشخاص والعلامات والحقوق النافذة. يُسجّل أي عنصر غير محسوم كمانع للتوزيع. لا يكتسب التطبيق حقًا في المدخلات بمجرد رفعها.
5. توقيع صاحب الحق وحده على إقرار الجامعة للأجزاء التي يملكها. يحتاج التنازل غير المشروط مراجعة مستقلة لأن MIT تشترط إبقاء الإشعار. لا نرفق توقيعًا بالنيابة عن الطالب. تُحفَظ مستندات الجامعة الخاصة خارج Git.

**حد الضمان** — يمكن تصميم التطبيق دون خدمات مدفوعة وانتقاء مواد ذات تراخيص تسمح بالاستخدام التجاري ضمن شروطها. وجود ترخيص مفتوح لا يمحو حقوق التأليف ولا يضمن خلو كل مخرج من حقوق الغير. [مكتب حقوق النشر الأمريكي](https://www.copyright.gov/ai/) يميّز مساهمة الإنسان في المخرجات ضمن القانون الأمريكي. لا نعمّم ذلك على الأردن أو ندّعي إجازة قانونية شاملة.

## المرحلة الثانية — ما دخل مسار الاختبار

لا تحتوي حزمة المصدر على أي توزيع ثنائي للمكتبات أو الأصوات أو الأوزان أو الفيديو. ينزل المستخدم الموارد من المنبع عبر أداة إعداد منفصلة. تسجل [قائمة التنزيلات](scripts/fetch_local.py) مصادر الملفات الستة وأحجامها وبصماتها. تطابقت بصمات Qwen ونسختي llama.cpp ونسخة FFmpeg لويندوز مع بيانات الملفات التي نشرها أصحابها. حُسبت بصمتا ملفات محوّل Kokoro محليًا لتثبيت نسختهما، ولا تمثلان توقيعًا من الناشر.

| العنصر | مصدر المراجعة | حدود الاستخدام |
|---|---|---|
| [llama.cpp b13707](https://github.com/ggml-org/llama.cpp/releases/tag/b13707) و[ملف Qwen المحدد](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/tree/91cad51170dc346986eccefdc2dd33a9da36ead9) | MIT، Apache-2.0 | خدمة CPU محلية. فحص منفصل لتبعيات البناء الثنائي قبل الحزم. |
| [Kokoro ONNX 0.4.9](https://github.com/thewh1teagle/kokoro-onnx) و[ONNX Runtime](https://github.com/microsoft/onnxruntime/blob/main/LICENSE) | MIT لطبقة Python وللنواة | نسخة النطق الاختبارية من [تحويل ONNX](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0). يجب مراجعة مصدر التحويل وملف الأصوات المجمع وحقوق كل صوت قبل إعادة التوزيع. |
| [eSpeak NG](https://github.com/espeak-ng/espeak-ng) و[phonemizer-fork](https://pypi.org/project/phonemizer-fork/) و[espeakng-loader](https://github.com/thewh1teagle/espeakng-loader) | عائلة GPLv3 لمكونات النطق. بيانات رخصة حزمة المحمل وحدها لا تكفي. | يستخدم Kokoro في عملية منفصلة هذه المكونات لإعداد النطق. لا يفترض الفصل وحده جواز الدمج تحت MIT. يوقف شحنها حتى مراجعة الالتزامات والكود المصدري المناظر والرخص. |
| [Flite](https://github.com/festvox/flite/blob/master/COPYING) | إذن CMU مع الاحتفاظ بالشروط وتحديد التعديلات ومنع الإيحاء بالتأييد | بديل فعلي إن توفر المرشح في FFmpeg. مراجعة ترخيص الصوت SLT بصورة مستقلة قبل الشحن. |
| [FFmpeg Windows](https://github.com/FFmpeg-Builds/FFmpeg-Builds/releases/tag/autobuild-2026-12-24-14-01) | بناء LGPL مشترك حسب تسمية الناشر | أداة تطوير اختيارية. جرى التحقق من بصمة الأرشيف ومحتوياته دون تشغيله. يلزم تدقيق الإصدار الفعلي والمصادر لاحقًا. بيئة Debian استخدمت FFmpeg مثبتًا خارجيًا دون إعادة توزيعه. |
| [HTTPX](https://github.com/encode/httpx/blob/master/LICENSE.md) و[NumPy](https://github.com/numpy/numpy/blob/main/LICENSE.txt) | BSD-3-Clause للنواة | إبقاء notices والتأكد من المكتبات الأصلية. |
| ملف اختبار TeX Live | عيّنة محلية صامتة موجودة في بيئة الاختبار | استُخدمت لقياس المزامنة فقط. لا توجد نسخة من المدخل أو المخرج ضمن Git أو الحزمة. استعمل فيديو خاصًا بك للتجربة. |

يحتوي [سجل حزم الاختبار](docs/evidence/python-packages.tsv) على الحزم المعنية ونسخها المرصودة في بيئة الاختبار. لا يثبت اكتمال مراجعة توزيع ويندوز. لا تقوم أداة الإعداد بإعادة ترخيص مكونات الطرف الثالث. يوجد فرق بين السماح بتجربة مكون محليًا والسماح بتوزيعه ضمن منتج تجاري.

## تدقيق المرحلة الثالثة

لا تُحزَم الأوزان ولا الأدوات التنفيذية ولا الخطوط ولا أصول الاختبار في نسخة المصدر. هذه قائمة المكونات التي استُخدمت للتجربة الفعلية. تصف الروابط مصادرها، ويبقى تدقيق الحزم التي ستُنقل للمستخدم في مرحلة التوزيع إجراءً مستقلاً.

| المكوّن | الترخيص المعلن | الاستخدام والقيود |
|---|---|---|
| [Wan 2.1 VACE 1.3B](https://huggingface.co/Wan-AI/Wan2.1-VACE-1.3B-diffusers/tree/ec4d2cb062b548996b179d493fdd05340de702a1) | Apache-2.0 في بطاقة الناشر | المحوّل وVAE والمجدول وملفات التهيئة والترميز. لا يُحمّل مشفّر النص الكامل ولا حزمة T2V المنفصلة. لا توجد ملفات أمثلة ناشر ضمن البيان. |
| [Google UMT5-XXL](https://huggingface.co/google/umt5-xxl) و[تحويل city96](https://huggingface.co/city96/umt5-xxl-encoder-gguf/tree/b535255bee98c2b0a59ea7c0ae2dcd0c6657b3b7) | Apache-2.0 في البطاقتين | المشفّر وحده Q8_0 من طرف ثالث. يثبت [البيان](engines/wan.json) مستودع كل أصل ومراجعته وحجمه وبصمته. الاحتفاظ ببيان التحويل وأسماء مؤلفي المصدر والإشعارات عند التوزيع. |
| [gguf 0.17.1](https://pypi.org/project/gguf/0.17.1/) و[psutil 7.2.2](https://github.com/giampaolo/psutil/blob/master/LICENSE) | MIT وBSD-3-Clause | قراءة أوزان GGUF ومراقبة الذاكرة. حفظ الإشعارات. يقتصر تجاوز قراءة بيانات الترميز المكررة على ملفات محددة البصمة. |
| [SentencePiece](https://github.com/google/sentencepiece/blob/master/LICENSE)، [Safetensors](https://github.com/huggingface/safetensors/blob/main/LICENSE)، [ftfy](https://github.com/rspeer/python-ftfy/blob/main/LICENSE.txt) للمؤلفة Robyn Speer | Apache-2.0 | مكونات داعمة لبيئة Diffusers وTransformers. تسري أحكام الإشعارات والنسخ المعدلة. |
| [DejaVu Sans](https://github.com/dejavu-fonts/dejavu-fonts/blob/master/LICENSE) | شروط Bitstream Vera وإضافات DejaVu المنصوص عليها في ملف الخط | خط نظام في تجربة Debian. لا يُنقل مع الشيفرة. يجب التحقق من خط التعويض وتغطية العربية على Windows. |
| [أمثلة mwe](https://ctan.org/pkg/mwe) | ملفات اختبار محلية موجودة مسبقًا | استُخدم مرجع PNG ومقطع MP4 محليان لفحص مسارات الإدخال دون تضمين الأصل أو تصدير ناتج مشتق منه ضمن المستودع أو حزمة التسليم. استخدم وسائطك الخاصة في العرض. |

يستعرض [سجل حزم عامل الفيديو](docs/evidence/video-packages.tsv) إصدارات بيئة اختبار Linux وإعلانات ترخيص الحزم الأربعين. راجع أيضًا [سجل الخدمة والصوت](docs/evidence/python-packages.tsv). كانت بيئة تجربة الاستدلال مستقلة عن بيئة الصوت. سجلات الحزم مستندات قياس وليست ملفات تثبيت أو دليلًا على تدقيق كل شيفرة مضمّنة في عجلات ثنائية. عند الشحن، تلزم مراجعة المكونات الأصلية وملفات NOTICE والرخص المركبة، ومنها اعتمادات PyTorch وNumPy وPillow، وواجبات إتاحة الملفات الخاضعة لـ MPL وإشعاراتها. لا يتضمن المشروع حزم تسريع مغلقة أو مفاتيح وصول. لا تكفل رخصة الأوزان خلو كل مخرج من حقوق أطراف أخرى.
