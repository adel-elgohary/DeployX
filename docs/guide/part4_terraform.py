from common import table, callout, diagram, code

HTML = r"""
<section class="chapter" id="ch4-terraform">
  <div class="chapter-band">
    <span class="chapter-kicker">CHAPTER 04</span>
    <span class="chapter-num">04</span>
    <h1>Terraform: AWS كبنية تحتية كود</h1>
    <p class="chapter-sub">VPC · EKS · ECR · Jenkins · IRSA · Remote State — كل مورد موثّق ومبرَّر</p>
  </div>

  <p>
    كل ما سبق (التطبيق، الصورة، manifests) يحتاج مكانًا يعمل عليه: شبكة،
    كلاستر، مستودع صور، وسيرفر CI. بناء هذه الأشياء من الـ Console يعني
    ذاكرة بشرية وعدم قابلية للتكرار. Terraform يحوّلها إلى ملفات مفهومة،
    قابلة للمراجعة في Git، ومتتبَّعة في state.
  </p>

  <h2><span class="num">4.1</span>لماذا طبقتان: bootstrap وinfra؟</h2>
  """ + diagram(r"""
bootstrap/  (local state, run once)
    |
    +--> S3 bucket: devops27-tfstate-610699583602
          versioning + SSE + public block + TLS-only
    |
    v
infra/  (remote state in that bucket)
    |
    +--> VPC (3 AZs, public/private, 1 NAT)
    +--> EKS (control plane, node group, addons, access entry)
    +--> EBS CSI (IRSA)
    +--> ECR (reddit-clone + legacy flask)
    +--> Jenkins EC2 + EIP + IAM + SG
    +--> IRSA role for the Jenkins agent
""", "طبقتا Terraform: من يصنع من؟") + r"""
  <p>
    المشكلة الكلاسيكية: لو وضعت backend الـ S3 داخل نفس الـ stack الذي ينشئ
    الـ bucket، فمن أين يقرأ Terraform الـ state قبل أن يوجد الـ bucket؟
    لذلك نفصل: <b>bootstrap</b> بحالة محلية ينشئ الـ bucket، ثم <b>infra</b>
    يستخدمه. bootstrap يُشغَّل مرة واحدة (أو عند إعادة بناء الحساب).
  </p>

  <h2><span class="num">4.2</span>bootstrap: صندوق الحالة</h2>
  """ + code("bootstrap/providers.tf", title="bootstrap/providers.tf") + r"""
  """ + code("bootstrap/main.tf", title="bootstrap/main.tf (1–111)") + r"""
  <ul>
    <li><b>Versioning</b>: كل تغيير في state يُحفظ كنسخة؛ يمكن استرجاع حالة سابقة لو تلف الملف.</li>
    <li><b>SSE AES256 + bucket_key_enabled</b>: تشفير على الخادم.</li>
    <li><b>Public access block (أربعة خيارات)</b>: يمنع أي وصول عام حتى لو أُضيفت سياسة خاطئة لاحقًا.</li>
    <li><b>BucketOwnerEnforced</b>: يلغي ACLs ويجعل الملكية للمالك فقط — أبسط وأأمن.</li>
    <li><b>Lifecycle</b>: تنظيف multipart غير المكتمل بعد 7 أيام، وحذف النسخ القديمة بعد 90 يومًا.</li>
    <li><b>DenyInsecureTransport</b>: أي طلب <code class="inline">aws:SecureTransport=false</code> يُرفض — لا HTTP.</li>
  </ul>

  <h2><span class="num">4.3</span>infra: الإعدادات والـ backend</h2>
  """ + code("infra/providers.tf", title="infra/providers.tf") + r"""
  <p>
    <code class="inline">use_lockfile = true</code> ميزة Terraform ≥ 1.11: القفل
    يتم عبر ملف في نفس الـ bucket بدل جدول DynamoDB منفصل. أبسط وأرخص.
    تعليق الملف يوضّح أن Kubernetes <b>ليس</b> مسؤولية Terraform — قرار
    معماري مهم سنشرحه في الفصل ١٠.
  </p>

  <h2><span class="num">4.4</span>المتغيّرات والتحقق</h2>
  """ + code("infra/variables.tf", title="infra/variables.tf (1–133)") + r"""
  <p>
    أهم جزء هنا هو <b>validation</b> على <code class="inline">admin_cidr</code>:
  </p>
  <div class="code"><div class="code-title"><span class="dot"></span>HCL — منع 0.0.0.0/0</div><pre><code><span class="line"><span class="ln">1</span> validation {</span><span class="line"><span class="ln">2</span>   condition     = can(cidrhost(var.admin_cidr, 0)) &amp;&amp; var.admin_cidr != "0.0.0.0/0"</span><span class="line"><span class="ln">3</span>   error_message = "admin_cidr must be a valid CIDR and must not be 0.0.0.0/0."</span><span class="line"><span class="ln">4</span> }</span></code></pre></div>
  <p>
    هذا يمنع الخطأ الأمني الشائع قبل وصوله لـ plan أصلًا: فتح Jenkins للعالم.
    التحقق يحدث أثناء <code class="inline">validate/plan</code> وليس بعد
    <code class="inline">apply</code>.
  </p>

  <h2><span class="num">4.5</span>VPC: الشبكة</h2>
  """ + code("infra/vpc.tf", title="infra/vpc.tf") + r"""
  """ + diagram(r"""
VPC 10.0.0.0/16
├── public  10.0.101.0/24  (AZ-a)  <- NAT GW, Jenkins EC2, ALB
├── public  10.0.102.0/24  (AZ-b)  <- ALB
├── public  10.0.103.0/24  (AZ-c)  <- ALB
├── private 10.0.1.0/24    (AZ-a)  <- EKS nodes
├── private 10.0.2.0/24    (AZ-b)  <- EKS nodes
└── private 10.0.3.0/24    (AZ-c)  <- EKS nodes

private -> NAT (single) -> Internet (outbound only)
public  -> Internet Gateway (ALB inbound)
""", "تخطيط الشبكة") + r"""
  <p>
    لماذا private subnets للنودز؟ لأن الـ nodes لا يجب أن تكون قابلة للوصول
    من الإنترنت مباشرة. الخروج للإنترنت (سحب صور ECR، تحديثات) يمر عبر NAT.
    وسوم <code class="inline">kubernetes.io/role/elb</code> و
    <code class="inline">cluster/...=shared</code> ضرورية ليكتشف AWS Load
    Balancer Controller الـ subnets ويضع فيها الـ ALB.
  </p>

  <h2><span class="num">4.6</span>EKS: الكلاستر والنودز</h2>
  """ + code("infra/eks.tf", title="infra/eks.tf (1–81)") + r"""
  """ + table(
    ["الإعداد", "القيمة", "الشرح"],
    [
        ["kubernetes_version", "1.36", "إصدار مدعوم."],
        ["endpoint_public_access", "true", "لتتمكن من إدارة الكلاستر من جهازك."],
        ["endpoint_private_access", "true", "الـ nodes والـ Jenkins داخل VPC يستخدمون المسار الخاص."],
        ["enable_irsa", "true", "ينشئ OIDC provider — أساس كل الأدوار التي تعمل من داخل Pods."],
        ["node group", "2 × t3.medium AL2023", "min 1 / max 3، ON_DEMAND."],
        ["addons", "vpc-cni (before_compute), kube-proxy, coredns", "الشبكة والتوجيه وDNS."],
        ["access_entries", "jenkins -> AmazonEKSClusterAdminPolicy", "حتى يستطيع الـ controller إدارة الموارد (لكن RBAC داخل الكلاستر يقيّد الـ agent)."],
    ],
    widths=["28%", "30%", "42%"],
    cls="compact",
  ) + r"""
  <div class="callout warn">
    <div class="callout-title">⚠️ Jenkins لديه cluster-admin على مستوى EKS، لكن…</div>
    <div class="callout-body">
      هذا مطلوب لكي يستطيع الـ controller رؤية الكلاستر وتشغيل الـ agents.
      لكن <b>الـ agent نفسه</b> يعمل بـ ServiceAccount <code class="inline">jenkins</code>
      وRoleBinding محدود في <code class="inline">deployx</code> فقط. أي عملية
      <code class="inline">kubectl</code> من داخل الـ agent تخضع للـ RBAC، لا
      لصلاحية الـ EC2. هذا فصل مقصود بين "من يخطط" و"من ينفّذ".
    </div>
  </div>

  <h2><span class="num">4.7</span>EBS CSI: أساس الـ PVC</h2>
  """ + code("infra/addons.tf", title="infra/addons.tf") + r"""
  <p>
    ثلاثة أشياء يجب أن تتطابق: (1) الـ OIDC issuer، (2) الـ audience
    <code class="inline">sts.amazonaws.com</code>، (3) الـ subject
    <code class="inline">system:serviceaccount:kube-system:ebs-csi-controller-sa</code>.
    لو اختلف أي واحد، لن يستطيع الـ driver استلام صلاحيات AWS، وستبقى
    الـ PVC في <code class="inline">Pending</code>.
  </p>

  <h2><span class="num">4.8</span>ECR: مستودع الصور</h2>
  """ + code("infra/ecr.tf", title="infra/ecr.tf") + r"""
  <ul>
    <li><b>scan_on_push</b>: فحص CVE تلقائي عند كل رفع (طبقة دفاع ثانية بعد Trivy في CI).</li>
    <li><b>lifecycle: keep last 10</b>: يمنع تراكم الصور وتكاليف التخزين.</li>
    <li><b>encryption AES256</b>: تشفير الصور المخزّنة.</li>
    <li><b>force_delete = false</b>: حماية من الحذف بالخطأ أثناء <code class="inline">terraform destroy</code> لو المستودع فيه صور.</li>
  </ul>

  <h2><span class="num">4.9</span>IRSA: كيف يحصل الـ agent على صلاحيات ECR؟</h2>
  """ + code("infra/irsa-jenkins-agent.tf", title="infra/irsa-jenkins-agent.tf (1–86)") + r"""
  """ + diagram(r"""
Jenkins agent Pod
  |  ServiceAccount: jenkins (namespace jenkins)
  |  token projected by Kubernetes
  v
AWS STS AssumeRoleWithWebIdentity
  |  trust policy checks:
  |    aud == sts.amazonaws.com
  |    sub == system:serviceaccount:jenkins:jenkins
  v
role devops27-jenkins-agent
  |  policy: EcrGetAuthorizationToken (*)
  |          EcrRepositoryPushPull (only the two repos)
  v
temporary credentials (expire automatically)
""", "سلسلة IRSA من Pod إلى ECR") + r"""
  <p>
    الفرق الجوهري عن الطريقة القديمة: <b>لا مفاتيح ثابتة</b> في Jenkins
    credentials ولا في ملفات. كل Pod يحصل على بيانات اعتماد مؤقتة ترتبط
    بهويته. حتى لو سُرّبت، تنتهي صلاحيتها.
  </p>

  <h2><span class="num">4.10</span>Jenkins EC2</h2>
  """ + code("infra/jenkins.tf", title="infra/jenkins.tf (1–155)") + r"""
  """ + table(
    ["العنصر", "الغرض"],
    [
        ["IAM role + instance profile", "SSM + ECR PowerUser + EKS describe/access."],
        ["Security Group", "8080/9000 من admin CIDRs + VPC CIDR (للـ agents)، ولا 0.0.0.0/0."],
        ["EIP", "عنوان ثابت للـ Jenkins وSonarQube."],
        ["IMDSv2 required", "يمنع SSRF من قراءة بيانات الاعتماد عبر IMDSv1."],
        ["root gp3 encrypted 30GB", "مساحة لـ Docker + SonarQube."],
        ["user_data_replace_on_change", "أي تعديل في bootstrap يعيد إنشاء السيرفر نظيفًا."],
    ],
    widths=["34%", "66%"],
  ) + r"""
  <div class="callout note">
    <div class="callout-title">ℹ️ ماذا عن SSH؟</div>
    <div class="callout-body">
      لا يوجد منفذ 22 مفتوح. الدخول عبر AWS Systems Manager Session Manager:
      <code class="inline">aws ssm start-session --target &lt;instance-id&gt;</code>.
      لا مفتاح SSH، لا bastion، وكل جلسة مسجّلة في CloudTrail.
    </div>
  </div>

  <h2><span class="num">4.11</span>user-data: تهيئة السيرفر</h2>
  """ + code("infra/templates/jenkins-user-data.sh.tftpl", title="infra/templates/jenkins-user-data.sh.tftpl (1–176)") + r"""
  <p>
    هذا السكربت يعمل مرة عند أول إقلاع (وبعد أي تغيير بسبب
    <code class="inline">user_data_replace_on_change</code>). ترتيب التنفيذ:
  </p>
  <ol>
    <li><b>2GB swap</b>: SonarQube + Jenkins على t3.medium (4GB RAM) يحتاجان مساحة طوارئ.</li>
    <li><b>Java 21</b>: إصدارات Jenkins الحديثة ترفض Java أقدم.</li>
    <li><b>Jenkins</b>: من مستودع Debian الرسمي بمفتاح 2026 (المفتاح القديم انتهى).</li>
    <li><b>Docker</b>: للـ SonarQube container (ليس لبناء الصور — البناء Kaniko).</li>
    <li><b>AWS CLI v2 + kubectl + Terraform + Trivy + Node + ArgoCD CLI</b>: أدوات تشغيل.</li>
    <li><b>SonarQube container</b>: <code class="inline">sonarqube:lts-community</code> على 9000.</li>
    <li><b>kubeconfig service</b>: وحدة systemd تعيد ضبط kubeconfig بعد كل reboot، مع 20 محاولة لأن الكلاستر قد يكون ما زال يُنشأ.</li>
  </ol>

  <h2><span class="num">4.12</span>المخرجات: العقد مع بقية المشروع</h2>
  """ + code("infra/outputs.tf", title="infra/outputs.tf (1–145)") + r"""
  <p>
    الـ outputs ليست للعرض فقط؛ هي <b>واجهة</b> بين Terraform والـ pipeline:
  </p>
  <ul>
    <li><code class="inline">jenkins_agent_role_arn</code>: يوضع في annotation الـ ServiceAccount.</li>
    <li><code class="inline">configure_kubectl</code>: أمر جاهز يُنفَّذ لضبط kubectl.</li>
    <li><code class="inline">jenkins_env</code>: كل القيم التي يحتاجها Jenkins (ECR registry/repo، namespace…).</li>
    <li><code class="inline">jenkins_ssm_command</code> و<code class="inline">jenkins_initial_password_command</code>: للوصول دون SSH.</li>
  </ul>

  <h2><span class="num">4.13</span>دورة حياة Terraform</h2>
  """ + diagram(r"""
terraform init
  |  downloads providers, configures S3 backend
  v
terraform validate
  |  checks syntax + variable validation (e.g. no 0.0.0.0/0)
  v
terraform plan -out=tfplan
  |  refresh state, compute diff, save plan
  v
terraform apply tfplan
  |  create/update resources, write state (with S3 lock)
  v
terraform plan   (again)
  |  expected: "No changes. Your infrastructure matches the configuration."
  v
drift = 0
""", "دورة Terraform من init إلى drift check") + r"""

  <div class="callout ok">
    <div class="callout-title">✅ الحالة النهائية</div>
    <div class="callout-body">
      بعد الـ apply الأخير، <code class="inline">terraform plan</code> يرجع
      <b>No changes</b> — أي لا drift بين الكود والواقع. هذا دليل أن كل
      التغييرات اليدوية (لو حدثت) أُعيدت إلى الكود، وأن البنية قابلة لإعادة
      البناء من الصفر بنفس الملفات.
    </div>
  </div>

  <h2><span class="num">4.14</span>أوامر مرجعية</h2>
  <div class="code"><div class="code-title"><span class="dot"></span>bash — Terraform</div><pre><code><span class="line"><span class="ln">1</span> cd bootstrap &amp;&amp; terraform init &amp;&amp; terraform apply</span><span class="line"><span class="ln">2</span> cd ../infra &amp;&amp; terraform init</span><span class="line"><span class="ln">3</span> terraform validate</span><span class="line"><span class="ln">4</span> terraform plan -out=tfplan</span><span class="line"><span class="ln">5</span> terraform apply tfplan</span><span class="line"><span class="ln">6</span> terraform plan                      # expect: No changes</span><span class="line"><span class="ln">7</span> terraform output -raw configure_kubectl | bash</span><span class="line"><span class="ln">8</span> terraform output -raw jenkins_agent_role_arn</span><span class="line"><span class="ln">9</span> terraform output -json jenkins_env</span></code></pre></div>
</section>
"""
