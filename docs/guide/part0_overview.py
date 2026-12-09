from common import table, callout, diagram, code

HTML = r"""
<section class="chapter" id="ch0-overview">
  <div class="chapter-band">
    <span class="chapter-kicker">CHAPTER 00</span>
    <span class="chapter-num">00</span>
    <h1>نظرة عامة على DeployX</h1>
    <p class="chapter-sub">ما الذي بنيناه، ولماذا، وكيف تتصل الأجزاء ببعضها قبل الدخول في التفاصيل</p>
  </div>

  <p>
    <b>DeployX</b> هو اسم المنصة التي بُنيت حول تطبيق <b>Readit</b> — نسخة مصغّرة
    من Reddit مكتوبة بـ Django. الهدف لم يكن كتابة تطبيق ويب فقط، بل إثبات دورة
    حياة كاملة: كود يُختبر ويُحلَّل ويُبنى كصورة، ثم يُفحص أمنيًا، ثم يُرفع إلى
    مستودع صور، ثم يُنشر على Kubernetes، ثم يُراقَب، ثم يُنبّه الفريق عند وجود
    مشكلة. وكل البنية التحتية التي تحمل هذه الدورة مكتوبة ككود Terraform.
  </p>

  <div class="kpi-grid">
    <div class="kpi"><div class="big">1</div><div class="lbl">تطبيق Django (Readit) على EKS</div></div>
    <div class="kpi"><div class="big">8</div><div class="lbl">مراحل في Jenkins Pipeline</div></div>
    <div class="kpi"><div class="big">2</div><div class="lbl">عقد EKS من نوع t3.medium</div></div>
    <div class="kpi"><div class="big">19/19</div><div class="lbl">Prometheus targets up</div></div>
    <div class="kpi"><div class="big">970</div><div class="lbl">أسطر كود محللة في SonarQube</div></div>
    <div class="kpi"><div class="big">0</div><div class="lbl">تغييرات Terraform drift</div></div>
  </div>

  <h2><span class="num">0.1</span>المشكلة التي يحلّها المشروع</h2>
  <p>
    في المشاريع الدراسية المعتادة يعمل التطبيق على جهاز المطوّر: <code class="inline">python manage.py runserver</code>
    وينتهي الأمر. لكن في الواقع، بين «الكود يعمل عندي» و«الكود يعمل للناس» توجد
    فجوة كبيرة: من يبني الصورة؟ من يفحصها؟ كيف تُنشر؟ ماذا لو فشل النشر؟ كيف
    نعرف أن الموقع وقع؟ كيف نحافظ على البيانات بعد إعادة تشغيل الـ Pod؟
    هذا المشروع يجيب على هذه الأسئلة عمليًا:
  </p>
  <ul>
    <li><b>التكرار (Reproducibility):</b> نفس الصورة تُبنى في CI وتعمل في الإنتاج، لا اختلافات «عندي بس».</li>
    <li><b>الأتمتة:</b> أمر واحد أو دفعة Git تTrigّger خط كامل من الاختبار حتى التحقق من الصحة.</li>
    <li><b>الأمان:</b> فحص CVE قبل النشر، وأقل صلاحية ممكنة للـ CI، وحاوية غير جذرية.</li>
    <li><b>الملاحظة (Observability):</b> أرقام حقيقية عن الـ CPU والذاكرة والشبكة والقرص، وإنذارات تصل على Telegram.</li>
    <li><b>الاستمرارية:</b> قاعدة SQLite على EBS volume لا تُمحى مع كل نشر.</li>
  </ul>

  <h2><span class="num">0.2</span>الطبقات: كيف نقرأ المشروع</h2>
  <p>
    أفضل طريقة لفهم المشروع هي رؤيته كطبقات فوق بعضها. كل طبقة تعتمد على التي
    تحتها، وكل فصل من هذا الدليل يغطي طبقة أو أكثر:
  </p>
  """ + diagram(r"""
+---------------------------------------------------------------+
|  L5  DELIVERY & QUALITY                                       |
|      Jenkins pipeline · SonarQube · Trivy · GitHub            |
+---------------------------------------------------------------+
|  L4  ORCHESTRATION                                            |
|      EKS · Deployment · Service · Ingress/ALB · PVC · RBAC    |
+---------------------------------------------------------------+
|  L3  IMAGE                                                    |
|      Dockerfile (multi-stage) · Amazon ECR · tags             |
+---------------------------------------------------------------+
|  L2  APPLICATION                                              |
|      Django 5.2 · Gunicorn · WhiteNoise · SQLite              |
+---------------------------------------------------------------+
|  L1  INFRASTRUCTURE                                           |
|      VPC · subnets · NAT · IAM · EC2 (Jenkins) · EKS control  |
+---------------------------------------------------------------+
|  L0  OBSERVABILITY (cross-cutting)                            |
|      Prometheus · Grafana · Alertmanager · Telegram           |
+---------------------------------------------------------------+
""", "طبقات المنصة — كل فصل يغطي طبقة") + r"""

  <h2><span class="num">0.3</span>المعمارية الكاملة</h2>
  <p>
    الرسم التالي يجمع كل المكوّنات في صورة واحدة. اقرأه من اليسار (المطوّر)
    إلى اليمين (المستخدم)، ثم من أعلى (البناء) إلى أسفل (التشغيل والمراقبة):
  </p>
  """ + diagram(r"""
 Developer                GitHub                     Jenkins Controller (EC2)
    |                        |                              |
    |  git push              |  Pipeline from SCM           |
    +----------------------->+----------------------------->+
                                                            |
                                              creates agent Pod via
                                              Kubernetes plugin
                                                            |
                                                            v
 +------------------------------ EKS cluster: devops27-eks ------------------------------+
 |  namespace: jenkins                              namespace: deployx                   |
 |  +--------------------------------------+        +-------------------------------+    |
 |  | Jenkins Agent Pod                    |        | Deployment readit             |    |
 |  |  awscli | kaniko | crane | trivy     |        |  Django + Gunicorn :8000      |    |
 |  |  sonar  | kubectl| python| jnlp      |        |  1 replica (SQLite/RWO)       |    |
 |  +---+--------+---------+--------+------+        +-------+---------------+-------+    |
 |      |        |         |        |                       |               |            |
 |      |        |         |        +--> kubectl set image |               |            |
 |      |        |         |             +-----------------+               |            |
 |      |        |         +--> crane push --> ECR --> image pull ---------+            |
 |      |        +--> trivy scan (tar)                     |               |            |
 |      +--> kaniko build --> readit.tar                   |               |            |
 |                                                          |               |            |
 |  +-------------------------------------------------------+               |            |
 |  | Prometheus  --scrape-->  kubelet / cAdvisor / kube-state-metrics     |            |
 |  |      |                                                               |            |
 |  |      +--> Grafana dashboards                                         |            |
 |  |      +--> Alert rules --> Alertmanager --> Telegram                 |            |
 |  +----------------------------------------------------------------------+            |
 +---------------------------------------------------------------------------------------+
              ^                                                  |
              |  HTTP :80                                        | EBS gp2
              |                                                  v
        +-----+------------------+                       +------------------+
        | Shared ALB (Ingress)   |                       | PVC readit-data  |
        |  /          -> Readit  |                       | SQLite db.sqlite3|
        |  /grafana   -> Grafana |                       +------------------+
        |  /prometheus-> Prom.   |
        +-----+------------------+
              ^
              |
          End users
""", "المعمارية الكاملة: CI/CD + التطبيق + المراقبة") + r"""

  <div class="two-col">
    <div>
      <h3>مسار الطلب (Request path)</h3>
      """ + diagram(r"""
Browser
  |
  | GET /
  v
AWS ALB (internet-facing)
  |
  | Ingress rule "/" (order 40)
  v
Service readit (ClusterIP :80)
  |
  v
Pod readit (django :8000)
  |
  v
Gunicorn (2 workers)
  |
  v
Django URL resolver
  |-- /healthz/  -> JsonResponse
  |-- /admin/    -> admin
  |-- /          -> forum.urls
  v
View -> ORM -> SQLite (/data/db.sqlite3 on EBS)
  |
  v
Template + WhiteNoise static -> HTML response
""", "من المتصفح إلى قاعدة البيانات") + r"""
    </div>
    <div>
      <h3>مسار التسليم (Delivery path)</h3>
      """ + diagram(r"""
git push (main)
  |
  v
Jenkins controller
  |
  v
Agent Pod (8 containers)
  |
  +-- Checkout
  +-- Unit tests (python)
  +-- SonarQube analysis (sonar)
  +-- ECR auth (awscli + IRSA)
  +-- Kaniko build -> tar
  +-- Trivy scan (HIGH/CRITICAL gate)
  +-- crane push + tags
  +-- kubectl set image + rollout
  +-- GET /healthz/ smoke test
  |
  v
New Pod with build-N image
""", "من git push إلى Pod جديد") + r"""
    </div>
  </div>

  <h2><span class="num">0.4</span>خريطة المستودع</h2>
  <p>
    المستودع مقسوم إلى خمس مناطق واضحة. القاعدة الذهبية: <b>Terraform لا يدير
    موارد Kubernetes</b>، و<b>Kubernetes manifests لا تحتوي أسرارًا حقيقية</b>.
  </p>
  """ + diagram(r"""
DeployX/
├── bootstrap/                 S3 bucket + lock for Terraform remote state
│   ├── main.tf                bucket, versioning, SSE, public block, TLS deny
│   ├── providers.tf           AWS provider + S3 backend
│   └── variables.tf           bucket name, region, force_destroy
├── infra/                     AWS infrastructure (Terraform)
│   ├── providers.tf           backend s3 + AWS provider + default tags
│   ├── variables.tf           VPC/EKS/Jenkins/admin CIDR validation
│   ├── locals.tf              tags + AZ slice
│   ├── data.tf                caller identity, partition, AZs, Ubuntu AMI
│   ├── vpc.tf                 VPC module: subnets, NAT, ELB tags
│   ├── eks.tf                 EKS module: node group, addons, access entry
│   ├── addons.tf              EBS CSI driver + IRSA role
│   ├── ecr.tf                 reddit-clone + legacy flask repos
│   ├── irsa-jenkins-agent.tf  IRSA role for the agent SA (ECR only)
│   ├── jenkins.tf             EC2, EIP, IAM, SG, IMDSv2
│   ├── outputs.tf             cluster/ECR/Jenkins/SSM outputs
│   ├── templates/
│   │   └── jenkins-user-data.sh.tftpl
│   └── manifests/             StorageClass + Jenkins SA annotation
├── app/                       Django application (Readit)
│   ├── manage.py
│   ├── config/                settings, root urls, wsgi/asgi
│   ├── forum/                 models, views, forms, urls, admin,
│   │   ├── templates/         base + partials + auth pages
│   │   ├── static/forum/      style.css
│   │   ├── management/        seed command
│   │   ├── migrations/        0001_initial.py
│   │   └── tests.py           20 unit tests
│   ├── Dockerfile             multi-stage, non-root, collectstatic
│   ├── .dockerignore
│   ├── requirements.txt
│   └── sonar-project.properties
├── k8s/                       Kubernetes manifests (kubectl apply -k)
│   ├── namespace.yaml, rbac.yaml, configmap.yaml, pvc.yaml
│   ├── deployment.yaml, service.yaml, ingress.yaml
│   ├── secret.example.yaml    example only (real secret NOT committed)
│   ├── kustomization.yaml
│   └── monitoring/            dashboard ConfigMap + Telegram template
├── demo/                      video build script + real screenshots (untracked)
├── Jenkinsfile                the CI/CD pipeline
└── README.md                  live URLs, steps, security, troubleshooting
""", "شجرة المستودع (الملفات الأساسية)") + r"""

  <h2><span class="num">0.5</span>التسلسل الزمني للبناء</h2>
  <p>
    المشروع لم يُكتب مرة واحدة؛ بُني على مراحل، وكل مرحلة أضافت طبقة. الجدول
    التالي مستخرج من تاريخ Git (40 commit) ويعطيك الصورة قبل الدخول في التفاصيل:
  </p>
  """ + table(
    ["المرحلة", "أهم ما تم", "الأثر"],
    [
        ["<b>1. الأساس</b><br><span class='small'>e4e4310 → 14ee6f6</span>", "Terraform: VPC + EKS + Jenkins + ECR + remote state.", "بنية تحتية قابلة للتكرار، لا موارد يدوية."],
        ["<b>2. أول CI</b><br><span class='small'>2167f86 → 6ce7610</span>", "Jenkins pipeline لبناء صورة Flask + Trivy.", "إثبات مفهوم البناء والفحص."],
        ["<b>3. الصلاحيات</b><br><span class='small'>863db3b → efa0e73</span>", "IRSA للـ agent + RBAC محدود + قفل بورتات الإدارة.", "Least privilege وبداية الـ hardening."],
        ["<b>4. نشر EKS</b><br><span class='small'>4bbcd3d → cf41c43</span>", "Namespace/deployment + ECR auth + push + deploy stages.", "أول دورة كاملة حتى الكلاستر."],
        ["<b>5. التحول لـ Django</b><br><span class='small'>a3c89af → 34be772</span>", "استبدال Flask بـ Readit، ALB مشترك، monitoring.", "التطبيق الحقيقي + المراقبة."],
        ["<b>6. التثبيت</b><br><span class='small'>79b6fe2 → c62ce73</span>", "إصلاح شروط النشر، توثيق، Dashboard، Telegram حقيقي.", "Build ناجح + إنذارات تعمل."],
        ["<b>7. الجودة</b><br><span class='small'>048f30d → 560fac0</span>", "SonarQube stage + token + SG + Build #14 + README.", "جودة الكود داخل الخط، وكل شيء موثّق."],
        ["<b>8. العرض</b><br><span class='small'>demo/ (untracked)</span>", "لقطات حقيقية + تعليق مصري + مونتاج.", "فيديو 2:54 يشرح المنصة."],
    ],
    widths=["22%", "46%", "32%"],
  ) + r"""

  <h2><span class="num">0.6</span>البيئة الحية (Live)</h2>
  <p>
    هذه هي العناوين التي كانت تعمل وقت التوثيق. لاحظ أن ALB DNS يتغيّر لو أُعيد
    إنشاء الـ ALB؛ طريقة قراءته الحالية موجودة في الفصل ٣.
  </p>
  """ + table(
    ["الخدمة", "العنوان", "ملاحظة"],
    [
        ["Readit (Django)", "<code class='inline'>http://k8s-devops27sharedpub-b4ff1661a6-926683279.us-east-1.elb.amazonaws.com/</code>", "build-14 · 1/1 Running"],
        ["Grafana", "<code class='inline'>.../grafana/</code>", "dashboard <code class='inline'>webapp-monitoring</code>"],
        ["Prometheus", "<code class='inline'>.../prometheus/</code>", "19/19 targets"],
        ["Jenkins", "<code class='inline'>http://44.218.200.38:8080</code>", "admin CIDRs + VPC"],
        ["SonarQube", "<code class='inline'>http://44.218.200.38:9000</code>", "project <code class='inline'>deployx-readit</code>"],
    ],
    widths=["18%", "58%", "24%"],
  ) + r"""
  <p class="small">
    بيانات الدخول الفعلية محفوظة خارج هذا المستند (Kubernetes Secrets / Jenkins credentials).
    أي كلمة مرور ظهرت في الجلسة يجب تدويرها. راجع الفصل ١٠.
  </p>

  <h2><span class="num">0.7</span>لماذا هذه القرارات؟</h2>
  <p>
    قبل الدخول في الكود، من المهم فهم «لماذا» وراء كل خيار، لأن المقابلات
    والمناقشات تركّز على القرار لا على الأمر:
  </p>
  """ + table(
    ["القرار", "البديل", "لماذا اخترناه"],
    [
        ["EKS بدل EC2 مباشر", "Docker Compose على EC2", "تعلّم orchestration حقيقي: probes, rollouts, services, ingress, PVC."],
        ["Kaniko بدل Docker daemon", "docker build على الـ agent", "بناء آمن بدون privileged daemon داخل Pod."],
        ["Trivy كبوابة", "فحص يدوي", "يمنع صورًا فيها HIGH/CRITICAL من الوصول للإنتاج."],
        ["IRSA بدل مفاتيح static", "AWS keys في Jenkins", "صلاحيات مؤقتة عبر OIDC، ولا أسرار طويلة العمر."],
        ["SQLite على PVC", "RDS", "بسيط ومجاني للمشروع، مع توضيح قيد replica=1."],
        ["Single NAT", "NAT لكل AZ", "توفير التكلفة في بيئة تعليمية."],
        ["ALB مشترك + IngressGroup", "ELB لكل Service", "توفير التكلفة وعنوان عام واحد للتطبيق والمراقبة."],
        ["SonarQube container", "Jenkins plugin", "لا اعتماد على plugin قديم؛ الـ scanner مستقل وقابل للتحديث."],
    ],
    widths=["22%", "26%", "52%"],
  ) + r"""

  <div class="callout why">
    <div class="callout-title">❓ سؤال يتكرر: هل هذا «إنتاجي» فعلًا؟</div>
    <div class="callout-body">
      المشروع <b>إنتاجي الطابع</b> لكنه lab تعليمي: TLS غير مفعّل على ALB،
      SQLite وليس PostgreSQL، Prometheus مكشوف بدون مصادقة، وJenkins admin
      cluster-admin. هذه قرارات واعية موثّقة في فصل القيود (الملحق F)، وليست
      أخطاء غير معروفة.
    </div>
  </div>
</section>
"""
