# إدارة المستودع والنشر

## النسخة الجاهزة

المجلد المستخرج يحتوي سجل Git محليًا. افتح PowerShell داخل المجلد الذي يحتوي `README.md` و`.git`. استخدم فحص الحالة أولًا. لا تعد إنشاء الوسم أو الالتزام على النسخة الجاهزة. إذا لم يكن `gh` متاحًا، ثبّت [GitHub CLI](https://cli.github.com/) من الناشر. حساب GitHub مستقل عن حساب التطبيق.

```powershell
git status --short --branch
git log -1 --oneline --decorate
git branch --list
git tag --list
git fsck --full
py -3.12 scripts/verify_phase1.py
```

تُشير `main` و`dev` و`v0.1.0` في تسليم المرحلة الأولى إلى الالتزام نفسه. في نسخة سليمة من التسليم الأول لا توجد تغييرات ملفات. إذا وجد Git تعديلات غير متوقعة افحصها قبل الرفع. قد يطلب Git بيانات مؤلفك عند إنشاء التزامات قادمة، ويكفي ضبطها محليًا بهويتك المعتمدة.

## نشر مستودع جديد خاص

يُستخدم هذا المسار مرة واحدة فقط عندما لا يوجد مستودع باسم `VideoAI` في الحساب المقصود ولا يوجد اسم بعيد `origin`. استخدم المتصفح لتسجيل الدخول وتحقق من الحساب الظاهر. لا تضع رمزًا أو كلمة مرور في المستودع. أوقف التنفيذ على أول خطأ.

```powershell
gh auth login --hostname github.com --git-protocol https --web
gh auth setup-git
gh auth status --hostname github.com
gh api user --jq .login
git remote -v
git switch main
gh repo create VideoAI --private --source=. --remote=origin
git push --atomic origin main dev refs/tags/v0.1.0
git fetch origin
git branch --set-upstream-to=origin/main main
git branch --set-upstream-to=origin/dev dev
git ls-remote origin refs/heads/main refs/heads/dev 'refs/tags/v0.1.0^{}'
gh repo view --json url,visibility
```

تُطابَق المعرّفات الثلاثة عن بُعد مع `git rev-parse HEAD`. يعرض الأمر الأخير الرابط وحالة الخصوصية. أمر الإنشاء موثق في [دليل GitHub CLI](https://cli.github.com/manual/gh_repo_create). لا تستخدم دفعًا قسريًا عند التعارض. إبقاء المستودع خاصًا أولًا يحمي تسليم الطالب ولا يغيّر رخصة MIT.

## إذا كان المستودع موجودًا وفارغًا مسبقًا

بعد المصادقة، استخدم هذا المسار عوضًا عن أمر إنشاء المستودع. أدخل عنوان HTTPS الذي تتحقق من ملكيته. يتوقع هذا المقطع نسخة جديدة بلا `origin`. إذا كان الاسم موجودًا، افحص `git remote get-url origin` قبل اتخاذ قرار. يمنع المقطع الدفع إذا تعذر الفحص أو وُجدت فروع أو وسوم.

```powershell
$repo = Read-Host "Enter the empty GitHub repository HTTPS URL"
$refs = git ls-remote --heads --tags $repo
if ($LASTEXITCODE -ne 0 -or $refs) { throw "Remote unavailable or not empty" }
git remote add origin $repo
if ($LASTEXITCODE -ne 0) { throw "Cannot add remote" }
git push --atomic origin main dev refs/tags/v0.1.0
if ($LASTEXITCODE -ne 0) { throw "Push failed" }
git fetch origin
git branch --set-upstream-to=origin/main main
git branch --set-upstream-to=origin/dev dev
git ls-remote origin refs/heads/main refs/heads/dev 'refs/tags/v0.1.0^{}'
```

## سجل إنشاء المرحلة الأولى من ملفات بلا سجل سابق

هذه الأوامر لتوثيق التأسيس فقط. تستخدم داخل مجلد الملفات المرفقة إذا فُقد مجلد Git بالكامل. يلزم تعريف هوية Git قبل الالتزام. عند وجود المستودع الجاهز تجاوز هذا القسم. إجراء التأسيس مجددًا ينشئ هوية التزام جديدة.

```powershell
git init -b main
git add -- .gitattributes .gitignore LICENSE README.md THIRD_PARTY_LICENSES.md app_ui backend docs engines pipeline report scripts skills
git diff --cached --check
py -3.12 scripts/verify_phase1.py
git commit -m "docs: define Video.ai architecture, license review and release workflow"
git branch dev
git tag -a v0.1.0 -m "Phase 1 architecture and repository baseline"
```

## سياسة المراحل اللاحقة

تبدأ كل ميزة من `dev` بفرع مثل `feature/local-director`. التزامات صغيرة بالإنجليزية تبدأ بمعنى واضح مثل `feat` أو `fix` أو `test` أو `docs`. بعد نجاح الاختبارات تُدمج الميزة في `dev` ثم تنقل النسخة المستقرة إلى `main` ويُنشأ وسم المرحلة. تُرفع الفروع والوسم ويتأكد تطابق المعرّفات، ثم يُطلب الإذن بالمرحلة التالية. يبقى مفتاح APK وأوزان النماذج والملفات المؤقتة ومرفقات الطالب خارج سجل Git.

## سجل المرحلة الثالثة

عند استخدام الحزمة الجاهزة، الالتزامات والوسم موجودة مسبقًا. انشرها من جذر الحزمة عبر `Publish_Phase3.cmd` أو `bash publish.sh`. يتأكد الناشر من الفرعين والوسم والنسخة السابقة ويرفض الكتابة إذا اختلف السجل. لا حاجة لنقل الملفات فوق مجلد قديم. لا يُستخدم الدفع القسري.

هذه الأوامر توثق خطوات الإنشاء من شجرة عمل تستند إلى إصدار المرحلة الثانية، بعد وجود تغييرات المرحلة الثالثة. لا تُعِد إنشاء الالتزامات في الحزمة.

```bash
git switch dev
git switch -c feature/dual-engines
git add -- backend/api.py backend/cli.py backend/contracts.py backend/demo.py backend/director.py engines/*.py engines/wan.json pipeline/jobs.py skills/registry.py requirements.txt requirements-video.txt Demo_Phase3.cmd
git diff --cached --check
git commit -m "feat: render motion timelines and Wan VACE scenes with explicit CPU fallback"
git add -- tests/test_phase2.py tests/test_phase3.py
git diff --cached --check
git commit -m "test: exercise rendering, forced modes, cache recovery and real guided inference"
git add -- README.md THIRD_PARTY_LICENSES.md docs engines/README.md
git diff --cached --check
python scripts/verify_phase1.py
git commit -m "docs: record dual engine setup, measured limits and license evidence"
git switch dev
git merge --ff-only feature/dual-engines
git switch main
git merge --ff-only dev
git tag -a v0.3.0 -m "Phase 3 dual video engines and hardware-aware routing"
git fsck --full
git push --atomic origin refs/heads/main:refs/heads/main refs/heads/dev:refs/heads/dev refs/tags/v0.3.0:refs/tags/v0.3.0
git ls-remote origin refs/heads/main refs/heads/dev 'refs/tags/v0.3.0^{}'
```
