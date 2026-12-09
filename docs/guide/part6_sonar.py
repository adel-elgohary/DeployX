from common import table, callout, diagram, code

HTML = r"""
<section class="chapter" id="ch6-sonar">
  <div class="chapter-band">
    <span class="chapter-kicker">CHAPTER 06</span>
    <span class="chapter-num">06</span>
    <h1>SonarQube: جودة الكود داخل الخط</h1>
    <p class="chapter-sub">تحليل ثابت، Quality Gate، وكيف رُبط بلا plugin ولا token في Git</p>
  </div>

  <p>
    اختبارات الوحدة تثبت أن السلوك صحيح في الحالات المكتوبة؛ لكنها لا ترى
    الكود الميت، ولا التعقيد الزائد، ولا الثغرات الأمنية الشائعة، ولا التكرار.
    SonarQube يحلّل الكود <b>بدون تشغيله</b> (static analysis) ويعطي قياسات
    قابلة للمقارنة بين بناء وآخر.
  </p>

  <h2><span class="num">6.1</span>لماذا container وليس Jenkins plugin؟</h2>
  """ + table(
    ["المعيار", "Jenkins plugin", "Scanner container (المختار)"],
    [
        ["التوافق", "يعتمد على إصدار Jenkins وقد يتوقف", "صورة CLI مستقلة بإصدار مثبّت"],
        ["الأسرار", "Jenkins credential store", "Kubernetes Secret تُحقن وقت التشغيل"],
        ["التكرار", "إعداد داخل Jenkins UI (غير مُدار بالكود)", "كل شيء في Jenkinsfile + properties"],
        ["التحديث", "يتطلب تحديث plugin والـ controller", "تغيير tag الصورة فقط"],
    ],
    widths=["20%", "40%", "40%"],
  ) + r"""

  <h2><span class="num">6.2</span>إعدادات المشروع</h2>
  """ + code("app/sonar-project.properties", title="app/sonar-project.properties") + r"""
  <ul>
    <li><b>sonar.projectKey=deployx-readit</b>: معرّف ثابت؛ كل بناء يرسل لنفس المشروع فتتراكم المقاييس ويظهر الـ History.</li>
    <li><b>sonar.sources=.</b>: يحلّل مجلد app بالكامل.</li>
    <li><b>exclusions</b>: يستثني <code class="inline">migrations/</code> (كود مولّد لا يُراجع يدويًا)، <code class="inline">__pycache__</code>، ملفات sqlite، والملفات الثابتة المجمّعة.</li>
    <li><b>sonar.python.version=3.12</b>: يخبر المحلّل بقواعد اللغة المتاحة (match، أنواع حديثة…).</li>
  </ul>

  <h2><span class="num">6.3</span>كيف يصل التوكن؟</h2>
  """ + diagram(r"""
Operator / admin (once):
  kubectl -n jenkins create secret generic sonarqube-token \
    --from-literal=token=<SONAR_TOKEN>
        |
        v
Jenkins agent Pod (container sonar):
  env SONAR_TOKEN <- secretKeyRef(sonarqube-token, token)
        |
        v
  sonar-scanner -Dsonar.token=$SONAR_TOKEN
        |
        v
SonarQube :9000  (inside VPC, http, not public)
""", "مسار التوكن من الإنشاء إلى الاستخدام") + r"""
  <div class="callout danger">
    <div class="callout-title">⛔ التوكن ليس في Git ولا في الـ Jenkinsfile</div>
    <div class="callout-body">
      الـ Jenkinsfile يحتوي فقط <code class="inline">secretKeyRef</code>.
      حتى لو اطّلع أحد على المستودع، لا يرى التوكن. وإذا تسرّب، يُلغى من
      SonarQube (My Account → Security → Revoke) ويُنشأ غيره ويُحدّث السر
      بأمر <code class="inline">kubectl create secret ... --dry-run=client -o yaml | kubectl apply -f -</code>.
    </div>
  </div>

  <h2><span class="num">6.4</span>ماذا يقيس SonarQube؟</h2>
  """ + table(
    ["المقياس", "المعنى", "قيمة المشروع"],
    [
        ["ncloc", "أسطر كود غير تعليقات وغير فارغة", "970"],
        ["Bugs", "أخطاء منطقية محتملة", "0"],
        ["Vulnerabilities", "ثغرات أمنية معروفة", "0"],
        ["Security Hotspots", "أماكن تحتاج مراجعة بشرية", "مراجَعة"],
        ["Code Smells", "مشاكل صيانة (تعقيد/تكرار/تسمية)", "منخفضة"],
        ["Coverage", "تغطية الاختبارات (تحتاج تقرير coverage)", "غير مفعّلة"],
        ["Duplications", "نسبة التكرار", "منخفضة"],
        ["Quality Gate", "بوابة النجاح/الفشل", "OK"],
    ],
    widths=["26%", "44%", "30%"],
  ) + r"""
  <div class="callout note">
    <div class="callout-title">ℹ️ ملاحظة عن التغطية (Coverage)</div>
    <div class="callout-body">
      SonarQube لا يعرف تغطية الاختبارات تلقائيًا؛ يجب أن يُنتج Django تقرير
      <code class="inline">coverage.xml</code> (عبر <code class="inline">coverage.py</code>)
      ويُمرَّر بـ <code class="inline">-Dsonar.python.coverage.reportPaths=coverage.xml</code>.
      هذا تحسين لاحق موثّق في الملحق F، وليس خطأً في الإعداد الحالي.
    </div>
  </div>

  <h2><span class="num">6.5</span>Quality Gate: ما الذي يوقف البناء؟</h2>
  <p>
    الـ Quality Gate هو مجموعة شروط افتراضية على المشروع الجديد («Sonar way»):
    لا bugs جديدة، لا ثغرات، لا hotspots غير مراجعة، وتغطية على الكود الجديد
    ضمن حد. عند نجاح الـ gate، الـ API يرجع <code class="inline">status: OK</code>.
  </p>
  <div class="code"><div class="code-title"><span class="dot"></span>bash — التحقق من الحالة عبر API</div><pre><code><span class="line"><span class="ln">1</span> curl -s -u "$SONAR_TOKEN:" \</span><span class="line"><span class="ln">2</span>   "http://44.218.200.38:9000/api/qualitygates/project_status?projectKey=deployx-readit" \</span><span class="line"><span class="ln">3</span>   | python -m json.tool</span><span class="line"><span class="ln">4</span> </span><span class="line"><span class="ln">5</span> curl -s -u "$SONAR_TOKEN:" \</span><span class="line"><span class="ln">6</span>   "http://44.218.200.38:9000/api/measures/component?component=deployx-readit&amp;metricKeys=ncloc,bugs,vulnerabilities"</span></code></pre></div>
  <p>
    ملاحظة: الـ pipeline الحالي يشغّل الـ scanner ويفشل لو فشل الاتصال/التحليل.
    لجعل فشل الـ Quality Gate يوقف البناء صراحةً، يمكن إضافة
    <code class="inline">-Dsonar.qualitygate.wait=true</code> إلى أمر الـ scanner —
    وهو تحسين مقترح في الملحق F.
  </p>

  <h2><span class="num">6.6</span>الوصول والشبكة</h2>
  <p>
    SonarQube يعمل على EC2 في public subnet لكن:
  </p>
  <ul>
    <li>المنفذ 9000 مفتوح فقط لـ <code class="inline">admin_cidr</code> + <code class="inline">additional_admin_cidrs</code> + VPC CIDR.</li>
    <li>الـ scanner داخل الـ Pod يتصل عبر IP الخاص <code class="inline">10.0.101.13:9000</code>.</li>
    <li>لا يوجد TLS في الـ lab؛ في الإنتاج يوضع خلف ALB بشهادة ACM.</li>
  </ul>

  <h2><span class="num">6.7</span>ماذا نتعلم من نتيجة 970 ncloc / 0 bugs / 0 vulnerabilities؟</h2>
  <ul>
    <li>الحجم صغير ومفهوم — مشروع تعليمي مترابط لا نظام ضخم.</li>
    <li>لا Bugs يعني أن الأنماط التي يكتشفها المحلّل (متغير غير مستخدم، شرط دائم، استثناء غير معالج…) غير موجودة.</li>
    <li>لا Vulnerabilities يعني عدم وجود أنماط خطرة معروفة (مثل <code class="inline">eval</code>، SQL خام، أسرار مكتوبة).</li>
    <li>هذه ليست شهادة «الكود مثالي»؛ هي نقطة بداية قابلة للقياس في كل بناء.</li>
  </ul>

  <div class="callout ok">
    <div class="callout-title">✅ النتيجة</div>
    <div class="callout-body">
      تحليل الجودة أصبح خطوة ثابتة قبل البناء، بنتيجة OK، وبلا أي سر في
      المستودع. أي تراجع مستقبلي سيظهر في الـ dashboard ويمكن ربطه ببناء
      معيّن.
    </div>
  </div>
</section>
"""
