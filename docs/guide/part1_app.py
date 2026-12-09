from common import table, callout, diagram, code, h2, h3

HTML = r"""
<section class="chapter" id="ch1-app">
  <div class="chapter-band">
    <span class="chapter-kicker">CHAPTER 01</span>
    <span class="chapter-num">01</span>
    <h1>تطبيق Readit: Django من أول سطر</h1>
    <p class="chapter-sub">الموديلات، الـ views، القوالب، الاختبارات، وكل ملف في تطبيق المنتدى</p>
  </div>

  <p>
    هذا الفصل هو الأطول لأنه يغطي قلب المشروع: تطبيق <b>Readit</b>. سنبدأ من
    فكرة Django نفسها، ثم نفتح كل ملف بالكود الحقيقي ونشرحه. الهدف أن تفهم
    ليس فقط «ماذا يفعل السطر» بل «لماذا كُتب بهذه الطريقة» و«أي مشكلة كان
    يحل». كثير من الأسطر القصيرة هنا تمنع أخطاء كبيرة: استعلام واحد بدل
    مئات، تحقق من إعادة التوجيه، منع تعديل منشور شخص آخر، وهكذا.
  </p>

  <h2><span class="num">1.1</span>Django في دقيقة: نمط MTV</h2>
  <p>
    Django يتبع نمط <b>MTV</b> (Model–Template–View):
  </p>
  <ul>
    <li><b>Model</b>: تمثيل الجداول في قاعدة البيانات عبر ORM. كل class = جدول، كل حقل = عمود.</li>
    <li><b>Template</b>: HTML مع لغة قوالب صغيرة (<code class="inline">{{ }}</code> و<code class="inline">{% %}</code>).</li>
    <li><b>View</b>: دالة (أو class) تستقبل <code class="inline">request</code> وترجع <code class="inline">response</code>. هي «المتحكم» فعليًا.</li>
    <li><b>URLconf</b>: خريطة من مسار URL إلى view.</li>
  </ul>
  <p>
    دورة حياة الطلب باختصار: الخادم يستقبل HTTP → middleware بالترتيب →
    URL resolver يختار view → view تقرأ/تكتب عبر ORM → template تُرندَر →
    response ترجع عبر middleware بالعكس. أي خطأ في الأمان (CSRF، الجلسات،
    الهيدرز) يمر عبر middleware، ولهذا ترتيبها مهم.
  </p>
  """ + diagram(r"""
HTTP request
   |
   v
+--------------------- Django middleware (top -> down) ---------------------+
| Security -> WhiteNoise -> Session -> Common -> CSRF -> Auth -> Messages   |
| -> XFrameOptions                                                            |
+-------------------------------------+--------------------------------------+
                                      |
                                      v
                              URL resolver (config/urls.py)
                                      |
                    +-----------------+-----------------+
                    |                 |                 |
                 /healthz/         /admin/          / (forum.urls)
                    |                 |                 |
                 JsonResponse     admin site        view function
                                                       |
                                                       v
                                              ORM <-> SQLite (/data)
                                                       |
                                                       v
                                              Template render
                                                       |
                                                       v
                            response (middleware bottom -> up)
""", "دورة حياة الطلب داخل Django") + r"""

  <h2><span class="num">1.2</span>هيكل المشروع وملفات الإقلاع</h2>
  <p>
    مشروع Django الواحد يحتوي عادة على <b>project package</b> (هنا
    <code class="inline">config</code>) و<b>تطبيق واحد أو أكثر</b> (هنا
    <code class="inline">forum</code>). ملف <code class="inline">manage.py</code>
    هو نقطة الدخول لكل الأوامر الإدارية.
  </p>
  """ + code("app/manage.py", title="app/manage.py — نقطة الدخول") + r"""
  <p>
    أهم سطرين: <code class="inline">DJANGO_SETTINGS_MODULE=config.settings</code>
    يخبر Django أين الإعدادات، و<code class="inline">execute_from_command_line</code>
    يمرّر الأمر (<code class="inline">runserver</code>، <code class="inline">test</code>،
    <code class="inline">migrate</code>…) إلى Django. وجود هذا الملف في <code class="inline">app/</code>
    هو سبب أن كل أوامر CI تبدو <code class="inline">cd app &amp;&amp; python manage.py …</code>.
  </p>
  """ + code("app/config/wsgi.py", title="app/config/wsgi.py — نقطة دخول Gunicorn") + r"""
  <p>
    Gunicorn لا يعرف Django؛ هو يعرف «كائن WSGI» فقط. السطر
    <code class="inline">application = get_wsgi_application()</code> ينشئ هذا الكائن،
    ولهذا ينتهي أمر التشغيل بـ <code class="inline">gunicorn config.wsgi:application</code>.
    ملف <code class="inline">asgi.py</code> هو نفس الفكرة ولكن للـ ASGI (WebSockets/async)،
    وغير مستخدم هنا لأن التطبيق متزامن.
  </p>
  """ + code("app/forum/apps.py", title="app/forum/apps.py") + r"""
  <p>
    <code class="inline">apps.py</code> يعرّف اسم التطبيق داخل Django. بسيط، لكنه
    مطلوب ليتعرّف Django على <code class="inline">forum</code> كتطبيق مستقل له
    models/templates/migrations.
  </p>

  <h2><span class="num">1.3</span>settings.py سطرًا بسطر</h2>
  <p>
    هذا الملف هو «عقد التشغيل» بين الكود والبيئة. لاحظ الفلسفة: كل قيمة
    حساسة أو متغيّرة تأتي من متغير بيئة، مع fallback آمن للتطوير المحلي فقط.
    في Kubernetes تأتي القيم من ConfigMap وSecret.
  </p>
  """ + code("app/config/settings.py", title="app/config/settings.py (1–153)") + r"""

  <h3>المقطع ١: الاستيراد وBASE_DIR ودوال البيئة</h3>
  <p>
    <code class="inline">BASE_DIR = Path(__file__).resolve().parent.parent</code>
    يحسب جذر المشروع (<code class="inline">app/</code>) صعودًا درجتين من
    <code class="inline">config/settings.py</code>. كل المسارات النسبية تُبنى منه،
    فتعمل الصورة داخل الحاوية كما تعمل محليًا.
  </p>
  <p>
    <code class="inline">env_bool</code> يحوّل نص متغير البيئة إلى boolean حقيقي.
    لماذا؟ لأن متغيرات البيئة دائمًا strings؛ فالقيمة <code class="inline">"false"</code>
    تعتبر <b>truthy</b> في بايثون لو استخدمت <code class="inline">bool(os.environ.get(...))</code>.
    هنا نقبل فقط <code class="inline">1/true/yes/on</code> (بحروف صغيرة) وإلا False.
    <code class="inline">env_list</code> يقسّم على الفاصلة وينظّف الفراغات، مفيد
    لـ <code class="inline">ALLOWED_HOSTS</code> و<code class="inline">CSRF_TRUSTED_ORIGINS</code>.
  </p>

  <h3>المقطع ٢: الأمان الأساسي</h3>
  <ul>
    <li><b>SECRET_KEY</b>: مفتاح توقيع الجلسات وكلمات المرور المؤقتة. القيمة الاحتياطية للتطوير فقط؛ في K8s تأتي من Secret <code class="inline">readit-secrets</code>. لو تسرّب، يمكن تزوير جلسات — لذلك لا يُكتب في Git.</li>
    <li><b>DEBUG</b>: افتراضيًا <code class="inline">False</code> (عكس ما يفعل Django الافتراضي). هذا قرار أمان: لو نسيت ضبطه في الإنتاج، لا تعرض stack traces للمستخدمين.</li>
    <li><b>ALLOWED_HOSTS</b>: يمنع هجمات Host header. في الـ lab نضع <code class="inline">*</code> لأن ALB DNS غير ثابت، وهذا مذكور كقيد.</li>
    <li><b>CSRF_TRUSTED_ORIGINS</b>: مطلوب فقط عند وجود دومين/بروتوكول مختلف عن الأصل؛ فارغ هنا لأن الوصول HTTP.</li>
    <li><b>SECURE_PROXY_SSL_HEADER</b>: يخبر Django أن يثق بهيدر <code class="inline">X-Forwarded-Proto</code> القادم من ALB، حتى يعرف أن الطلب HTTPS لو أضفنا شهادة مستقبلًا (يمنع redirect loops).</li>
  </ul>

  <h3>المقطع ٣: التطبيقات والـ middleware</h3>
  <p>
    <code class="inline">INSTALLED_APPS</code> يفعّل مكوّنات Django القياسية:
    admin (لوحة الإدارة)، auth (المستخدمون والصلاحيات)، contenttypes (أنواع
    الموديلات)، sessions (الجلسات)، messages (رسائل flash)، staticfiles
    (جمع الملفات الثابتة)، ثم تطبيقنا <code class="inline">forum</code>.
  </p>
  <p>
    ترتيب <code class="inline">MIDDLEWARE</code> ليس عشوائيًا:
  </p>
  """ + table(
    ["Middleware", "دوره", "لماذا في هذا الموضع"],
    [
        ["SecurityMiddleware", "HSTS, SSL redirect, headers أمان", "أول واحد ليطبّق على كل request/response."],
        ["WhiteNoiseMiddleware", "خدمة الملفات الثابتة من Gunicorn", "بعد Security ومباشرة قبل الباقي ليرد بسرعة على /static."],
        ["SessionMiddleware", "قراءة/كتابة session cookie", "قبل Auth لأنها تعتمد عليه."],
        ["CommonMiddleware", "APPEND_SLASH وتحويلات عامة", "بعد الجلسة وقبل التحقق."],
        ["CsrfViewMiddleware", "حماية CSRF لكل POST", "يجب أن يسبق الوصول للـ view."],
        ["AuthenticationMiddleware", "يحوّل session إلى request.user", "بعد Session، وقبل Messages/Auth views."],
        ["MessageMiddleware", "رسائل flash بين الطلبات", "يعتمد على session."],
        ["XFrameOptionsMiddleware", "منع clickjacking", "آخر واحد ليضيف الهيدر لكل response."],
    ],
    widths=["26%", "34%", "40%"],
  ) + r"""

  <h3>المقطع ٤: القوالب وWSGI</h3>
  <p>
    <code class="inline">APP_DIRS=True</code> يجعل Django يبحث عن
    <code class="inline">templates/</code> داخل كل تطبيق؛ لهذا القوالب في
    <code class="inline">forum/templates/forum/</code> تُوجد باسم
    <code class="inline">forum/home.html</code>. الـ context processors تضيف
    <code class="inline">request</code>، <code class="inline">user</code>،
    و<code class="inline">messages</code> لكل قالب تلقائيًا — ولهذا تستطيع
    كتابة <code class="inline">{{ user.username }}</code> في أي template.
  </p>

  <h3>المقطع ٥: قاعدة البيانات</h3>
  <p>
    <code class="inline">NAME = os.environ.get("SQLITE_PATH") or BASE_DIR / "db.sqlite3"</code>:
    في Kubernetes نضبط <code class="inline">SQLITE_PATH=/data/db.sqlite3</code>
    حيث `/data` هو mount للـ PVC. محليًا يعود إلى ملف داخل `app/`.
    SQLite اختيار واعٍ: صفر تكلفة وصفر إدارة، لكنه ملف واحد لا يصلح
    لعدة pods على nodes مختلفة، ولهذا <code class="inline">replicas: 1</code>
    و<code class="inline">strategy: Recreate</code> (الفصل ٣).
  </p>

  <h3>المقطع ٦: المصادقة</h3>
  <p>
    المدقّقات الأربعة تمنع كلمات مرور ضعيفة/شائعة/رقمية/قريبة من اسم المستخدم.
    <code class="inline">LOGIN_URL="login"</code> يجعل <code class="inline">@login_required</code>
    يحوّل الزائر إلى <code class="inline">/login/?next=...</code>، و
    <code class="inline">LOGIN_REDIRECT_URL="home"</code> يرجعه للرئيسية بعد الدخول.
  </p>

  <h3>المقطع ٧: اللغة والوقت</h3>
  <p>
    <code class="inline">TIME_ZONE="Africa/Cairo"</code> مع
    <code class="inline">USE_TZ=True</code>: التخزين في قاعدة البيانات UTC،
    والعرض بتوقيت القاهرة. هذا يمنع مشاكل التوقيت عند تغيير التوقيت الصيفي
    أو عند تشغيل الـ pods في منطقة أخرى. صورة Docker تضيف <code class="inline">tzdata</code>
    تحديدًا لأن Alpine لا تحتوي قاعدة المناطق الزمنية.
  </p>

  <h3>المقطع ٨: الملفات الثابتة وWhiteNoise</h3>
  <p>
    <code class="inline">STATIC_ROOT</code> هو مجلد الإخراج الذي يملؤه
    <code class="inline">collectstatic</code> وقت بناء الصورة. التخزين
    <code class="inline">CompressedStaticFilesStorage</code> يضغط الملفات
    (gzip/brotli) دون إنشاء manifest بأسماء مجزّأة. لماذا ليس
    <code class="inline">CompressedManifestStaticFilesStorage</code>؟ لأن
    manifest يتطلب وجود الملفات المجمّعة قبل أي تشغيل، وهذا كان سيكسر
    <code class="inline">manage.py test</code> في CI لأن الاختبارات تعمل قبل
    collectstatic. التعليق في الكود يوضح هذا القرار بدقة.
  </p>

  <h3>المقطع ٩: الحقول والـ logging</h3>
  <p>
    <code class="inline">DEFAULT_AUTO_FIELD=BigAutoField</code> يجعل مفاتيح
    الجداول <code class="inline">bigint</code> (تجنّب نفاد int في تطبيقات كبيرة).
    الـ logging يكتب إلى stdout فقط، وهذا هو الصحيح في الحاويات: الـ kubelet
    يجمع stdout، ومنه <code class="inline">kubectl logs</code>. لا ملفات log
    داخل الحاوية لأن الـ root filesystem للقراءة فقط.
  </p>

  <h2><span class="num">1.4</span>URLs: خريطة التطبيق</h2>
  """ + code("app/config/urls.py", title="app/config/urls.py") + r"""
  <p>
    لاحظ أن <code class="inline">health</code> دالة صغيرة ترجع JSON وليس HTML.
    هذه هي نقطة الفحص التي تستخدمها Kubernetes probes وJenkins smoke test.
    وضعها في جذر الموقع يعني أنها لا تعتمد على قاعدة البيانات ولا على أي
    template، فترد بسرعة حتى لو كان هناك ضغط.
  </p>
  """ + code("app/forum/urls.py", title="app/forum/urls.py") + r"""
  <p>
    ترتيب المسارات مهم: المسار <code class="inline">post/&lt;int:pk&gt;/&lt;slug&gt;/</code>
    يأتي <b>بعد</b> المسارات الثابتة مثل <code class="inline">post/&lt;pk&gt;/delete/</code>،
    وإلا لكان Django سيعتبر كلمة <code class="inline">delete</code> slugًا.
    التعليق في الكود ينبّه لهذا. كذلك <code class="inline">LogoutView</code>
    في Django 5 يقبل POST فقط، ولهذا القالب يستخدم form وليس رابطًا.
  </p>
  """ + table(
    ["Method", "URL", "View", "الوظيفة"],
    [
        ["GET", "/", "home", "قائمة المنشورات مع hot/new/top + pagination"],
        ["GET", "/search/?q=", "search", "بحث في عنوان/نص المنشورات والكوميونيتيز"],
        ["GET/POST", "/signup/", "signup", "إنشاء حساب ثم تسجيل دخول تلقائي"],
        ["GET/POST", "/login/", "LoginView", "تسجيل الدخول"],
        ["POST", "/logout/", "LogoutView", "تسجيل الخروج (POST فقط)"],
        ["GET", "/communities/", "community_list", "كل الكوميونيتيز + عدد الأعضاء"],
        ["GET/POST", "/communities/new/", "community_create", "إنشاء كوميونيتي (يتطلب دخول)"],
        ["GET", "/r/&lt;name&gt;/", "community_detail", "صفحة كوميونيتي"],
        ["POST", "/r/&lt;name&gt;/join/", "community_join", "تبديل العضوية"],
        ["GET/POST", "/submit/", "post_create", "إنشاء منشور"],
        ["POST", "/post/&lt;pk&gt;/delete/", "post_delete", "حذف منشور (المؤلف/الأدمن)"],
        ["POST", "/post/&lt;pk&gt;/comment/", "comment_create", "إضافة تعليق أو رد"],
        ["GET", "/post/&lt;pk&gt;/&lt;slug&gt;/", "post_detail", "المنشور + شجرة التعليقات"],
        ["POST", "/comment/&lt;pk&gt;/delete/", "comment_delete", "حذف تعليق وردوده"],
        ["POST", "/vote/&lt;kind&gt;/&lt;pk&gt;/&lt;up|down&gt;/", "vote", "تصويت/إلغاء تصويت"],
        ["GET", "/u/&lt;username&gt;/", "profile", "بروفايل + karma + آخر التعليقات"],
        ["GET", "/healthz/ أو /health/", "health", "JSON health check"],
    ],
    widths=["11%", "30%", "16%", "43%"],
  ) + r"""

  <h2><span class="num">1.5</span>الموديلات: قلب التطبيق</h2>
  <p>
    خمسة جداول فقط، لكنها تعبّر عن كل مفاهيم Reddit: كوميونيتي، منشور، تعليق
    متداخل، وتصويت لكل مستخدم على المنشور/التعليق. العلاقة الأساسية:
  </p>
  """ + diagram(r"""
+------------+        +------------+        +------------+
|   User     |1      *| Community  |1      *|    Post    |
| (built-in) +--------+  name      +--------+  title     |
+-----+------+        |  creator   |        |  body/url  |
      |               |  members M2M|       |  author    |
      |               +------------+        +-----+------+
      |                                         |1
      |                                         |*
      |               +------------+        +---v--------+
      |1             *|  PostVote  |        |  Comment   |
      +---------------+  user      |        |  body      |
      |               |  post      |        |  parent ---+--+
      |               |  value ±1  |        |  author    |  | self FK
      |               +------------+        +-----+------+  |
      |                                         |1         |
      |               +------------+            |*         |
      |1             *|CommentVote |        +---v--------+ |
      +---------------+  user      |        |  replies   | |
                      |  comment   |<-------+  (children)| |
                      |  value ±1  |        +------------+ |
                      +------------+                       |
                                                           |
                    parent points to another Comment  <-----+
""", "ERD مبسّط لعلاقات Readit") + r"""
  """ + code("app/forum/models.py", title="app/forum/models.py (1–92)") + r"""

  <h3>شرح كل موديل</h3>
  <h4>Community</h4>
  <ul>
    <li><b>name</b>: <code class="inline">SlugField(max_length=30, unique=True)</code>. الـ slug يسمح بحروف/أرقام/شرطة فقط، وهو مناسب للـ URL <code class="inline">/r/python/</code>. <code class="inline">unique=True</code> يمنع تكرار الاسم على مستوى قاعدة البيانات، وليس فقط في الكود.</li>
    <li><b>description</b>: نص اختياري بحد 500 حرف.</li>
    <li><b>creator</b>: FK إلى المستخدم. <code class="inline">CASCADE</code> يعني لو حُذف المستخدم يُحذف المجتمع الذي أنشأه. <code class="inline">related_name="created_communities"</code> يتيح <code class="inline">user.created_communities.all()</code>.</li>
    <li><b>members</b>: ManyToMany مع <code class="inline">related_name="joined_communities"</code>؛ الجدول الوسيط يُنشأ تلقائيًا. <code class="inline">blank=True</code> يسمح بمجتمع بلا أعضاء.</li>
    <li><b>created_at</b>: <code class="inline">auto_now_add=True</code> يُضبط مرة واحدة عند الإنشاء ولا يمكن تعديله بالـ save العادي (وهذا مهم في seed).</li>
    <li><b>Meta.ordering=["name"]</b>: ترتيب افتراضي أبجدي، يقلل الحاجة لـ order_by في كل استعلام.</li>
    <li><b>__str__</b>: تمثيل مقروء في admin/logs.</li>
    <li><b>get_absolute_url</b>: مصدر واحد لتوليد رابط المجتمع؛ القوالب والـ redirect تستخدمه.</li>
  </ul>

  <h4>Post</h4>
  <ul>
    <li><b>community/author</b>: FK مع CASCADE وrelated_name (<code class="inline">posts</code>).</li>
    <li><b>title</b>: 200 حرف، <b>body</b> نص اختياري، <b>url</b> رابط اختياري (URLField يتحقق من الصيغة).</li>
    <li><b>Meta.ordering=["-created_at"]</b>: الأحدث أولًا افتراضيًا.</li>
    <li><b>get_absolute_url</b>: <code class="inline">/post/&lt;pk&gt;/&lt;slug&gt;/</code>. يستخدم <code class="inline">slugify(title)[:50]</code> مع fallback <code class="inline">"post"</code> لو كان العنوان كله رموزًا. الـ slug للعرض فقط؛ التوجيه يعتمد على pk.</li>
  </ul>

  <h4>Comment</h4>
  <ul>
    <li><b>parent</b>: FK إلى <code class="inline">"self"</code> مع <code class="inline">null=True, blank=True</code>. التعليق الجذري parent=None، والرد parent=تعليق آخر. <code class="inline">related_name="replies"</code> يتيح <code class="inline">comment.replies.all()</code>.</li>
    <li><b>CASCADE على self</b>: حذف تعليق يحذف ردوده وردود ردوده تلقائيًا. هذا سلوك مقصود ومُختبر في <code class="inline">test_delete_cascades_to_replies</code>.</li>
    <li><b>body</b>: بحد 5000 حرف (حماية من تعليقات ضخمة).</li>
    <li><b>Meta.ordering=["created_at"]</b>: الأقدم أولًا، وهو المناسب لقراءة المحادثة.</li>
  </ul>

  <h4>PostVote / CommentVote</h4>
  <ul>
    <li><b>value</b>: <code class="inline">SmallIntegerField(choices=[(1,"Upvote"),(-1,"Downvote")])</code>. القيم فقط +1/-1.</li>
    <li><b>UniqueConstraint(fields=["user","post"])</b>: قيد على مستوى قاعدة البيانات يضمن تصويتًا واحدًا لكل مستخدم لكل منشور. حتى لو أخطأ الكود، الـ DB ترفض التكرار. نفس الفكرة للتعليقات باسم <code class="inline">one_vote_per_comment</code>.</li>
    <li>لا يوجد <code class="inline">created_at</code>؛ التصويت حالة حالية وليس حدثًا تاريخيًا.</li>
  </ul>

  <div class="callout note">
    <div class="callout-title">ℹ️ ملاحظة تصميمية: CASCADE على المستخدم</div>
    <div class="callout-body">
      حذف مستخدم يحذف كل منشوراته وتعليقاته وأصواته. في منتدى حقيقي قد تفضّل
      <code class="inline">SET_NULL</code> أو تعطيل الحساب بدل الحذف، للحفاظ على
      سياق المحادثات. هذا قرار مقصود للتبسيط، وليس خطأً.
    </div>
  </div>

  <h3>الـ migration: كيف تحوّلت الموديلات إلى جداول؟</h3>
  <p>
    Django لم ينشئ الجداول من الموديلات مباشرة؛ الأمر
    <code class="inline">makemigrations</code> ولّد ملفًا يوصف التغيير، و
    <code class="inline">migrate</code> ينفّذه على قاعدة البيانات. الملف
    <code class="inline">0001_initial.py</code> هو سجل تاريخي لما يجب أن يُنشأ،
    ولذلك لا يُعدَّل يدويًا بعد تطبيقه على بيئة حقيقية.
  </p>
  """ + code("app/forum/migrations/0001_initial.py", title="app/forum/migrations/0001_initial.py") + r"""
  <p>
    لاحظ ترتيب <code class="inline">CreateModel</code>: Community ثم Post ثم
    Comment ثم CommentVote ثم PostVote. الترتيب ليس عشوائيًا؛ الجداول التي
    تعتمد على غيرها تُنشأ بعدها (أو تُدار العلاقات عبر deferred SQL). كذلك
    <code class="inline">swappable_dependency(settings.AUTH_USER_MODEL)</code>
    يجعل الميجريشن يعتمد على جدول المستخدم المدمج بدلًا من تثبيت اسمه.
  </p>

  <h2><span class="num">1.6</span>forms.py: التحقق قبل الوصول للـ DB</h2>
  """ + code("app/forum/forms.py", title="app/forum/forms.py") + r"""
  <p>
    الـ forms هنا رقيقة لكنها تؤدي وظائف مهمة:
  </p>
  <ul>
    <li><b>SignUpForm</b> يورّث <code class="inline">UserCreationForm</code> (يحوي password1/password2 والتحقق من تطابقهما وقوة كلمة المرور)، ويضيف email اختياري. الحقول في <code class="inline">Meta.fields</code> هي username وemail فقط، لأن كلمتي المرور يديرهما النموذج الأب.</li>
    <li><b>CommunityForm</b> يحدد الحقول القابلة للتعديل (name/description)؛ لا يسمح للمستخدم بتزوير creator أو members.</li>
    <li><b>PostForm</b> يحدد community/title/body/url. صندوق body أكبر (6 صفوف) لتجربة كتابة أفضل.</li>
    <li><b>CommentForm</b> يعرض body فقط، مع placeholder، ويخفي label (form.as_p يعرضه).</li>
  </ul>
  <p>
    القاعدة: أي حقل لا يوجد في النموذج لا يمكن للمستخدم إرساله وتأثيره. الحقول
    الحساسة (author, creator, score) تُضبط في الـ view بعد <code class="inline">commit=False</code>.
  </p>

  <h2><span class="num">1.7</span>views.py: كل دالة بالتفصيل</h2>
  <p>
    هذا الملف هو أكبر ملف منطقي في التطبيق. سنقرأه كاملًا ثم نفصّل كل مجموعة.
  </p>
  """ + code("app/forum/views.py", title="app/forum/views.py (1–287)") + r"""

  <h3>الدوال المساعدة (Helpers)</h3>
  <h4>posts_with_stats: لماذا Subquery وليس join؟</h4>
  <p>
    لو جمعت التصويتات وعدد التعليقات باستعلام واحد فيه
    <code class="inline">Sum</code> و<code class="inline">Count</code> معًا، سينتج
    <b>ضرب ديكارتي</b>: كل تعليق يتكرر مع كل تصويت، فيصبح عدد التعليقات
    مضروبًا في عدد الأصوات. الحل هنا استخدام <b>subquery مستقل لكل مقياس</b>:
  </p>
  <ul>
    <li><code class="inline">score</code>: مجموع <code class="inline">value</code> لكل تصويتات المنشور.</li>
    <li><code class="inline">comment_count</code>: عدد التعليقات للمنشور.</li>
    <li><code class="inline">Coalesce(..., 0)</code>: يحوّل NULL (لا تصويتات/تعليقات) إلى 0.</li>
    <li><code class="inline">select_related("author","community")</code>: يجلب المستخدم والمجتمع في نفس الاستعلام بدل استعلام لكل منشور (منع N+1).</li>
  </ul>
  <p>
    الاختبار <code class="inline">test_comment_count_not_multiplied_by_votes</code>
    يثبت النتيجة: تصويتان + 3 تعليقات ⇒ (score=2, comment_count=3) وليس
    (2, 6).
  </p>

  <h4>attach_user_votes</h4>
  <p>
    بدل استعلام «هل صوّت هذا المستخدم على هذا المنشور؟» لكل منشور، نعمل
    استعلامًا واحدًا لكل المنشورات في الصفحة، ونبني dict من
    <code class="inline">post_id → value</code>، ثم نضع <code class="inline">user_vote</code>
    على كل object في الذاكرة. القالب يستخدمه لتلوين السهم النشط. هذا مثال
    واضح على «batch instead of loop».
  </p>

  <h4>sort_posts</h4>
  <ul>
    <li><b>new</b>: <code class="inline">-created_at</code>.</li>
    <li><b>top</b>: <code class="inline">-score, -created_at</code>.</li>
    <li><b>hot</b>: معادلة تبريد مستوحاة من Reddit: <code class="inline">(score+1)/(hours+2)^1.5</code>. كلما زاد العمر تقل القيمة، وكلما زادت النقاط ترتفع. نأخذ أول 300 منشور فقط ثم نرتّب في بايثون لأن المعادلة ليست عمود DB؛ هذا يحدّ التكلفة.</li>
  </ul>

  <h4>paginate / safe_next / sidebar_context</h4>
  <ul>
    <li><b>paginate</b>: 10 عناصر/صفحة، ويقرأ <code class="inline">?page=</code>. <code class="inline">get_page</code> يتعامل مع أرقام غير صحيحة/خارجة عن النطاق بأمان.</li>
    <li><b>safe_next</b>: يحمي من <b>Open Redirect</b>. لو أرسل المهاجم <code class="inline">next=https://evil.example</code> بعد التصويت، نتحقق بـ <code class="inline">url_has_allowed_host_and_scheme</code> أن المضيف ضمن المضيف الحالي، وإلا نرجع للرابط الافتراضي. الاختبار <code class="inline">test_open_redirect_blocked</code> يغطي هذا.</li>
    <li><b>sidebar_context</b>: أكثر 6 كوميونيتيز أعضاءً، مع annotate Count؛ يُستخدم في كل صفحة فيها sidebar.</li>
  </ul>

  <h3>الصفحات العامة</h3>
  <h4>home / search / community_list / community_detail</h4>
  <p>
    كلها تتبع نفس النمط: تجهيز queryset → إضافة الإحصائيات → ترتيب → pagination
    → إرفاق تصويت المستخدم → render مع sidebar. الفروق:
  </p>
  <ul>
    <li><b>search</b>: يستخدم <code class="inline">Q(title__icontains=q) | Q(body__icontains=q)</code> (OR) ويعيد أيضًا المجتمعات المطابقة. <code class="inline">icontains</code> غير حساس لحالة الأحرف. ملاحظة: SQLite <code class="inline">icontains</code> يدعم ASCII فقط بشكل كامل؛ للعربية قد يحتاج بحثًا آخر — قيد معروف.</li>
    <li><b>community_detail</b>: <code class="inline">name__iexact</code> حتى يعمل <code class="inline">/r/Python/</code> و<code class="inline">/r/python/</code>. يحسب <code class="inline">joined</code> باستعلام وجود واحد، و<code class="inline">member_count</code>.</li>
    <li><b>profile</b>: منشورات المستخدم + آخر 10 تعليقات + <b>karma</b> = مجموع أصوات منشوراته + مجموع أصوات تعليقاته. هذا يجعل الـ karma يعكس سمعة المحتوى لا عدد النشاط.</li>
  </ul>

  <h3>الحسابات والمجتمعات</h3>
  <ul>
    <li><b>signup</b>: <code class="inline">SignUpForm(request.POST or None)</code> — عند GET يكون None فيُنشأ form فارغ؛ عند POST يُمرّر البيانات. بعد <code class="inline">save()</code> نستخدم <code class="inline">login(request, user)</code> لتسجيل الدخول مباشرة، ثم رسالة نجاح وredirect.</li>
    <li><b>community_create</b>: <code class="inline">@login_required</code>، ثم <code class="inline">commit=False</code> لضبط <code class="inline">creator=request.user</code>، حفظ، ثم إضافة المنشئ كعضو. لاحظ أن العضوية إجراء منفصل عن الإنشاء لكنه دائمًا يحدث معًا.</li>
    <li><b>community_join</b>: POST فقط (لا تغيير حالة عبر GET). يتحقق من العضوية ثم يضيف أو يزيل — toggle. هذا يمنع تكرار العضوية ويسمح بالخروج.</li>
  </ul>

  <h3>المنشورات والتعليقات</h3>
  <ul>
    <li><b>post_create</b>: لو جاء <code class="inline">?community=django</code> يضع المجتمع مبدئيًا في النموذج. بعد الحفظ يضيف <code class="inline">PostVote(value=1)</code> تلقائيًا — تقليد Reddit (self-upvote).</li>
    <li><b>build_tree</b>: يحوّل قائمة تعليقات مسطّحة إلى شجرة في O(n): dict بالمعرّفات، ثم لكل تعليق إما يُضاف لقائمة children الخاصة بالأب أو roots. يضيف أيضًا <code class="inline">user_vote</code> لكل تعليق باستعلام واحد.</li>
    <li><b>post_detail</b>: يجلب المنشور مع الإحصائيات، يحدد تصويت المستخدم، ثم يضيف score لكل تعليق عبر subquery، ثم يبني الشجرة. القالب يعرض recursively.</li>
    <li><b>post_delete</b>: يتحقق أن المستخدم هو المؤلف أو staff، وإلا <b>403</b>. الحذف cascade يشمل التعليقات والأصوات. يعيد التوجيه للمجتمع بعد الحذف (لأن رابط المنشور لم يعد موجودًا).</li>
    <li><b>comment_create</b>: يتحقق أن الأب (لو موجود) ينتمي لنفس المنشور عبر <code class="inline">get_object_or_404(Comment, pk=parent_id, post=post)</code>؛ هذا يمنع ربط رد بمنشور آخر. لو النموذج غير صالح يضيف رسالة خطأ بدل 500.</li>
    <li><b>comment_delete</b>: نفس منطق الصلاحية؛ الحذف cascade للردود.</li>
  </ul>

  <h3>التصويت: أهم منطق حالة</h3>
  <p>
    دالة <code class="inline">vote</code> تنفّذ ثلاث حالات:
  </p>
  <ol>
    <li>لا يوجد تصويت سابق → إنشاء تصويت بالقيمة (+1/-1).</li>
    <li>يوجد تصويت بنفس القيمة → حذفه (الضغط مرة ثانية يلغي).</li>
    <li>يوجد تصويت بقيمة مختلفة → تحديث القيمة (تحويل من up إلى down).</li>
  </ol>
  <p>
    القيد <code class="inline">UniqueConstraint</code> يضمن عدم وجود صفّين، لكن
    الكود يبحث عن الصف الموجود أولًا. <code class="inline">direction</code>
    يُتحقق منه (up/down فقط) وإلا 404. بعد التصويت نعيد التوجيه إلى
    <code class="inline">next</code> الآمن أو لصفحة المنشور/التعليق. هذا النمط
    <b>Post/Redirect/Get</b> يمنع إعادة إرسال التصويت عند تحديث الصفحة.
  </p>

  <h3>ترتيب الـ decorators</h3>
  <p>
    <code class="inline">@login_required</code> فوق <code class="inline">@require_POST</code>
    يعني أن الدخول يُفحص أولًا: زائر غير مسجل يعمل GET على
    <code class="inline">/post/1/delete/</code> يُحوَّل إلى login (302) وليس
    405. المستخدم المسجل الذي يعمل GET يحصل على 405. الاختبارات تغطي الحالتين.
  </p>

  <div class="callout tip">
    <div class="callout-title">💡 قاعدة عامة: GET للقراءة وPOST للتغيير</div>
    <div class="callout-body">
      كل عملية تغيّر الحالة (إنشاء، حذف، تصويت، انضمام، خروج) هي POST مع
      <code class="inline">{% csrf_token %}</code>. هذا يمنع الزحف (crawlers)
      والروابط الخبيثة من تنفيذ إجراءات نيابة عن المستخدم.
    </div>
  </div>

  <h2><span class="num">1.8</span>القوالب: من base إلى الشجرة المتداخلة</h2>
  <p>
    القوالب مقسّمة إلى <code class="inline">base.html</code> و«partials» صغيرة
    تُضمّن بـ <code class="inline">{% include %}</code>. هذا يقلل التكرار ويجعل
    تعديل بطاقة المنشور أو صندوق التصويت في مكان واحد.
  </p>
  """ + diagram(r"""
base.html
├── topbar (brand, search, nav, auth links)
├── messages
└── {% block content %}
     ├── home.html
     │    ├── _sortbar.html
     │    ├── _feed.html -> _post_card.html -> _votebox.html
     │    └── _sidebar.html
     ├── community.html (banner + _sortbar + _feed + sidebar)
     ├── community_list.html (grid of tiles)
     ├── post_detail.html
     │    ├── _post_card-like article + _votebox
     │    └── comments -> _comment.html (recursive)
     ├── search.html (_feed + communities list)
     ├── profile.html (_feed + comments)
     ├── form.html (create community/post)
     └── registration/login.html & signup.html
""", "شجرة القوالب") + r"""
  """ + code("app/forum/templates/forum/base.html", title="base.html") + r"""
  <p>
    أهم النقاط:
  </p>
  <ul>
    <li><code class="inline">{% load static %}</code> ثم <code class="inline">{% static 'forum/style.css' %}</code>: WhiteNoise يخدم الملف من <code class="inline">/static/</code>.</li>
    <li>مربع البحث GET إلى <code class="inline">/search/</code> مع الحفاظ على القيمة <code class="inline">{{ q|default:'' }}</code>.</li>
    <li>شروط <code class="inline">user.is_authenticated</code> تُظهر Post/Profile/Logout أو Login/Signup.</li>
    <li>زر الخروج داخل form POST مع CSRF — متوافق مع Django 5.</li>
    <li>رسائل flash تُعرض تلقائيًا مع class حسب <code class="inline">m.tags</code>.</li>
  </ul>
  """ + code("app/forum/templates/forum/home.html", title="home.html") + r"""
  """ + code("app/forum/templates/forum/_feed.html", title="_feed.html — القائمة والترقيم") + r"""
  <p>
    الترقيم يحافظ على <code class="inline">sort</code> و<code class="inline">q</code>
    في الرابط، وإلا سيفقد المستخدم سياق البحث/الترتيب عند الانتقال لصفحة
    تالية. <code class="inline">page.has_other_pages</code> يمنع إظهار شريط
    الترقيم لو هناك صفحة واحدة.
  </p>
  """ + code("app/forum/templates/forum/_post_card.html", title="_post_card.html") + r"""
  <p>
    البطاقة تستدعي <code class="inline">_votebox.html</code> وتمرّر
    <code class="inline">kind="post"</code> و<code class="inline">obj=post</code>
    و<code class="inline">next=request.get_full_path</code>. تمرير
    <code class="inline">next</code> هو ما يجعل التصويت يعيد المستخدم لنفس
    الصفحة (بنفس الترتيب/الترقيم) بدل الصفحة الرئيسية.
  </p>
  """ + code("app/forum/templates/forum/_votebox.html", title="_votebox.html") + r"""
  <p>
    صندوق التصويت به form منفصل لكل سهم (لأن كل زر POST مستقل)، وكل form
    يحمل <code class="inline">next</code> وCSRF. السهم النشط يأخذ class
    <code class="inline">active</code> حسب <code class="inline">obj.user_vote</code>،
    واللون يتغير تلقائيًا من CSS.
  </p>
  """ + code("app/forum/templates/forum/post_detail.html", title="post_detail.html") + r"""
  """ + code("app/forum/templates/forum/_comment.html", title="_comment.html — الاستدعاء الذاتي") + r"""
  <p>
    هذا القالب هو أجمل جزء في العرض: يستدعي نفسه لكل
    <code class="inline">child in c.children</code>. Django يسمح بذلك، والعمق
    محكوم بعمق البيانات. كل تعليق يعرض أزرار Reply/Delete حسب الصلاحية،
    ونموذج الرد يحمل <code class="inline">parent=c.pk</code>.
  </p>
  <p>
    بقية القوالب صغيرة ومباشرة:
  </p>
  """ + table(
    ["الملف", "الوظيفة", "ملاحظة"],
    [
        ["_sortbar.html", "روابط Hot/New/Top", "يضيف class <code class='inline'>on</code> للترتيب الحالي"],
        ["_sidebar.html", "أكثر 6 مجتمعات + زر إنشاء", "يستخدم <code class='inline'>c.n</code> من annotate"],
        ["community.html", "بانر + Join/Post + feed", "Join form POST، زر ghost عند العضوية"],
        ["community_list.html", "شبكة بطاقات", "grid auto-fill في CSS"],
        ["form.html", "صفحة إنشاء عامة", "تعرض <code class='inline'>form.as_p</code>"],
        ["profile.html", "karma + منشورات + تعليقات", "يستخدم نفس _feed"],
        ["search.html", "نتائج + مجتمعات", "يعرض q再一次"],
        ["login.html / signup.html", "نماذج المصادقة", "next مخفي في login"],
    ],
    widths=["22%", "38%", "40%"],
    cls="compact",
  ) + r"""

  <h2><span class="num">1.9</span>CSS: بلا frameworks</h2>
  <p>
    الملف 50 سطرًا فقط، مكتوب يدويًا ليكون مقروءًا. لاحظ المتغيرات في
    <code class="inline">:root</code> (ألوان Reddit)، واستخدام CSS Grid
    لتخطيط عمودين، وflexbox للبطاقات، وmedia query واحد للجوال.
  </p>
  """ + code("app/forum/static/forum/style.css", title="style.css") + r"""
  <p>
    تفاصيل مهمة:
  </p>
  <ul>
    <li><b>.layout</b> = <code class="inline">grid-template-columns: minmax(0,1fr) 280px</code>: العمود الرئيسي مرن والجانبي ثابت. <code class="inline">minmax(0,1fr)</code> يمنع المحتوى الطويل من كسر الشبكة.</li>
    <li><b>.card:hover.post</b> تلوين حدود بطاقة المنشور فقط، وليس كل بطاقة.</li>
    <li><b>.arrow.up.active</b> برتقالي، <b>.arrow.down.active</b> أزرق — نفس هوية Reddit.</li>
    <li><b>@media(max-width:760px)</b> يحوّل التخطيط لعمود واحد ويعيد ترتيب الـ sidebar.</li>
  </ul>

  <h2><span class="num">1.10</span>الاختبارات: 20 اختبارًا تحمي السلوك</h2>
  <p>
    الاختبارات ليست تكميلية؛ هي التي جعلت تعديل SonarQube والـ pipeline آمنًا.
    كل اختبار يعمل على قاعدة بيانات SQLite مؤقتة تُنشأ وتُحذف تلقائيًا.
  </p>
  """ + code("app/forum/tests.py", title="app/forum/tests.py (1–173)") + r"""

  <h3>ماذا يثبت كل اختبار؟</h3>
  """ + table(
    ["الاختبار", "السيناريو", "التأكيد"],
    [
        ["test_signup_logs_user_in", "POST على /signup/ ببيانات صحيحة", "redirect للرئيسية + المستخدم أُنشئ"],
        ["test_login_required_for_posting", "زائر GET على /submit/", "302 إلى /login/"],
        ["test_create_and_join", "bob ينشئ community ثم join/leave", "302 + العضوية toggle صحيحة"],
        ["test_community_page", "GET صفحة المجتمع", "يحتوي عنوان المنشور"],
        ["test_create_post", "bob ينشئ منشورًا", "redirect لرابط المنشور + self-upvote=1"],
        ["test_only_author_can_delete", "bob يحاول حذف منشور alice ثم alice يحذف", "403 ثم الحذف ينجح"],
        ["test_delete_requires_post_method", "GET على delete كمسجل", "405 Method Not Allowed"],
        ["test_vote_toggle_and_switch", "up → up → up → down", "إلغاء ثم إنشاء ثم تحويل"],
        ["test_score_shown_and_one_vote_per_user", "مستخدمان يصوّتان", "score=2 في context الصفحة"],
        ["test_vote_needs_login_and_valid_value", "زائر يصوّت + قيمة غير صحيحة", "302 بلا تصويت + 404"],
        ["test_comment_vote", "تصويت -1 على تعليق", "القيمة -1"],
        ["test_open_redirect_blocked", "next=https://evil.example", "يعود لرابط المنشور وليس evil"],
        ["test_nested_comments", "3 مستويات ردود", "شجرة depth=3 + المحتوى يظهر"],
        ["test_parent_must_be_same_post", "parent من منشور آخر", "404"],
        ["test_delete_cascades_to_replies", "حذف تعليق أب له رد", "كل التعليقات اختفت"],
        ["test_empty_comment_rejected", "body مسافات", "لا يُنشأ تعليق"],
        ["test_search", "q=hello ثم q=zzzz", "يظهر ثم لا يظهر"],
        ["test_sorts_and_pagination", "25 منشورًا + 3 ترتيبات", "10 لكل صفحة + صفحة 3 تعمل"],
        ["test_comment_count_not_multiplied_by_votes", "تصويتان + 3 تعليقات", "(2, 3) وليس (2, 6)"],
        ["test_profile_and_misc_pages", "profile/community_list/login/signup", "كلها 200"],
    ],
    widths=["30%", "38%", "32%"],
    cls="compact",
  ) + r"""
  <div class="callout note">
    <div class="callout-title">ℹ️ قاعدة البيانات في الاختبارات</div>
    <div class="callout-body">
      <code class="inline">TestCase</code> ينشئ قاعدة مؤقتة باسم خاص، ينفّذ
      الميجريشنز، ثم يلف كل اختبار في transaction ويُرجعه (rollback). لذلك
      <code class="inline">self.post</code> في <code class="inline">setUp</code>
      موجود في كل اختبار لكن لا يتسرّب بينها. في CI لا نحتاج PVC ولا بيانات
      إنتاج — لهذا الاختبارات آمنة وسريعة.
    </div>
  </div>

  <h2><span class="num">1.11</span>أمر seed: بيانات ديمو حقيقية</h2>
  <p>
    بدون بيانات، الصفحة الرئيسية فارغة والفيديو بلا معنى. الأمر
    <code class="inline">python manage.py seed</code> ينشئ 6 مستخدمين و5
    كوميونيتيز و13 منشورًا وتعليقات متداخلة وأصواتًا.
  </p>
  """ + code("app/forum/management/commands/seed.py", title="seed.py") + r"""
  <p>
    تفاصيل ذكية في هذا الملف:
  </p>
  <ul>
    <li><b>idempotent</b>: لو <code class="inline">Community.objects.exists()</code> يخرج فورًا. تشغيله مرتين لا يضاعف البيانات.</li>
    <li><b>random.Random(42)</b>: بذرة ثابتة، فكل تشغيل يعطي نفس البيانات تقريبًا، مما يجعل العروض قابلة للتكرار.</li>
    <li><b>backdating</b>: <code class="inline">created_at</code> عليه <code class="inline">auto_now_add</code>، فلا يمكن تعديله بـ <code class="inline">save()</code>. لذلك بعد الإنشاء نستخدم <code class="inline">Post.objects.filter(pk=p.pk).update(created_at=now - timedelta(...))</code> — وهي طريقة الالتفاف الوحيدة.</li>
    <li><b>nested comments</b>: 60% من التعليقات رد على تعليق سابق، فيظهر عمق حقيقي في الصفحة.</li>
    <li><b>votes</b>: احتمالات 0.7 للمنشورات و0.4 للتعليقات، مع ميل للـ upvote، فتبدو النقاط واقعية.</li>
  </ul>

  <h2><span class="num">1.12</span>لوحة الإدارة admin.py</h2>
  """ + code("app/forum/admin.py", title="admin.py") + r"""
  <p>
   <code class="inline">list_display</code> يحدد الأعمدة في قائمة الإدارة،
    <code class="inline">search_fields</code> يضيف مربع بحث،
    <code class="inline">list_filter</code> يضيف فلترًا جانبيًا. هذا يجعل
    إدارة البيانات ممكنة بدون SQL. الوصول للوحة يتطلب
    <code class="inline">is_staff=True</code>، وتُنشأ بـ
    <code class="inline">createsuperuser</code>.
  </p>

  <h2><span class="num">1.13</span>تشغيل التطبيق محليًا</h2>
  <p>
    قبل أي Docker أو Kubernetes، يجب أن يعمل التطبيق محليًا. هذا هو أول
    اختبار صحة:
  </p>
  """ + code("app/requirements.txt", title="app/requirements.txt") + r"""
  <div class="code"><div class="code-title"><span class="dot"></span>PowerShell — تشغيل محلي</div><pre><code><span class="line"><span class="ln">1</span> cd app</span><span class="line"><span class="ln">2</span> python -m venv .venv</span><span class="line"><span class="ln">3</span> .venv\Scripts\Activate.ps1</span><span class="line"><span class="ln">4</span> pip install -r requirements.txt</span><span class="line"><span class="ln">5</span> python manage.py migrate</span><span class="line"><span class="ln">6</span> python manage.py seed</span><span class="line"><span class="ln">7</span> $env:DJANGO_DEBUG = "true"</span><span class="line"><span class="ln">8</span> python manage.py runserver</span><span class="line"><span class="ln">9</span> # http://127.0.0.1:8000</span><span class="line"><span class="ln">10</span> python manage.py test</span></code></pre></div>
  """ + table(
    ["متغير البيئة", "الافتراضي", "الغرض"],
    [
        ["DJANGO_SECRET_KEY", "قيمة تطوير غير آمنة", "توقيع الجلسات — في الإنتاج من Secret"],
        ["DJANGO_DEBUG", "false", "تشغيل debug/static development"],
        ["DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1,testserver", "قائمة مضيفين مفصولة بفاصلة"],
        ["DJANGO_CSRF_TRUSTED_ORIGINS", "فارغ", "أصول موثوقة عند HTTPS/دومين"],
        ["SQLITE_PATH", "app/db.sqlite3", "مسار قاعدة البيانات (K8s: /data/db.sqlite3)"],
        ["DJANGO_LOG_LEVEL", "INFO", "مستوى الـ logging"],
    ],
    widths=["30%", "30%", "40%"],
  ) + r"""

  <div class="callout ok">
    <div class="callout-title">✅ نتيجة هذه المرحلة</div>
    <div class="callout-body">
      تطبيق كامل يعمل محليًا: تسجيل، مجتمعات، منشورات، تعليقات متداخلة،
      تصويت، بحث، ترتيب، بروفايل، وإدارة — و20 اختبارًا تمر. الآن يمكن
      تحويله إلى صورة Docker (الفصل ٢) ثم نشره (الفصل ٣).
    </div>
  </div>
</section>
"""
