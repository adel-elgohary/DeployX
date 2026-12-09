from common import table, callout, diagram, code

HTML = r"""
<section class="chapter" id="ch2-docker">
  <div class="chapter-band">
    <span class="chapter-kicker">CHAPTER 02</span>
    <span class="chapter-num">02</span>
    <h1>Dockerfile والصورة</h1>
    <p class="chapter-sub">كيف يتحوّل التطبيق من ملفات Python إلى صورة صغيرة وآمنة تعمل في أي مكان</p>
  </div>

  <p>
    بعد أن يعمل التطبيق محليًا، الخطوة التالية هي «تغليفه» في صورة Docker.
    الصورة ليست مجرد نسخ للملفات: هي نظام تشغيل مصغّر + Python + مكتبات +
    كود + إعدادات، كلها مجمّدة في طبقات (layers) قابلة للتكرار. أي بيئة
    تسحب نفس الصورة تحصل على نفس النتيجة بالضبط — وهذه هي نقطة البداية
    لإنهاء مشكلة «الكود شغال عندي بس».
  </p>

  <h2><span class="num">2.1</span>لماذا multi-stage build؟</h2>
  <p>
    لو بنيت الصورة في خطوة واحدة، ستحتاج أدوات البناء (compilers، headers، pip
    caches) داخل صورة الإنتاج. هذا يكبّر الحجم ويزيد <b>سطح الهجوم</b> (كل
    حزمة إضافية قد تحمل CVE). الحل: <b>مرحلتان</b>:
  </p>
  <ul>
    <li><b>Stage 1 (builder):</b> يحوي Python كامل، يبني <code class="inline">wheels</code> (حزم بايثون جاهزة) من <code class="inline">requirements.txt</code> فقط.</li>
    <li><b>Stage 2 (runtime):</b> صورة نظيفة، تنسخ الـ wheels وتثبّتها بدون إنترنت، ثم تنسخ الكود، ثم تحذف الـ wheels. النتيجة: لا compiler ولا build tools في صورة الإنتاج.</li>
  </ul>

  """ + diagram(r"""
  STAGE 1 — builder                    STAGE 2 — runtime
  +--------------------------+         +------------------------------+
  | python:3.12-alpine       |         | python:3.12-alpine           |
  | WORKDIR /build           |         | ENV PYTHONUNBUFFERED=1 ...   |
  | COPY requirements.txt    |         | apk upgrade + tzdata         |
  | pip wheel -> /wheels     |  copy   | adduser appuser (UID 1001)   |
  +--------------------------+  /wheels +------------------------------+
              |                 =====>  | COPY --from=builder /wheels  |
              |                         | pip install --no-index ...   |
              |                         | COPY . .                     |
              |                         | collectstatic                |
              |                         | USER 1001                    |
              |                         | EXPOSE 8000                  |
              |                         | CMD migrate + gunicorn       |
              |                         +------------------------------+
     discarded after build                this is the final image
""", "مقارنة مرحلتي البناء") + r"""

  <h2><span class="num">2.2</span>Dockerfile سطرًا بسطر</h2>
  """ + code("app/Dockerfile", title="app/Dockerfile كامل") + r"""

  <h3>المرحلة الأولى</h3>
  <ul>
    <li><b><code class="inline">FROM python:3.12-alpine AS builder</code></b>: Alpine صغيرة جدًا (~50MB) لكنها تستخدم musl بدل glibc. بعض الحزم قد تحتاج بناء من المصدر، وهذا سبب وجود مرحلة builder منفصلة.</li>
    <li><b><code class="inline">WORKDIR /build</code></b>: مجلد العمل للـ stage.</li>
    <li><b><code class="inline">COPY requirements.txt .</code></b>: ننسخ الملف وحده أولًا. لماذا؟ لأن Docker يخزّن كل تعليمة في layer، وإذا تغيّر الكود فقط دون requirements يُعاد استخدام layer التثبيت من الكاش. لو نسخنا كل الملفات أولًا، لأعاد البناء تثبيت كل المكتبات في كل تغيير صغير.</li>
    <li><b><code class="inline">RUN pip wheel --no-cache-dir --wheel-dir /wheels -r requirements.txt</code></b>: يبني كل الحزم كملفات wheel في <code class="inline">/wheels</code>. <code class="inline">--no-cache-dir</code> يمنع pip من تخزين كاش إضافي داخل الصورة.</li>
  </ul>

  <h3>المرحلة الثانية</h3>
  <ul>
    <li><b><code class="inline">FROM python:3.12-alpine</code></b>: صورة جديدة تمامًا، لا ترث شيئًا من builder إلا ما ننسخه صراحة.</li>
    <li><b><code class="inline">ENV PYTHONDONTWRITEBYTECODE=1</code></b>: يمنع إنشاء ملفات <code class="inline">.pyc</code>، مهم لأن الـ root filesystem للقراءة فقط (read-only) في Kubernetes. لو حاول Python الكتابة سيفشل.</li>
    <li><b><code class="inline">PYTHONUNBUFFERED=1</code></b>: يجعل stdout/stderr بلا buffering، فتظهر السجلات في <code class="inline">kubectl logs</code> فورًا وليس بعد امتلاء الـ buffer.</li>
    <li><b><code class="inline">PIP_NO_CACHE_DIR=1</code></b>: لا كاش pip.</li>
    <li><b><code class="inline">DJANGO_SETTINGS_MODULE=config.settings</code></b>: حتى تعمل أوامر <code class="inline">manage.py</code> داخل الحاوية دون تمرير إعدادات.</li>
    <li><b><code class="inline">apk upgrade --no-cache</code></b>: يحدّث حزم Alpine الأساسية لآخر إصدار أمني وقت البناء — يقلل CVE التي يكتشفها Trivy.</li>
    <li><b><code class="inline">apk add --no-cache tzdata</code></b>: Alpine لا تحوي قاعدة IANA للوقت. بدونها <code class="inline">TIME_ZONE="Africa/Cairo"</code> سيفشل أو يتعامل كـ UTC.</li>
    <li><b><code class="inline">addgroup/adduser -u 1001</code></b>: إنشاء مستخدم غير جذري <code class="inline">appuser</code> بـ UID ثابت 1001. الثبات مهم لأن <code class="inline">securityContext.runAsUser: 1001</code> في Kubernetes يجب أن يطابق مستخدمًا حقيقيًا يملك الملفات. <code class="inline">-s /sbin/nologin</code> يمنع تسجيل الدخول التفاعلي.</li>
    <li><b><code class="inline">mkdir -p /data &amp;&amp; chown -R 1001:1001 /data</code></b>: مجلد قاعدة SQLite، مملوك للمستخدم 1001. عند تثبيت PVC فوقه، <code class="inline">fsGroup: 1001</code> يضمن الصلاحيات.</li>
    <li><b><code class="inline">COPY --from=builder /wheels /wheels</code></b>: نسخ الحزم الجاهزة فقط.</li>
    <li><b><code class="inline">pip install --no-index --find-links=/wheels</code></b>: تثبيت بدون إنترنت (<code class="inline">--no-index</code>) من المجلد المحلي. ثم <code class="inline">rm -rf /wheels</code> لتوفير المساحة.</li>
    <li><b><code class="inline">COPY . .</code></b>: كود التطبيق. <code class="inline">.dockerignore</code> يمنع نسخ <code class="inline">.venv</code> و<code class="inline">db.sqlite3</code> و<code class="inline">__pycache__</code>.</li>
    <li><b><code class="inline">RUN python manage.py collectstatic --noinput</code></b>: ينسخ كل الملفات الثابتة إلى <code class="inline">/app/staticfiles</code> وقت البناء. لأن الـ filesystem في التشغيل read-only، لا يمكن عمل ذلك وقت البدء. WhiteNoise يخدم من هذا المجلد.</li>
    <li><b><code class="inline">USER 1001</code></b>: كل ما يأتي بعد هذا السطر يعمل كمستخدم غير جذري. مهم: لو وضعناه قبل <code class="inline">collectstatic</code> قد تفشل الكتابة؛ لذلك بعدها.</li>
    <li><b><code class="inline">EXPOSE 8000</code></b>: توثيق المنفذ (لا يفتحه فعليًا؛ هذا وصف).</li>
    <li><b><code class="inline">CMD ["sh","-c","python manage.py migrate --noinput &amp;&amp; exec gunicorn ..."]</code></b>: عند بدء الحاوية تُنفّذ migrations على قاعدة PVC، ثم <code class="inline">exec</code> يستبدل shell بـ Gunicorn. استخدام <code class="inline">exec</code> مهم: يجعل Gunicorn هو PID 1، فيستقبل إشارات الإيقاف (SIGTERM) من Kubernetes بشكل صحيح ويُغلق الاتصالات بأمان. <code class="inline">--workers 2</code> يناسب حدود الذاكرة 384Mi.</li>
  </ul>

  <div class="callout warn">
    <div class="callout-title">⚠️ لماذا migrations في الـ CMD وليس في Jenkins؟</div>
    <div class="callout-body">
      لأنه جزء من دورة حياة الحاوية: أي نسخة جديدة تضمن أن قاعدة البيانات مطابقة للكود.
      العيب أن كل بدء يشغّل فحص migrations. في نظام متعدد النسخ يجب استخدام Job منفصل
      (initContainer أو Helm hook) لتجنّب تشغيلها بالتوازي. هنا replica=1 فلا تعارض.
    </div>
  </div>

  <h2><span class="num">2.3</span>.dockerignore: ما لا يجب أن يدخل الصورة</h2>
  """ + code("app/.dockerignore", title="app/.dockerignore") + r"""
  <p>
    كل سطر هنا يمنع ملفًا من الوصول إلى سياق البناء (build context). الأهم:
    <code class="inline">.git/</code> (تاريخ كامل لا نحتاجه)، <code class="inline">*.sqlite3</code>
    (بيانات محلية قد تحوي أسرارًا)، <code class="inline">.venv/</code> (مكتبات النظام)،
    <code class="inline">staticfiles/</code> (يُعاد توليده داخل الصورة).
  </p>

  <h2><span class="num">2.4</span>الاعتماديات: requirements.txt</h2>
  """ + code("app/requirements.txt", title="app/requirements.txt") + r"""
  """ + table(
    ["الحزمة", "الإصدار", "الدور"],
    [
        ["Django", ">=5.2,&lt;5.3", "إطار العمل. النطاق يسمح بتحديثات أمنية داخل 5.2 دون قفز رئيسي."],
        ["gunicorn", "23.0.0", "خادم WSGI للإنتاج: متعدد العمال، يدير الاتصالات، يتعامل مع SIGTERM."],
        ["whitenoise", "6.8.2", "يخدم الملفات الثابتة من داخل العملية نفسها، فلا حاجة لـ Nginx."],
        ["tzdata", ">=2024.1", "قاعدة المناطق الزمنية على Alpine."],
    ],
    widths=["20%", "20%", "60%"],
  ) + r"""

  <h2><span class="num">2.5</span>دورة حياة الصورة</h2>
  """ + diagram(r"""
  app/  --kaniko build-->  OCI image (readit.tar)
                                  |
                                  +--> trivy scan (vulnerabilities)
                                  |
                                  +--> crane push --> ECR :build-N
                                                      :latest
                                                      :stable
                                  |
                                  v
                          EKS pulls :build-N (pinned)
                          Deployment records revision
""", "من كود إلى صورة إلى نشر") + r"""

  <h2><span class="num">2.6</span>البناء محليًا مقابل CI</h2>
  <p>
    محليًا يمكنك استخدام Docker العادي:
  </p>
  <div class="code"><div class="code-title"><span class="dot"></span>bash — build &amp; run محلي</div><pre><code><span class="line"><span class="ln">1</span> cd app</span><span class="line"><span class="ln">2</span> docker build -t readit:local .</span><span class="line"><span class="ln">3</span> docker run --rm -p 8000:8000 \</span><span class="line"><span class="ln">4</span>   -e DJANGO_SECRET_KEY=dev-only-key \</span><span class="line"><span class="ln">5</span>   -e DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost \</span><span class="line"><span class="ln">6</span>   readit:local</span><span class="line"><span class="ln">7</span> curl http://127.0.0.1:8000/healthz/</span></code></pre></div>
  <p>
    لكن في Jenkins لا يوجد Docker daemon. البناء يتم بـ <b>Kaniko</b> داخل
    Pod، وبدون <code class="inline">--push</code>، ثم يُحفظ كـ tar ليفحصه
    Trivy ويرفعه crane. هذه التفاصيل في الفصل ٥.
  </p>

  <h2><span class="num">2.7</span>قرارات حجم وأمان</h2>
  """ + table(
    ["القرار", "الأثر على الحجم", "الأثر على الأمان"],
    [
        ["multi-stage", "يقلل الحجم كثيرًا (لا build tools)", "سطح هجوم أصغر، CVE أقل"],
        ["Alpine + apk upgrade", "~50MB أساس", "حزم محدّثة وقت البناء"],
        ["--no-cache-dir / rm /wheels", "يمنع تراكم ملفات مؤقتة", "لا بقايا build داخل الصورة"],
        ["USER 1001", "—", "لا يمكن للعملية كتابة خارج /tmp و/data"],
        ["readOnlyRootFilesystem (K8s)", "—", "أي محاولة كتابة تفشل بصوت عالٍ"],
        ["tzdata فقط", "بضعة MB", "لا أدوات إضافية غير ضرورية"],
    ],
    widths=["32%", "32%", "36%"],
  ) + r"""

  <div class="callout ok">
    <div class="callout-title">✅ النتيجة</div>
    <div class="callout-body">
      صورة قابلة للتشغيل في أي مكان، تعمل كمستخدم 1001، تحتوي فقط ما تحتاجه،
      وتُنتج <code class="inline">staticfiles</code> مسبقًا لجعل الجذر للقراءة فقط ممكنًا.
      الخطوة التالية: وصف كيف تُشغَّل هذه الصورة داخل Kubernetes.
    </div>
  </div>
</section>
"""
