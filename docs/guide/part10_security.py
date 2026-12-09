from common import table, callout, diagram, code

HTML = r"""
<section class="chapter" id="ch10-security">
  <div class="chapter-band">
    <span class="chapter-kicker">CHAPTER 10</span>
    <span class="chapter-num">10</span>
    <h1>الأمان: الطبقات والقرارات</h1>
    <p class="chapter-sub">من هوية الـ Pod إلى الـ container إلى الشبكة إلى الأسرار — دفاع في العمق</p>
  </div>

  <p>
    الأمان ليس ميزة واحدة تُضاف في النهاية؛ هو مجموعة طبقات، كل واحدة تفترض
    أن التي فوقها قد تفشل. هذا الفصل يجمع كل قرارات الأمان في المشروع،
    ويشرح <b>لماذا</b> اتُّخذت، وأين يقع كل شيء في سلسلة الثقة.
  </p>

  <h2><span class="num">10.1</span>خريطة الطبقات</h2>
  """ + diagram(r"""
 L1  IDENTITY        IRSA (OIDC) — no static AWS keys
 L2  AUTHORIZATION   EKS access entry (controller) + RBAC (agent, deployx only)
 L3  NETWORK         private subnets, SG least-open, no SSH, IMDSv2
 L4  SUPPLY CHAIN    Trivy gate, ECR scan-on-push, immutable build-N
 L5  CONTAINER       non-root UID 1001, read-only rootfs, drop ALL caps,
                     seccomp RuntimeDefault, no SA token
 L6  SECRETS         Kubernetes Secret, git-ignored real files, token rotation
 L7  DATA/STATE      S3 encrypted+versioned+locked, EBS encrypted, ECR AES256
""", "سبع طبقات أمان متراكبة") + r"""

  <h2><span class="num">10.2</span>الهوية: IRSA بدل المفاتيح</h2>
  <p>
    الطريقة القديمة: تضع <code class="inline">AWS_ACCESS_KEY_ID</code> و
    <code class="inline">AWS_SECRET_ACCESS_KEY</code> في Jenkins credentials.
    المشكلة: مفتاح طويل العمر، يعمل من أي مكان، ويصعب تتبّعه. IRSA يحل ذلك:
  </p>
  <ul>
    <li>كل Pod يحمل token مشروعًا (projected service account token) موقّعًا من الكلاستر.</li>
    <li>STS يتحقق من التوقيع ويربطه بدور محدد عبر شروط <code class="inline">aud</code> و<code class="inline">sub</code>.</li>
    <li>بيانات الاعتماد مؤقتة (ساعة تقريبًا) وتتعلق بهوية الـ Pod.</li>
  </ul>
  <p>
    نطاق الدور محدود: ECR push/pull على المستودعين فقط، لا S3 ولا EC2 ولا IAM.
  </p>

  <h2><span class="num">10.3</span>التفويض: فصل controller عن agent</h2>
  """ + table(
    ["الهوية", "ما تستطيع فعله", "ما لا تستطيع فعله"],
    [
        ["Jenkins EC2 instance profile", "SSM، ECR PowerUser، EKS describe/access", "لا صلاحيات على موارد أخرى"],
        ["Jenkins controller (EKS access entry)", "إدارة الكلاستر لإنشاء agents", "ليس هو من ينفّذ kubectl deploy"],
        ["Jenkins agent SA (RBAC)", "patch deployments، قراءة pods/logs/events، exec للفحص", "لا Secrets، لا namespaces أخرى، لا حذف"],
        ["readit SA", "لا شيء (token غير مُثبَّت)", "لا وصول لـ API"],
    ],
    widths=["26%", "42%", "32%"],
  ) + r"""

  <h2><span class="num">10.4</span>الشبكة</h2>
  <ul>
    <li><b>EKS nodes في private subnets</b>: لا عنوان عام؛ الخروج عبر NAT.</li>
    <li><b>Security Group لـ Jenkins</b>: 8080/9000 من admin CIDRs وVPC فقط. الـ validation يرفض 0.0.0.0/0.</li>
    <li><b>لا SSH</b>: الوصول عبر SSM Session Manager، مسجّل في CloudTrail.</li>
    <li><b>IMDSv2 required</b>: يمنع هجمات SSRF من قراءة credentials عبر IMDSv1.</li>
    <li><b>EKS public endpoint</b> مفتوح (<code class="inline">0.0.0.0/0</code>) في الـ lab — مذكور كقيد، والحل: تقييده بـ admin CIDR.</li>
  </ul>

  <h2><span class="num">10.5</span>سلسلة التوريد</h2>
  """ + diagram(r"""
source (Git)
   |
   +-- tests
   +-- SonarQube (static analysis)
   +-- Kaniko build (reproducible)
   +-- Trivy (HIGH/CRITICAL = fail)   <-- before push
   +-- crane push -> ECR (scan-on-push, AES256)
   |
   v
Deployment pins build-N, not latest
""", "بوابات سلسلة التوريد") + r"""
  <p>
    لماذا <code class="inline">build-N</code> مهم أمنيًا؟ لأنه يمنع «supply chain
    substitution»: لو استُبدل <code class="inline">latest</code> بصورة أخرى، لن
    يتأثر Pod يشغّل <code class="inline">build-14</code> المثبّت.
  </p>

  <h2><span class="num">10.6</span>الحاوية</h2>
  """ + table(
    ["التحكم", "القيمة", "الخطر الذي يمنعه"],
    [
        ["runAsNonRoot / runAsUser", "true / 1001", "تصرّف الجذر داخل الحاوية"],
        ["readOnlyRootFilesystem", "true", "كتابة payloads/تعديل ملفات النظام"],
        ["allowPrivilegeEscalation", "false", "setuid binaries"],
        ["capabilities.drop", "ALL", "استخدام net_raw, sys_admin…"],
        ["seccompProfile", "RuntimeDefault", "syscalls غير مستخدمة"],
        ["automountServiceAccountToken", "false", "التكلم مع Kubernetes API"],
        ["resources.limits", "500m / 384Mi", "استهلاك موارد مفرط (DoS داخلي)"],
    ],
    widths=["34%", "20%", "46%"],
  ) + r"""

  <h2><span class="num">10.7</span>الأسرار: أين تعيش؟</h2>
  """ + table(
    ["السر", "المكان الصحيح", "ما يجب ألا يحدث"],
    [
        ["DJANGO_SECRET_KEY", "K8s Secret <code class='inline'>readit-secrets</code>", "كتابته في settings.py أو Git"],
        ["SONAR_TOKEN", "K8s Secret <code class='inline'>sonarqube-token</code> (ns jenkins)", "وضعه في Jenkinsfile"],
        ["Telegram bot token", "K8s Secret <code class='inline'>alertmanager-telegram-config</code> (ملف git-ignored)", "رفعه إلى المستودع"],
        ["Grafana admin", "Secret يديره helm <code class='inline'>grafana-admin-credentials</code>", "كتابته في README"],
        ["AWS credentials", "لا شيء — IRSA", "static keys في Jenkins"],
    ],
    widths=["26%", "44%", "30%"],
  ) + r"""
  <div class="callout danger">
    <div class="callout-title">⛔ قائمة تدوير إلزامية</div>
    <div class="callout-body">
      أي سر ظهر في محادثة أو log أو لقطة شاشة يُعتبر مكشوفًا:
      <b>Telegram bot token</b> (BotFather → Revoke)،
      <b>SonarQube token</b> (My Account → Security → Revoke)،
      <b>Jenkins admin password</b>، <b>Grafana admin</b>،
      و<b>DJANGO_SECRET_KEY</b> (تدويره يُبطل الجلسات الحالية، وهذا مقبول).
      بعد التدوير، حدّث الـ Secret في Kubernetes وأعد تشغيل ما يعتمد عليه.
    </div>
  </div>

  <h2><span class="num">10.8</span>الحالة (State) والبيانات</h2>
  <ul>
    <li><b>Terraform state</b>: S3 مشفّر + versioning + public block + TLS-only + قفل.</li>
    <li><b>EBS</b>: مشفّر (root volume في jenkins.tf)، وgp2 volumes الخاصة بالـ PVC تعتمد تشفير الحساب الافتراضي.</li>
    <li><b>ECR</b>: AES256 + scan-on-push.</li>
    <li><b>SQLite</b>: على volume خاص، لا يُنسخ إلى الصورة.</li>
  </ul>

  <h2><span class="num">10.9</span>ما لم يُفعَّل بعد (بوعي)</h2>
  """ + table(
    ["النقص", "الأثر", "الخطوة المقترحة"],
    [
        ["TLS على ALB", "الترافيك HTTP", "شهادة ACM + listener 443 + redirect"],
        ["NetworkPolicies", "حركة داخلية غير مقيّدة", "default-deny + السماح للمسارات المطلوبة"],
        ["WAF/CloudFront", "لا حماية من هجمات طبقة 7", "AWS WAF على ALB"],
        ["Prometheus auth", "لوحة المقاييس عامة", "خلف proxy أو داخل الكلاستر فقط"],
        ["Secrets Manager/ESO", "الأسرار يدوية", "External Secrets Operator"],
        ["PodDisruptionBudget/HPA", "لا مرونة أثناء الصيانة", "PDB + HPA (بعد RDS)"],
    ],
    widths=["26%", "32%", "42%"],
  ) + r"""

  <div class="callout ok">
    <div class="callout-title">✅ المبدأ الحاكم</div>
    <div class="callout-body">
      كل طبقة تفترض اختراق ما فوقها. لو سُرّب توكن، دوره محدود وينتهي.
      لو اختُرق الـ agent، لا يرى Secrets. لو كُتب ملف، الـ rootfs للقراءة
      فقط. هذا هو معنى «defense in depth» عمليًا.
    </div>
  </div>
</section>
"""
