from common import table, callout, diagram, code

HTML = r"""
<section class="chapter" id="app-a">
  <div class="chapter-band">
    <span class="chapter-kicker">APPENDIX A</span>
    <span class="chapter-num">A</span>
    <h1>مرجع الأوامر</h1>
    <p class="chapter-sub">كل أمر تحتاجه، مجمّعًا حسب الأداة، مع الغرض وليس الحفظ الأعمى</p>
  </div>

  <p>
    الأوامر هنا مأخوذة من الاستخدام الفعلي في المشروع. لا تحفظها؛ افهم
    <b>ماذا تغيّر</b> و<b>كيف تتحقق</b>. القاعدة: كل أمر كتابة يحتاج أمر قراءة
    بعده يثبت النتيجة.
  </p>

  <h2><span class="num">A.1</span>Terraform</h2>
""" + table(
    ["الأمر", "الغرض", "التحقق بعده"],
    [
        ["<code class='inline'>terraform init</code>", "تنزيل providers وضبط الـ backend", "يظهر «Initializing the backend... Successfully configured»"],
        ["<code class='inline'>terraform validate</code>", "فحص الصياغة والمتغيّرات", "«Success! The configuration is valid.»"],
        ["<code class='inline'>terraform fmt -check -recursive</code>", "التنسيق القياسي", "لا ملفات تحتاج إعادة تنسيق"],
        ["<code class='inline'>terraform plan -out=tfplan</code>", "حساب الفرق وحفظه", "راجع عدد add/change/destroy"],
        ["<code class='inline'>terraform apply tfplan</code>", "تنفيذ نفس الـ plan المراجع", "«Apply complete!»"],
        ["<code class='inline'>terraform plan -detailed-exitcode</code>", "كشف drift", "exit 0 = لا تغييرات، 2 = drift"],
        ["<code class='inline'>terraform output -json jenkins_env</code>", "القيم التي يحتاجها Jenkins", "تحقق من registry/repo/namespace"],
        ["<code class='inline'>terraform state list</code>", "الموارد المُدارة", "قارنها بما تتوقعه"],
        ["<code class='inline'>terraform destroy</code>", "حذف البنية", "بعد حذف موارد Kubernetes أولًا"],
    ],
    widths=["40%", "32%", "28%"],
    cls="compact",
) + r"""

  <h2><span class="num">A.2</span>Kubernetes / kubectl</h2>
""" + table(
    ["الأمر", "الغرض"],
    [
        ["<code class='inline'>kubectl get nodes -o wide</code>", "حالة العقد وعناوينها الداخلية"],
        ["<code class='inline'>kubectl -n deployx get all,pvc,ingress</code>", "نظرة شاملة على التطبيق"],
        ["<code class='inline'>kubectl -n deployx describe pod -l app=readit</code>", "Events — أول مكان للتحقيق"],
        ["<code class='inline'>kubectl -n deployx logs deploy/readit -f</code>", "سجلات حيّة (stdout من Gunicorn)"],
        ["<code class='inline'>kubectl -n deployx logs deploy/readit --previous</code>", "سجلات الحاوية التي انهارت"],
        ["<code class='inline'>kubectl -n deployx rollout status deploy/readit</code>", "انتظار اكتمال النشر"],
        ["<code class='inline'>kubectl -n deployx rollout undo deploy/readit</code>", "التراجع للنسخة السابقة"],
        ["<code class='inline'>kubectl -n deployx rollout history deploy/readit</code>", "قائمة النسخ وأرقامها"],
        ["<code class='inline'>kubectl -n deployx scale deploy/readit --replicas=0</code>", "إيقاف مؤقت (صيانة)"],
        ["<code class='inline'>kubectl -n deployx exec deploy/readit -- python manage.py check --deploy</code>", "فحص إعدادات Django"],
        ["<code class='inline'>kubectl -n deployx exec deploy/readit -- python manage.py seed</code>", "بيانات تجريبية"],
        ["<code class='inline'>kubectl -n deployx exec -it deploy/readit -- sh</code>", "shell داخل الحاوية"],
        ["<code class='inline'>kubectl apply -k k8s/</code>", "تطبيق كل الـ manifests"],
        ["<code class='inline'>kubectl apply -f k8s/rbac.yaml</code>", "تحديث الصلاحيات"],
        ["<code class='inline'>kubectl -n deployx get endpoints readit</code>", "هل الـ Service يرى Pods؟"],
        ["<code class='inline'>kubectl -n deployx describe ingress readit</code>", "حالة ALB وقواعده"],
        ["<code class='inline'>kubectl auth can-i get secrets -n deployx</code>", "اختبار least privilege"],
        ["<code class='inline'>kubectl top pods -n deployx</code>", "استهلاك حالي (يحتاج metrics-server)"],
    ],
    widths=["52%", "48%"],
    cls="compact",
) + r"""

  <h2><span class="num">A.3</span>AWS CLI</h2>
""" + table(
    ["الأمر", "الغرض"],
    [
        ["<code class='inline'>aws sts get-caller-identity</code>", "من أنا الآن؟ (IRSA أم instance profile)"],
        ["<code class='inline'>aws ecr get-login-password --region us-east-1</code>", "توكن ECR (لا يُطبع في السجلات)"],
        ["<code class='inline'>aws ecr describe-images --repository-name devops27/reddit-clone</code>", "الصور والوسوم وتواريخ الرفع"],
        ["<code class='inline'>aws ecr describe-image-scan-findings --repository-name ... --image-id imageTag=build-14</code>", "نتائج فحص ECR"],
        ["<code class='inline'>aws eks update-kubeconfig --name devops27-eks --region us-east-1</code>", "ضبط kubeconfig"],
        ["<code class='inline'>aws eks describe-cluster --name devops27-eks --query 'cluster.status'</code>", "حالة الكلاستر"],
        ["<code class='inline'>aws ssm start-session --target &lt;instance-id&gt;</code>", "دخول للـ Jenkins بدون SSH"],
        ["<code class='inline'>aws s3 ls s3://devops27-tfstate-610699583602</code>", "التأكد من وجود الـ state"],
    ],
    widths=["58%", "42%"],
    cls="compact",
) + r"""

  <h2><span class="num">A.4</span>SonarQube API</h2>
  <div class="code"><div class="code-title"><span class="dot"></span>bash — quality evidence</div><pre><code><span class="line"><span class="ln">1</span> SONAR=http://44.218.200.38:9000</span><span class="line"><span class="ln">2</span> curl -s -u "$SONAR_TOKEN:" "$SONAR/api/qualitygates/project_status?projectKey=deployx-readit" | python -m json.tool</span><span class="line"><span class="ln">3</span> curl -s -u "$SONAR_TOKEN:" "$SONAR/api/measures/component?component=deployx-readit&amp;metricKeys=ncloc,bugs,vulnerabilities,code_smells,duplicated_lines_density" | python -m json.tool</span><span class="line"><span class="ln">4</span> curl -s -u "$SONAR_TOKEN:" "$SONAR/api/components/tree?component=deployx-readit&amp;metricKeys=ncloc" | python -m json.tool</span></code></pre></div>

  <h2><span class="num">A.5</span>Prometheus / Alertmanager</h2>
""" + table(
    ["العملية", "الأمر"],
    [
        ["فحص الصحة", "<code class='inline'>curl -fsS \"$ALB/prometheus/-/healthy\"</code>"],
        ["عدد الأهداف", "<code class='inline'>curl -s \"$ALB/prometheus/api/v1/targets?state=active\"</code>"],
        ["تنفيذ استعلام", "<code class='inline'>curl -s --get --data-urlencode 'query=kube_deployment_status_replicas_ready{namespace=\"deployx\"}' \"$ALB/prometheus/api/v1/query\"</code>"],
        ["قواعد التنبيه", "<code class='inline'>curl -s \"$ALB/prometheus/api/v1/rules\"</code>"],
        ["حقن إنذار تجريبي", "<code class='inline'>curl -X POST localhost:9093/api/v1/alerts ...</code>"],
        ["عدّاد الإرسال", "<code class='inline'>kubectl -n monitoring exec ... -- wget -qO- localhost:9093/metrics | grep notifications_total</code>"],
    ],
    widths=["24%", "76%"],
    cls="compact",
) + r"""

  <h2><span class="num">A.6</span>Jenkins</h2>
""" + table(
    ["العملية", "الطريقة"],
    [
        ["الحصول على كلمة المرور الأولية", "<code class='inline'>terraform -chdir=infra output -raw jenkins_initial_password_command</code> (ثم تنفيذها داخل SSM)"],
        ["فتح جلسة على السيرفر", "<code class='inline'>terraform -chdir=infra output jenkins_ssm_command</code>"],
        ["إعادة تشغيل Jenkins", "داخل SSM: <code class='inline'>sudo systemctl restart jenkins</code>"],
        ["قراءة سجل الخدمة", "داخل SSM: <code class='inline'>sudo journalctl -u jenkins -n 200 --no-pager</code>"],
        ["حذف agent قديم ليأخذ IRSA الجديد", "<code class='inline'>kubectl -n jenkins delete pod -l jenkins=slave</code>"],
        ["بناء من CLI", "<code class='inline'>java -jar jenkins-cli.jar -s http://... build deployx-readit -f</code>"],
    ],
    widths=["32%", "68%"],
    cls="compact",
) + r"""

  <div class="callout tip">
    <div class="callout-title">💡 نمط الفحص الثلاثي</div>
    <div class="callout-body">
      لكل عملية: (1) نفّذ، (2) اقرأ الحالة من الأداة نفسها، (3) تحقّق من
      النتيجة النهائية من طبقة أعلى. مثال: deploy → <code class="inline">rollout status</code>
      → <code class="inline">curl /healthz/</code>. هذا يمنع «نجاح كاذب».
    </div>
  </div>
</section>

<section class="chapter" id="app-b">
  <div class="chapter-band">
    <span class="chapter-kicker">APPENDIX B</span>
    <span class="chapter-num">B</span>
    <h1>خريطة الملفات</h1>
    <p class="chapter-sub">كل ملف في المستودع ووظيفته — مرجع سريع عند التنقّل</p>
  </div>

  <h2><span class="num">B.1</span>bootstrap/</h2>
""" + table(
    ["الملف", "الوظيفة"],
    [
        ["<code class='inline'>main.tf</code>", "S3 bucket للـ state: versioning، SSE، block public، deny HTTP، lifecycle"],
        ["<code class='inline'>providers.tf</code>", "AWS provider + backend محلي (لأن الـ bucket لم يُنشأ بعد)"],
        ["<code class='inline'>variables.tf</code>", "اسم الـ bucket، المنطقة، force_destroy"],
        ["<code class='inline'>outputs.tf</code>", "اسم الـ bucket للمرحلة التالية"],
        ["<code class='inline'>terraform.tfvars.example</code>", "نموذج القيم (بدون أسرار)"],
    ],
    widths=["36%", "64%"],
    cls="compact",
) + r"""

  <h2><span class="num">B.2</span>infra/</h2>
""" + table(
    ["الملف", "الوظيفة"],
    [
        ["<code class='inline'>providers.tf</code>", "backend S3 + use_lockfile + AWS provider + default tags"],
        ["<code class='inline'>variables.tf</code>", "VPC/EKS/Jenkins/CIDR + validation يمنع 0.0.0.0/0"],
        ["<code class='inline'>locals.tf</code>", "وسوم موحّدة واختيار AZs"],
        ["<code class='inline'>data.tf</code>", "caller identity، partition، AZs، أحدث Ubuntu AMI"],
        ["<code class='inline'>vpc.tf</code>", "VPC module: 3 AZs، public/private، NAT واحد، وسوم ELB"],
        ["<code class='inline'>eks.tf</code>", "EKS 1.36 + managed node group + addons + access entry"],
        ["<code class='inline'>addons.tf</code>", "EBS CSI driver + IRSA role (أساس الـ PVC)"],
        ["<code class='inline'>ecr.tf</code>", "مستودعا ECR: reddit-clone + legacy flask"],
        ["<code class='inline'>irsa-jenkins-agent.tf</code>", "دور الـ agent + policy ECR المحدودة + trust policy"],
        ["<code class='inline'>jenkins.tf</code>", "EC2 + EIP + IAM + SG + IMDSv2 + user_data"],
        ["<code class='inline'>outputs.tf</code>", "cluster/ECR/Jenkins/SSM/role ARN — العقد مع الـ pipeline"],
        ["<code class='inline'>templates/jenkins-user-data.sh.tftpl</code>", "تهيئة السيرفر: swap، Java، Jenkins، Docker، SonarQube، أدوات"],
        ["<code class='inline'>manifests/jenkins-agent-irsa-rbac.yaml</code>", "ServiceAccount + annotation IRSA"],
        ["<code class='inline'>manifests/storageclass-gp2.yaml</code>", "StorageClass الافتراضي gp2"],
    ],
    widths=["40%", "60%"],
    cls="compact",
) + r"""

  <h2><span class="num">B.3</span>app/ (Readit)</h2>
""" + table(
    ["الملف / المجلد", "الوظيفة"],
    [
        ["<code class='inline'>manage.py</code>", "نقطة دخول أوامر Django"],
        ["<code class='inline'>config/settings.py</code>", "كل الإعدادات من متغيّرات البيئة"],
        ["<code class='inline'>config/urls.py</code>", "التوجيه الجذري + <code class='inline'>/healthz/</code> + <code class='inline'>/admin/</code>"],
        ["<code class='inline'>config/wsgi.py</code>", "نقطة دخول Gunicorn"],
        ["<code class='inline'>forum/models.py</code>", "Community · Post · Comment · Vote"],
        ["<code class='inline'>forum/views.py</code>", "الصفحة الرئيسية، المجتمع، المنشور، التصويت، البحث، البروفايل"],
        ["<code class='inline'>forum/forms.py</code>", "تسجيل/دخول/منشور/تعليق/مجتمع"],
        ["<code class='inline'>forum/urls.py</code>", "مسارات التطبيق"],
        ["<code class='inline'>forum/admin.py</code>", "لوحة الإدارة"],
        ["<code class='inline'>forum/tests.py</code>", "20 اختبار وحدة"],
        ["<code class='inline'>forum/management/commands/seed.py</code>", "بيانات تجريبية (مستخدمون/مجتمعات/منشورات)"],
        ["<code class='inline'>forum/migrations/0001_initial.py</code>", "مخطط قاعدة البيانات الأول"],
        ["<code class='inline'>forum/templates/</code>", "base + partials + صفحات المصادقة والتطبيق"],
        ["<code class='inline'>forum/static/forum/style.css</code>", "تنسيق الواجهة"],
        ["<code class='inline'>Dockerfile</code>", "multi-stage، UID 1001، collectstatic، migrate+gunicorn"],
        ["<code class='inline'>.dockerignore</code>", "استبعاد .git/.venv/*.sqlite3/__pycache__"],
        ["<code class='inline'>requirements.txt</code>", "Django · gunicorn · whitenoise · tzdata"],
        ["<code class='inline'>sonar-project.properties</code>", "إعدادات التحليل والاستثناءات"],
    ],
    widths=["40%", "60%"],
    cls="compact",
) + r"""

  <h2><span class="num">B.4</span>k8s/ و demo/ و docs/</h2>
""" + table(
    ["الملف", "الوظيفة"],
    [
        ["<code class='inline'>namespace.yaml</code>", "namespace <code class='inline'>deployx</code> — حدّ الصلاحيات"],
        ["<code class='inline'>configmap.yaml</code>", "إعدادات Django غير السرية"],
        ["<code class='inline'>secret.example.yaml</code>", "مثال فقط — السر الحقيقي يُنشأ بأمر"],
        ["<code class='inline'>pvc.yaml</code>", "حجم SQLite (1Gi · gp2 · RWO)"],
        ["<code class='inline'>deployment.yaml</code>", "Pod واحد + probes + securityContext + resources"],
        ["<code class='inline'>service.yaml</code>", "ClusterIP :80 → :8000"],
        ["<code class='inline'>ingress.yaml</code>", "ALB مشترك، path /، health check /healthz/"],
        ["<code class='inline'>rbac.yaml</code>", "Role/RoleBinding للـ Jenkins agent داخل deployx"],
        ["<code class='inline'>kustomization.yaml</code>", "قائمة الموارد + image stable"],
        ["<code class='inline'>monitoring/readit-dashboard-configmap.yaml</code>", "لوحة Grafana (13 panel) تُلتقط بالـ sidecar"],
        ["<code class='inline'>monitoring/alertmanager-telegram.example.yaml</code>", "قالب التوجيه إلى Telegram (توكن مستبدل)"],
        ["<code class='inline'>monitoring/README.md</code>", "خطوات تركيب المراقبة واختبار التنبيه"],
        ["<code class='inline'>demo/build_video.py</code>", "مولّد الفيديو: لقطات + TTS + Pillow + ffmpeg"],
        ["<code class='inline'>demo/DeployX-Demo.mp4</code>", "الفيديو النهائي 2:54"],
        ["<code class='inline'>docs/build_guide.py</code>", "يجمع فصول الدليل ويطبع PDF"],
        ["<code class='inline'>docs/guide/*.py</code>", "فصول الدليل كوحدات HTML"],
        ["<code class='inline'>docs/guide/style.css</code>", "ستايل A4/RTL وبلوكات كود LTR"],
        ["<code class='inline'>Jenkinsfile</code>", "الـ pipeline كاملًا (8 مراحل + post)"],
        ["<code class='inline'>README.md</code>", "التوثيق الشامل والخطوات والحالة"],
    ],
    widths=["42%", "58%"],
    cls="compact",
) + r"""
</section>

<section class="chapter" id="app-c">
  <div class="chapter-band">
    <span class="chapter-kicker">APPENDIX C</span>
    <span class="chapter-num">C</span>
    <h1>أسئلة مراجعة وإجابات</h1>
    <p class="chapter-sub">الأسئلة التي تُطرح في المناقشة، وإجابات مختصرة مبنية على هذا المشروع</p>
  </div>

  <h2><span class="num">C.1</span>أسئلة معمارية</h2>

  <h3>س: لماذا EKS وليس EC2 مباشرة؟</h3>
  <p>
    لأن الهدف إثبات orchestration حقيقي: probes، rollouts، services، ingress،
    PVC، وRBAC. على EC2 مباشرة كنت سأثبت فقط أنني أعرف تشغيل process. EKS
    يعطي أيضًا قابلية استبدال العقد والفصل بين البنية والتطبيق.
  </p>

  <h3>س: لماذا لا يدير Terraform موارد Kubernetes؟</h3>
  <p>
    فصل المسؤوليات: Terraform يدير AWS (شبكة، كلاستر، IAM)، و<code class="inline">kubectl</code>
    يدير التطبيق. هذا يمنع دورات <code class="inline">apply</code> خطرة على workloads،
    ويسمح لفريق التطبيق بالنشر دون لمس الـ state. أيضًا يبقي الـ state صغيرًا
    وأقل عرضة للتعارض.
  </p>

  <h3>س: لماذا SQLite؟ ومتى تنتقل؟</h3>
  <p>
    SQLite ملف واحد، صفر تكلفة، وكافٍ لنسخة واحدة. القيد: RWO وreplica=1.
    الانتقال إلى RDS/PostgreSQL يصبح ضروريًا عند الحاجة إلى أكثر من نسخة،
    أو نسخ احتياطي مُدار، أو أحمال كتابة متزامنة.
  </p>

  <h3>س: لماذا ALB مشترك؟</h3>
  <p>
    التكلفة: ALB واحد بدل ثلاثة. العملية: عنوان عام واحد، وشهادة واحدة لاحقًا.
    التقنية: IngressGroup + <code class="inline">group.order</code> يضمن أن
    المسارات الأخص (<code class="inline">/grafana</code>) تُقيَّم قبل
    <code class="inline">/</code>.
  </p>

  <h2><span class="num">C.2</span>أسئلة CI/CD وأمان</h2>

  <h3>س: كيف يصل الـ agent إلى ECR بدون مفاتيح؟</h3>
  <p>
    IRSA: ServiceAccount عليه annotation بدور، والـ Pod يحصل على token موقّع،
    وSTS يستبدله ببيانات اعتماد مؤقتة. الدور يسمح فقط بـ push/pull على
    مستودعين محددين.
  </p>

  <h3>س: ما الذي يمنع نشر صورة بها ثغرة؟</h3>
  <p>
    ترتيب المراحل: Kaniko يبني tar محليًا (بلا push) → Trivy يفحصه
    بـ <code class="inline">--exit-code 1</code> على HIGH/CRITICAL → فقط بعد
    النجاح يرفع crane الصورة. أي فشل يعني أن الصورة لم تصل ECR أصلًا.
  </p>

  <h3>س: هل الـ agent يستطيع قراءة Secrets؟</h3>
  <p>
    لا. الـ Role لا تتضمن <code class="inline">secrets</code>. الإثبات:
    <code class="inline">kubectl auth can-i get secrets -n deployx</code> → no.
    هذا مقصود حتى لو اختُرق الـ agent.
  </p>

  <h3>س: أين توجد الأسرار؟</h3>
  <p>
    في Kubernetes Secrets تُنشأ بأوامر، وليس في Git. ملف Telegram الحقيقي
    git-ignored. أي سر ظهر في محادثة أو سجل يُعتبر مكشوفًا ويُدوّر.
  </p>

  <h3>س: لماذا Kaniko وليس Docker؟</h3>
  <p>
    Docker daemon يحتاج privileged ويتطلب socket على الـ node، وهذا سطح هجوم
    كبير. Kaniko يبني الصورة من userspace داخل الـ Pod دون daemon.
  </p>

  <h2><span class="num">C.3</span>أسئلة تشغيلية</h2>

  <h3>س: كيف تعرف أن الموقع وقع قبل المستخدم؟</h3>
  <p>
    Prometheus يراقب <code class="inline">kube_pod_status_ready</code> وrestarts
    وCPU/memory/PVC، وقواعد التنبيه ترسل warning/critical إلى Telegram.
    الجواب الكامل في الفصل ٧.
  </p>

  <h3>س: كيف تتراجع عن نشر سيئ؟</h3>
  <p>
    <code class="inline">kubectl rollout undo deployment/readit</code> ثم
    <code class="inline">rollout status</code> ثم فحص <code class="inline">/healthz/</code>.
    لأن كل نشر يستخدم <code class="inline">build-N</code> ثابتًا، فالرجوع
    يعيد صورة معروفة بالضبط.
  </p>

  <h3>س: ماذا لو أُعيد إنشاء الـ ALB؟</h3>
  <p>
    يتغيّر الـ hostname. اقرأه من الـ Ingress status. ولو
    <code class="inline">DJANGO_ALLOWED_HOSTS</code> محدودًا بالدومين القديم
    ستظهر <code class="inline">DisallowedHost</code> — لذلك إما <code class="inline">*</code>
    في الـ lab أو تحديث القيمة. التفاصيل في ٩.٧.
  </p>

  <h3>س: هل البنية قابلة لإعادة البناء من الصفر؟</h3>
  <p>
    نعم: bootstrap ثم infra ثم kubectl ثم Jenkins. الملحق E هو checklist
    كامل بترتيب التنفيذ. الـ state في S3 يجعل العملية قابلة للاستئناف.
  </p>

  <h3>س: ما أكبر نقطة ضعف متبقية؟</h3>
  <p>
    TLS غير مفعّل، وPrometheus بلا مصادقة، وSQLite أحادي النسخة. كلها
    موثّقة في الملحق F مع خطوة المعالجة. الاعتراف بها أهم من إخفائها.
  </p>
</section>

<section class="chapter" id="app-d">
  <div class="chapter-band">
    <span class="chapter-kicker">APPENDIX D</span>
    <span class="chapter-num">D</span>
    <h1>قاموس المصطلحات</h1>
    <p class="chapter-sub">Glossary عربي/إنجليزي للمصطلحات المستخدمة في المشروع</p>
  </div>

""" + table(
    ["المصطلح", "المعنى في هذا المشروع"],
    [
        ["<b>IaC</b>", "Infrastructure as Code — وصف البنية في ملفات (Terraform) بدل نقرات Console."],
        ["<b>State</b>", "ملف يحفظ ما أنشأه Terraform ويربط الكود بالموارد الحقيقية."],
        ["<b>Drift</b>", "فرق بين الـ state/الكود والواقع (تغيير يدوي لم يُسجَّل)."],
        ["<b>IRSA</b>", "IAM Roles for Service Accounts — ربط دور AWS بهوية Pod عبر OIDC، بلا مفاتيح."],
        ["<b>OIDC</b>", "بروتوكول هوية يُصدر توكنات موقّعة؛ EKS يستخدمه لـ IRSA."],
        ["<b>RBAC</b>", "نظام صلاحيات Kubernetes (Role/RoleBinding)."],
        ["<b>ServiceAccount</b>", "هوية داخلية للـ Pod يستخدمها للوصول لـ API أو لـ IRSA."],
        ["<b>Namespace</b>", "حدّ منطقي وحدّ صلاحيات للموارد."],
        ["<b>Deployment</b>", "كائن يدير ReplicaSets ويضمن العدد المطلوب من الـ Pods."],
        ["<b>ReplicaSet</b>", "يضمن عددًا محددًا من نسخ Pod لتطبيق معيّن."],
        ["<b>Rollout</b>", "عملية تحديث نسخة Deployment وإدارة انتقالها."],
        ["<b>Probe</b>", "فحص دوري: readiness (جاهز للترافيك) وliveness (أعد التشغيل)."],
        ["<b>PVC</b>", "PersistentVolumeClaim — طلب تخزين دائم يُترجم إلى EBS."],
        ["<b>RWO</b>", "ReadWriteOnce — الحجم يُثبَّت على عقدة واحدة في وقت واحد."],
        ["<b>Ingress</b>", "وصف توجيه HTTP؛ AWS Load Balancer Controller يحوّله إلى ALB."],
        ["<b>IngressGroup</b>", "دمج عدة Ingress في ALB واحد عبر <code class='inline'>group.name</code>."],
        ["<b>Kaniko</b>", "أداة بناء صور داخل حاوية بدون Docker daemon."],
        ["<b>Trivy</b>", "ماسح ثغرات للصور والحزم وإعدادات البنية."],
        ["<b>ECR</b>", "Elastic Container Registry — مستودع صور AWS."],
        ["<b>SonarQube</b>", "تحليل ثابت للجودة والأمان مع Quality Gate."],
        ["<b>Quality Gate</b>", "شروط نجاح/فشل لمشروع في SonarQube."],
        ["<b>ncloc</b>", "Non-Comment Lines of Code — أسطر الكود الفعلية."],
        ["<b>Alertmanager</b>", "يستقبل إنذارات Prometheus ويوجّهها/يجمعها/يكتمها."],
        ["<b>ServiceMonitor</b>", "كائن يخبر Prometheus Operator كيف يكتشف هدفًا للـ scrape."],
        ["<b>PromQL</b>", "لغة استعلام Prometheus."],
        ["<b>Sidecar</b>", "حاوية مساعدة في نفس الـ Pod (مثل Grafana dashboard loader)."],
        ["<b>Kustomize</b>", "أداة تجميع/تخصيص manifests بدون قوالب (kubectl -k)."],
        ["<b>Immutable tag</b>", "وسم لا يتغيّر (build-N) بخلاف latest."],
        ["<b>Smoke test</b>", "فحص سريع بعد النشر يثبت أن الخدمة تستجيب."],
        ["<b>SSM Session Manager</b>", "دخول آمن للسيرفر بدون SSH أو مفتاح أو bastion."],
        ["<b>IMDSv2</b>", "نسخة أكثر أمانًا من metadata service تمنع SSRF."],
        ["<b>Defense in depth</b>", "طبقات أمان متعددة، كل واحدة تفترض فشل الأخرى."],
    ],
    widths=["24%", "76%"],
    cls="compact",
) + r"""
</section>

<section class="chapter" id="app-e">
  <div class="chapter-band">
    <span class="chapter-kicker">APPENDIX E</span>
    <span class="chapter-num">E</span>
    <h1>إعادة البناء من الصفر</h1>
    <p class="chapter-sub">Checklist مرتّب: من حساب AWS فارغ إلى Readit يعمل على ALB</p>
  </div>

  <p>
    هذا الملحق هو الاختبار الحقيقي لقابلية التكرار. لو اتبعت هذه الخطوات
    بالترتيب على حساب جديد (مع تعديل أسماء/حساب)، يجب أن تصل لنفس النتيجة.
  </p>

  <h2><span class="num">E.1</span>المتطلبات المسبقة</h2>
""" + table(
    ["البند", "التحقق"],
    [
        ["AWS CLI v2 مع profile", "<code class='inline'>aws sts get-caller-identity</code>"],
        ["Terraform ≥ 1.11", "<code class='inline'>terraform version</code>"],
        ["kubectl متوافق مع 1.36", "<code class='inline'>kubectl version --client</code>"],
        ["Git", "<code class='inline'>git --version</code>"],
        ["صلاحيات إنشاء VPC/EKS/IAM/EC2/S3/ECR", "سياسة admin في حساب تجريبي"],
    ],
    widths=["40%", "60%"],
) + r"""

  <h2><span class="num">E.2</span>الخطوات بالترتيب</h2>
""" + table(
    ["#", "الخطوة", "الأمر / الملف", "علامة النجاح"],
    [
        ["1", "استنساخ المستودع", "<code class='inline'>git clone ... &amp;&amp; cd DeployX</code>", "الملفات موجودة"],
        ["2", "إنشاء bucket الحالة", "<code class='inline'>cd bootstrap &amp;&amp; terraform init &amp;&amp; terraform apply</code>", "bucket + versioning + block public"],
        ["3", "ضبط المتغيّرات", "<code class='inline'>infra/terraform.tfvars</code> (admin_cidr)", "قيم صحيحة بلا 0.0.0.0/0"],
        ["4", "بناء البنية", "<code class='inline'>cd infra &amp;&amp; terraform init &amp;&amp; terraform plan -out=tfplan &amp;&amp; terraform apply tfplan</code>", "EKS + ECR + Jenkins"],
        ["5", "ضبط kubectl", "<code class='inline'>terraform output -raw configure_kubectl | bash</code>", "nodes ظاهرة"],
        ["6", "فحص StorageClass", "<code class='inline'>kubectl get sc gp2</code>", "موجود (default)"],
        ["7", "ربط IRSA بالـ SA", "<code class='inline'>kubectl apply -f infra/manifests/jenkins-agent-irsa-rbac.yaml</code> + annotate", "الدور مربوط"],
        ["8", "namespace + RBAC", "<code class='inline'>kubectl apply -f k8s/namespace.yaml &amp;&amp; kubectl apply -f k8s/rbac.yaml</code>", "الصلاحيات موجودة"],
        ["9", "config + secret + PVC", "<code class='inline'>kubectl apply -f k8s/configmap.yaml</code> + create secret + <code class='inline'>kubectl apply -f k8s/pvc.yaml</code>", "PVC Bound"],
        ["10", "تطبيق manifests", "<code class='inline'>kubectl apply -k k8s/</code>", "Deployment موجود (قد يكون ImagePullBackOff)"],
        ["11", "إعداد Jenkins", "Plugins + Kubernetes cloud + Pipeline from SCM", "job جاهز"],
        ["12", "سر SonarQube", "<code class='inline'>kubectl -n jenkins create secret generic sonarqube-token ...</code>", "الـ scanner يتصل"],
        ["13", "أول بناء", "Build Now", "build-1 يصل ECR"],
        ["14", "تركيب المراقبة", "Helm kube-prometheus-stack + dashboard + telegram secret", "19/19 targets"],
        ["15", "التحقق النهائي", "healthz + prometheus + grafana + terraform plan", "كله 200 / No changes"],
    ],
    widths=["4%", "18%", "52%", "26%"],
    cls="compact",
) + r"""

  <div class="callout warn">
    <div class="callout-title">⚠️ أخطاء شائعة عند إعادة البناء</div>
    <div class="callout-body">
      (1) نسيان annotate الـ ServiceAccount بعد إعادة إنشاء الكلاستر → crane push يفشل.
      (2) عدم حذف agent Pod القديم → لا يحصل على متغيّرات IRSA الجديدة.
      (3) تطبيق k8s قبل وجود الـ stable tag → ImagePullBackOff (متوقع، يزول بعد أول build).
      (4) عدم انتظار الـ ALB 2–5 دقائق → 503 مؤقت.
      (5) نسيان أن <code class="inline">terraform destroy</code> لا يحذف ECR فيه صور.
    </div>
  </div>
</section>

<section class="chapter" id="app-f">
  <div class="chapter-band">
    <span class="chapter-kicker">APPENDIX F</span>
    <span class="chapter-num">F</span>
    <h1>قيود معروفة وخطوات لاحقة</h1>
    <p class="chapter-sub">ما لم يُفعَّل بعد، ولماذا، وكيف يُعالج بالترتيب الصحيح</p>
  </div>

  <p>
    كل نظام له حدود. القيمة في توثيقها صراحة، لا في الادعاء بأنها غير موجودة.
    الجدول التالي يرتّب القيود حسب الأثر، ويقترح خطوة عملية لكل منها.
  </p>

""" + table(
    ["القيد", "الأثر الحالي", "المعالجة المقترحة", "الأولوية"],
    [
        ["لا TLS على الـ ALB", "الترافيك HTTP، وبيانات الدخول غير مشفّرة على الشبكة", "شهادة ACM + listener 443 + redirect من 80", "عالية"],
        ["SQLite أحادي النسخة", "لا تحجيم أفقي؛ RWO يمنع نسختين", "RDS for PostgreSQL + تحديث settings + replica=2 مع HPA", "عالية"],
        ["Prometheus بلا مصادقة", "أي شخص لديه الرابط يرى المقاييس", "إبقاؤه cluster-internal أو proxy بمصادقة", "عالية"],
        ["Coverage غير مفعّلة", "لا قياس لتغطية الاختبارات", "<code class='inline'>coverage.py</code> + <code class='inline'>sonar.python.coverage.reportPaths</code>", "متوسطة"],
        ["Quality Gate لا يوقف البناء", "الـ scanner ينجح حتى لو الـ gate فشل", "<code class='inline'>-Dsonar.qualitygate.wait=true</code>", "متوسطة"],
        ["لا NetworkPolicies", "حركة داخلية غير مقيّدة", "default-deny + السماح للمسارات المحددة", "متوسطة"],
        ["Jenkins cluster-admin على EKS", "سطح صلاحية واسع للـ controller", "access entry مقيّد بالـ namespace بدل AmazonEKSClusterAdminPolicy", "متوسطة"],
        ["EKS public endpoint مفتوح", "الـ API server مرئي للإنترنت", "<code class='inline'>cluster_public_access_cidrs=[admin_cidr]</code>", "متوسطة"],
        ["آلية migrations في CMD", "كل بدء يفحص المخطط؛ غير مناسب لتعدد النسخ", "Job/initContainer منفصل للـ migrate", "منخفضة"],
        ["لا WAF/CloudFront", "لا حماية طبقة 7 ولا كاش", "WAF على ALB + CloudFront", "منخفضة"],
        ["Grafana/Prometheus دستور يدوي", "إعدادات المراقبة غير مُدارة بالكامل بالكود", "ArgoCD/Flux أو Helm values في Git", "منخفضة"],
    ],
    widths=["21%", "26%", "40%", "13%"],
    cls="compact",
) + r"""

  <h2><span class="num">F.1</span>الترتيب المقترح للتنفيذ</h2>
""" + diagram(r"""
Phase 1 (security baseline)
  1. ACM cert + HTTPS listener + 80->443 redirect
  2. restrict EKS public endpoint to admin CIDR
  3. keep Prometheus cluster-internal (or add auth proxy)

Phase 2 (data & scale)
  4. RDS PostgreSQL (multi-AZ), migrate data, update settings
  5. replicas=2 + PodDisruptionBudget + HPA
  6. migrations as a pre-deploy Job

Phase 3 (quality depth)
  7. coverage report -> SonarQube
  8. sonar.qualitygate.wait=true
  9. app metrics via django-prometheus + ServiceMonitor

Phase 4 (ops maturity)
 10. NetworkPolicies (default deny)
 11. GitOps for monitoring and app manifests
 12. WAF/CloudFront
""", "خارطة طريق من الـ lab إلى الإنتاج") + r"""

  <h2><span class="num">F.2</span>ما الذي لا يجب تغييره</h2>
  <ul>
    <li><b>فصل Terraform عن Kubernetes manifests:</b> هذا القرار يحمي الـ state ويمنع كوارث <code class="inline">apply</code> على workloads.</li>
    <li><b>Trivy قبل الرفع:</b> نقل الفحص بعد push يُبطل الفائدة الأمنية.</li>
    <li><b>IRSA بدل المفاتيح:</b> أي رجوع لمفاتيح static يُعد تراجعًا أمنيًا.</li>
    <li><b>immutable tags:</b> النشر بـ <code class="inline">build-N</code> هو ما يجعل rollback موثوقًا.</li>
    <li><b>عدم وضع أسرار في Git:</b> حتى لو بدت «مؤقتة».</li>
  </ul>

  <div class="callout ok">
    <div class="callout-title">✅ الخلاصة النهائية</div>
    <div class="callout-body">
      DeployX ليس «مشروع تخرج يعمل مرة واحدة»؛ هو نظام موثّق: بنية تُعاد،
      صورة تُبنى وتُفحص، نشر يُراقَب، تراجع مضمون، وأسرار محمية. القيود
      المتبقية معروفة ومُرتبة، وهذا بحد ذاته علامة نضج هندسي.
    </div>
  </div>
</section>
"""
