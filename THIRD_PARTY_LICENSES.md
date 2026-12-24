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
