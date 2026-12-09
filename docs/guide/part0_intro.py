from common import table, callout

HTML = r"""
<section class="cover">
  <div class="grid-bg"></div>
  <div class="version">v1.0 · 2026-12-05</div>
  <div class="logo">D</div>
  <h1>DeployX</h1>
  <h2>الدليل الكامل: من كود Django إلى الإنتاج على AWS</h2>
  <p class="desc">
    شرح هندسي تفصيلي لكل ما بُني في مشروع <b>DevOps-Project-27</b>:
    تطبيق Readit الشبيه بـ Reddit، صورة Docker، نشر على Amazon EKS،
    بنية تحتية بـ Terraform، خط CI/CD على Jenkins، تحليل جودة بـ SonarQube،
    مراقبة بـ Prometheus/Grafana، وإنذارات Telegram — مع الأكواد الحقيقية
    والرسومات ومخرجات التشغيل الفعلية.
  </p>
  <div class="hint">
    ١٢ فصلًا + ٦ ملاحق · أكواد المشروع كاملة مع أرقام الأسطر · مخططات تدفّق
    وWorkflows · سجل الأخطاء والحلول · أوامر التشغيل اليومي<br>
    <span style="color:#ffb4b4;">كل الأسرار (كلمات المرور، التوكنات، مفاتيح Telegram) محذوفة أو مُقنّعة بـ ***.</span>
  </div>
  <div class="meta">
    <span class="chip">Django 5.2</span>
    <span class="chip">Docker · Kaniko</span>
    <span class="chip">Kubernetes 1.36</span>
    <span class="chip">Terraform 1.11+</span>
    <span class="chip">Jenkins</span>
    <span class="chip">SonarQube</span>
    <span class="chip">Prometheus · Grafana</span>
    <span class="chip">AWS EKS · ECR · ALB</span>
  </div>
</section>

<section class="chapter" id="about">
  <div class="chapter-band">
    <span class="chapter-kicker">BEFORE YOU START</span>
    <h1>عن هذا الدليل</h1>
    <p class="chapter-sub">كيف تقرأ المستند، وما هي مصادره، وما الذي تم إخفاؤه ولماذا</p>
  </div>

  <p>
    هذا المستند مكتوب ليكون <b>مرجع دراسة عملي</b> للمشروع كله، وليس ملخصًا.
    الفكرة أن تفتح الملف، تقرأ الفصل، وتجد بجانب كل شرح <b>الكود الحقيقي</b>
    من المستودع بنفس أرقام الأسطر، ثم المخرجات التي رأيناها أثناء التشغيل.
    لذلك ستجد بعض الفصول طويلة: لأنها تحتوي الملف كاملًا ثم تشرحه سطرًا بسطر
    أو مقطعًا بمقطع.
  </p>

  <h3>مصادر المحتوى</h3>
  <ul>
    <li><b>المستودع نفسه</b> على المسار <code class="inline">E:\Documnets\DEPI Project</code> (فرع <code class="inline">main</code>).</li>
    <li><b>تاريخ Git</b>: 40 commit من أول بناء للبنية التحتية حتى دمج SonarQube وتوثيق Build #14.</li>
    <li><b>مخرجات التشغيل الفعلية</b>: لقطات الشاشة، استجابات الـ API، أرقام Prometheus، وسجلات Jenkins.</li>
    <li><b>ملفات التوثيق</b>: <code class="inline">README.md</code> و<code class="inline">k8s/monitoring/README.md</code> والـ handoff notes.</li>
  </ul>

  <h3>اصطلاحات القراءة</h3>
  <div class="tbl-wrapper">
  """ + table(
    ["الرمز / الشكل", "المعنى"],
    [
        ["<code class='inline'>$ command</code>", "أمر يُنفَّذ في terminal على Linux/bash."],
        ["<code class='inline'>PS&gt; command</code>", "أمر PowerShell على Windows."],
        ["بلوك أسود بعنوان ملف", "كود حقيقي من المستودع، والأرقام على اليسار هي أرقام الأسطر الأصلية."],
        ["بلوك رمادي بعنوان Diagram", "رسم ASCII للتدفّق أو المعمارية (اتجاهه LTR لتظهر الأسهم صحيحة)."],
        ["<span class='badge ok'>تم التحقق</span>", "بند تم اختباره فعليًا على البيئة الحية، وليس مجرد كود مكتوب."],
        ["<span class='badge warn'>مُقنّع</span>", "قيمة حساسة تم استبدالها بـ ***."],
    ],
    widths=["32%", "68%"],
  ) + r"""
  </div>

  """ + callout("danger", "سياسة الأسرار في هذا المستند", """
  لا يوجد في هذا الملف أي سر حقيقي: لا كلمة مرور Jenkins أو Grafana أو SonarQube،
  ولا Telegram Bot Token، ولا <code class="inline">DJANGO_SECRET_KEY</code>.
  كل ما ظهر أثناء الجلسة تم تقنيعُه. التوكنات التي شاركتها في الشات سابقًا
  <b>يجب تدويرها (rotate)</b> لأن مجرد ظهورها في محادثة يعني اعتبارها مكشوفة.
  """) + r"""

  <h3>النسخ والإصدارات المرجعية</h3>
  """ + table(
    ["المكوّن", "الإصدار / القيمة", "ملاحظة"],
    [
        ["Django", "5.2.x", "من <code class='inline'>requirements.txt</code>"],
        ["Python", "3.12", "صورة التشغيل <code class='inline'>python:3.12-alpine</code>"],
        ["Gunicorn", "23.0.0", "خادم WSGI في الحاوية"],
        ["WhiteNoise", "6.8.2", "خدمة الملفات الثابتة من داخل Gunicorn"],
        ["Kubernetes / EKS", "1.36", "مُعرَّف في <code class='inline'>terraform.tfvars</code>"],
        ["Terraform", ">= 1.11", "S3 native locking عبر <code class='inline'>use_lockfile</code>"],
        ["AWS Provider", "~> 6.0", "الـ lock file يثبّت الإصدار الفعلي"],
        ["Node group", "2 × t3.medium (AL2023)", "min 1 / max 3"],
        ["Jenkins", "2.5xx + Java 21", "EC2 Ubuntu 22.04"],
        ["SonarQube", "9.9.8 Community", "Docker container على EC2"],
        ["kube-prometheus-stack", "Helm release", "Prometheus + Grafana + Alertmanager"],
        ["المنطقة", "us-east-1", "الحساب <code class='inline'>610699583602</code>"],
    ],
    widths=["26%", "38%", "36%"],
  ) + r"""

  <h3>خريطة الفصول</h3>
  <p>
    الفصول ١–٣ تتبع التطبيق من الكود إلى الحاوية إلى Kubernetes.
    الفصول ٤–٦ تتبع البنية التحتية وخط التسليم والجودة.
    الفصل ٧ هو المراقبة والإنذارات. الفصل ٨ يشرح فيديو الديمو.
    الفصول ٩–١٢ هي التشغيل والصيانة والأمان والنتيجة النهائية، ثم الملاحق المرجعية.
  </p>
</section>

<section class="toc">
  <h1>فهرس المحتويات</h1>
  <p class="lead">اضغط على أي عنوان للانتقال إليه داخل ملف PDF.</p>

  <div class="part">الجزء الأول — التطبيق والحاوية والنشر</div>
  <ol>
    <li><span class="n">00</span><a class="t" href="#ch0-overview">نظرة عامة على DeployX</a><span class="d">Architecture · flow · repo map</span></li>
    <li><span class="n">01</span><a class="t" href="#ch1-app">تطبيق Readit: Django من أول سطر</a><span class="d">models · views · templates · tests</span></li>
    <li><span class="n">02</span><a class="t" href="#ch2-docker">Dockerfile والصورة</a><span class="d">multi-stage · non-root · gunicorn</span></li>
    <li><span class="n">03</span><a class="t" href="#ch3-k8s">Kubernetes manifests</a><span class="d">Deployment · PVC · Service · Ingress · RBAC</span></li>
  </ol>

  <div class="part">الجزء الثاني — البنية التحتية والتسليم</div>
  <ol start="4">
    <li><span class="n">04</span><a class="t" href="#ch4-terraform">Terraform: AWS كبنية تحتية كود</a><span class="d">VPC · EKS · ECR · Jenkins · IRSA</span></li>
    <li><span class="n">05</span><a class="t" href="#ch5-jenkins">Jenkins CI/CD: من commit إلى Pod</a><span class="d">Kaniko · Trivy · crane · kubectl</span></li>
    <li><span class="n">06</span><a class="t" href="#ch6-sonar">SonarQube: جودة الكود داخل الخط</a><span class="d">scanner · token · quality gate</span></li>
  </ol>

  <div class="part">الجزء الثالث — المراقبة والفيديو</div>
  <ol start="7">
    <li><span class="n">07</span><a class="t" href="#ch7-monitoring">Prometheus · Grafana · Telegram</a><span class="d">rules · dashboard · alertmanager</span></li>
    <li><span class="n">08</span><a class="t" href="#ch8-video">بناء فيديو الديمو</a><span class="d">Playwright · edge-tts · Pillow · ffmpeg</span></li>
  </ol>

  <div class="part">الجزء الرابع — التشغيل والحماية</div>
  <ol start="9">
    <li><span class="n">09</span><a class="t" href="#ch9-errors">سجل الأخطاء والحلول</a><span class="d">403 · JNLP timeout · SG · networkidle</span></li>
    <li><span class="n">10</span><a class="t" href="#ch10-security">الأمان: الطبقات والقرارات</a><span class="d">IRSA · RBAC · non-root · secrets</span></li>
    <li><span class="n">11</span><a class="t" href="#ch11-runbook">Runbook التشغيل اليومي</a><span class="d">deploy · rollback · backup · rotate</span></li>
    <li><span class="n">12</span><a class="t" href="#ch12-final">الحالة النهائية والأدلة</a><span class="d">build #14 · URLs · checklist</span></li>
  </ol>

  <div class="part">الملاحق</div>
  <ol start="13">
    <li><span class="n">A</span><a class="t" href="#app-a">مرجع الأوامر</a><span class="d">Terraform · kubectl · Jenkins · AWS</span></li>
    <li><span class="n">B</span><a class="t" href="#app-b">خريطة الملفات</a><span class="d">كل ملف ووظيفته</span></li>
    <li><span class="n">C</span><a class="t" href="#app-c">أسئلة مراجعة وإجابات</a><span class="d">Q&amp;A للمناقشة</span></li>
    <li><span class="n">D</span><a class="t" href="#app-d">قاموس المصطلحات</a><span class="d">Glossary</span></li>
    <li><span class="n">E</span><a class="t" href="#app-e">إعادة البناء من الصفر</a><span class="d">checklist كامل</span></li>
    <li><span class="n">F</span><a class="t" href="#app-f">قيود معروفة وخطوات لاحقة</a><span class="d">limitations · next</span></li>
  </ol>
</section>
"""
