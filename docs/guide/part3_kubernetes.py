from common import table, callout, diagram, code

HTML = r"""
<section class="chapter" id="ch3-k8s">
  <div class="chapter-band">
    <span class="chapter-kicker">CHAPTER 03</span>
    <span class="chapter-num">03</span>
    <h1>Kubernetes manifests</h1>
    <p class="chapter-sub">Deployment · PVC · Service · Ingress · RBAC — كيف نصف التطبيق للكلاستر</p>
  </div>

  <p>
    Kubernetes لا يعرف تطبيقك؛ هو يعرف <b>objects</b> تصف الحالة المطلوبة،
    ثم controllers تعمل باستمرار لمطابقة الواقع بالوصف. هذا هو معنى
    «declarative»: أنت تقول «أريد نسخة واحدة تعمل بصورة كذا مع مساحة كذا»،
    والكلاستر يتولّى الباقي: إعادة التشغيل، إعادة الجدولة، تحديث النسخة.
  </p>

  <h2><span class="num">3.1</span>الموارد السبعة وخريطة التطبيق</h2>
  """ + diagram(r"""
kubectl apply -k k8s/
        |
        +--> Namespace  deployx            (حدود العزل والصلاحيات)
        +--> ConfigMap  readit-config      (متغيرات غير سرية)
        +--> Secret     readit-secrets     (DJANGO_SECRET_KEY — خارج Git)
        +--> PVC        readit-data        (SQLite على EBS 1Gi)
        +--> Deployment readit             (Pod واحد + probes + security)
        +--> Service    readit             (ClusterIP :80 -> :8000)
        +--> Ingress    readit             (ALB مشترك، path /)
        +--> Role/RoleBinding deployx-deployer (لـ Jenkins agent فقط)
""", "موارد k8s وعلاقاتها") + r"""

  <h2><span class="num">3.2</span>Namespace: لماذا لازم؟</h2>
  """ + code("k8s/namespace.yaml", title="k8s/namespace.yaml") + r"""
  <p>
    الـ namespace ليس مجرد تنظيم؛ هو <b>حدّ صلاحية</b>. الـ Role/RoleBinding
    في هذا المشروع لا يمنح Jenkins صلاحية إلا داخل <code class="inline">deployx</code>.
    لو لم يكن هناك namespace، لكان الحل الوحيد منح صلاحية على مستوى الكلاستر
    (وهو ما نرفضه).
  </p>

  <h2><span class="num">3.3</span>ConfigMap: الإعدادات غير السرية</h2>
  """ + code("k8s/configmap.yaml", title="k8s/configmap.yaml") + r"""
  <ul>
    <li><b>DJANGO_DEBUG="false"</b>: تُقرأ في settings كـ boolean عبر <code class="inline">env_bool</code>.</li>
    <li><b>DJANGO_ALLOWED_HOSTS="*"</b>: لأن ALB DNS يتغيّر. هذا قيد موثّق؛ في الإنتاج يُضبط الدومين الدقيق.</li>
    <li><b>SQLITE_PATH="/data/db.sqlite3"</b>: المسار داخل الـ PVC، وليس داخل طبقة الصورة.</li>
    <li><b>DJANGO_LOG_LEVEL="INFO"</b>: مستوى السجلات.</li>
  </ul>
  <p>
    لماذا لا نضع هذه القيم في صورة Docker؟ لأن الصورة يجب أن تكون <b>قابلة
    لإعادة الاستخدام</b> بين البيئات (تطوير/اختبار/إنتاج). تغيير الإعداد لا
    يستدعي إعادة بناء الصورة، فقط تعديل ConfigMap وrestart.
  </p>

  <h2><span class="num">3.4</span>Secret: الطريقة الصحيحة</h2>
  """ + code("k8s/secret.example.yaml", title="k8s/secret.example.yaml — مثال فقط، لا سر حقيقي") + r"""
  <div class="callout danger">
    <div class="callout-title">⛔ ما لا يجب فعله</div>
    <div class="callout-body">
      لا تضع <code class="inline">stringData</code> حقيقيًا في Git، ولا تستخدم
      <code class="inline">echo -n "..." | base64</code> وتظن أن هذه حماية —
      base64 ترميز وليس تشفيرًا. السر الحقيقي يُنشأ بأمر <code class="inline">kubectl create secret</code>
      ويُدار عبر RBAC. في الإنتاج الأفضل: External Secrets Operator أو AWS Secrets Manager.
    </div>
  </div>

  <h2><span class="num">3.5</span>PVC: لماذا SQLite على EBS؟</h2>
  """ + code("k8s/pvc.yaml", title="k8s/pvc.yaml") + r"""
  <p>
    الـ Pod بلا حالة (stateless) افتراضيًا: لو أُعيد إنشاؤه، كل ما كتبه على
    الـ root filesystem يضيع. SQLite ملف؛ لذا يجب أن يكون الملف على حجم
    دائم. <code class="inline">ReadWriteOnce</code> يعني أنه يُوضَّب على node
    واحد فقط، ولهذا:
  </p>
  <ul>
    <li><b>replicas: 1</b> — لا يمكن لـ Pod على node آخر تثبيت نفس الحجم.</li>
    <li><b>strategy: Recreate</b> — يوقف القديم قبل بدء الجديد، لأن RWO لا يسمح باثنين في نفس الوقت. لو استخدمنا RollingUpdate سينتظر الجديد إلى الأبد.</li>
    <li><b>storageClassName: gp2</b> — الـ EBS CSI driver يحوّل الـ PVC إلى EBS volume فعلي.</li>
  </ul>

  <h2><span class="num">3.6</span>Deployment: أهم ملف</h2>
  """ + code("k8s/deployment.yaml", title="k8s/deployment.yaml (1–93)") + r"""

  <h3>تفكيك الحقول</h3>
  """ + table(
    ["الحقل", "القيمة", "لماذا"],
    [
        ["replicas", "1", "SQLite + RWO. التحجيم الأفقي يحتاج قاعدة مشتركة (RDS)."],
        ["revisionHistoryLimit", "5", "يسمح بـ rollback لخمس نسخ دون تراكم."],
        ["strategy.type", "Recreate", "إيقاف القديم قبل الجديد لأن الـ volume لا يُشارك."],
        ["automountServiceAccountToken", "false", "التطبيق لا يحتاج التكلم مع Kubernetes API، فلا نعطيه token."],
        ["terminationGracePeriodSeconds", "30", "مهلة لإغلاق الاتصالات بهدوء."],
        ["runAsNonRoot / runAsUser 1001", "—", "يطابق USER في الصورة."],
        ["fsGroup 1001", "—", "يجعل الـ PVC مملوكًا للمجموعة 1001."],
        ["seccompProfile RuntimeDefault", "—", "يقلل syscalls المتاحة (حماية من exploits)."],
        ["readinessProbe /healthz/", "5s/10s", "لا يرسل ترافيك قبل جاهزية التطبيق."],
        ["livenessProbe /healthz/", "20s/20s", "يعيد تشغيل Pod معلّق."],
        ["resources.requests", "100m / 192Mi", "حجز للجدولة."],
        ["resources.limits", "500m / 384Mi", "سقف يمنع استهلاك node كامل."],
        ["readOnlyRootFilesystem", "true", "يمنع الكتابة خارج /tmp و /data."],
        ["capabilities.drop ALL", "—", "إزالة كل صلاحيات Linux."],
        ["volumeMounts /tmp", "emptyDir", "Gunicorn/Python يحتاجان /tmp قابل للكتابة."],
        ["volumeMounts /data", "PVC", "قاعدة SQLite الدائمة."],
    ],
    widths=["34%", "18%", "48%"],
    cls="compact",
  ) + r"""

  <div class="callout why">
    <div class="callout-title">❓ لماذا probes على /healthz/ وليس /؟</div>
    <div class="callout-body">
      الصفحة الرئيسية تستعلم قاعدة البيانات وترندر قوالب؛ لو كانت بطيئة أو
      قاعدة البيانات مشغولة، سيفشل الـ probe ويُعاد تشغيل Pod سليم. نقطة
      <code class="inline">/healthz/</code> ترجع JSON ثابتًا دون لمس قاعدة
      البيانات، فهي تقيس «هل العملية حيّة» لا «هل البيانات سريعة».
    </div>
  </div>

  <h2><span class="num">3.7</span>Service وIngress: كيف يصل المستخدم</h2>
  """ + code("k8s/service.yaml", title="k8s/service.yaml") + r"""
  <p>
    الـ Service يعطي Pods عنوانًا ثابتًا (ClusterIP) وموازنة حمل داخلية.
    النوع <code class="inline">ClusterIP</code> مقصود: لا نريد ELB لكل تطبيق؛
    الوصول العام يأتي عبر Ingress واحد.
  </p>
  """ + code("k8s/ingress.yaml", title="k8s/ingress.yaml") + r"""
  <p>
    الـ Ingress هو مجرد وصف؛ الذي ينفّذه هو <b>AWS Load Balancer Controller</b>
    الذي يقرأ annotations وينشئ ALB وقواعد listeners/target groups. النقاط
    المهمة:
  </p>
  <ul>
    <li><b>group.name = devops27-shared-public</b>: كل Ingress بنفس الاسم يُدمج في ALB واحد. Grafana وPrometheus وReadit يشتركون في نفس العنوان العام.</li>
    <li><b>group.order = "40"</b>: الرقم الأصغر يُقيَّم أولًا. Grafana (20) وPrometheus (30) قبل مسار <code class="inline">/</code> العام (40)، وإلا ستبتلع Readit كل المسارات.</li>
    <li><b>target-type: ip</b>: ALB يرسل مباشرة إلى Pod IP (عبر VPC CNI)، لا عبر NodePort — أقل hop وأفضل أداء.</li>
    <li><b>healthcheck-path: /healthz/</b>: ALB يستخدم نفس نقطة الفحص، فلا يُرسل ترافيك إلى Pod غير جاهز.</li>
    <li><b>inbound-cidrs: 0.0.0.0/0</b>: الموقع عام بطبيعته. (في الإنتاج يُضاف WAF/CloudFront.)</li>
  </ul>

  """ + diagram(r"""
Internet
   |
   v
ALB  devops27-shared-public   (one ELB)
   |-- priority 20  /grafana     -> svc monitoring-grafana:80
   |-- priority 30  /prometheus  -> svc monitoring-kube-prometheus-prometheus:9090
   |-- priority 40  /            -> svc readit:80 -> Pod readit:8000
   |
   +-- health check: GET /healthz/ -> 200
""", "توجيه المسارات في الـ ALB المشترك") + r"""

  <h2><span class="num">3.8</span>RBAC: أقل صلاحية ممكنة</h2>
  """ + code("k8s/rbac.yaml", title="k8s/rbac.yaml") + r"""
  <p>
    هذه الـ Role مخصّصة لـ Jenkins agent، وليست للتطبيق. كل صلاحية مرتبطة
    بمرحلة في الـ pipeline:
  </p>
  """ + table(
    ["المورد", "الأفعال", "المرحلة التي تحتاجها"],
    [
        ["deployments", "get, list, watch, patch, update", "<code class='inline'>kubectl set image</code> + rollout status"],
        ["replicasets", "get, list, watch", "rollout status يتابع الـ ReplicaSets"],
        ["pods", "get, list, watch", "العثور على Pod للـ smoke test"],
        ["pods/log", "get", "تشخيص الفشل في post block"],
        ["pods/exec", "create, get", "تشغيل فحص <code class='inline'>/healthz/</code> داخل الـ Pod"],
        ["services", "get, list", "تشخيص عام"],
        ["events", "get, list, watch", "تشخيص الجدولة/الفشل"],
    ],
    widths=["22%", "40%", "38%"],
  ) + r"""
  <div class="callout ok">
    <div class="callout-title">✅ لا صلاحية على Secrets</div>
    <div class="callout-body">
      لاحظ الغياب المقصود: لا <code class="inline">secrets</code> في هذه
      الـ Role. لو اختُرق الـ agent، لا يستطيع قراءة
      <code class="inline">readit-secrets</code>. التحقق:
      <code class="inline">kubectl auth can-i get secrets -n deployx</code>
      يجب أن يرجع <b>no</b> من داخل الـ agent.
    </div>
  </div>

  <h2><span class="num">3.9</span>Kustomize: نقطة تطبيق واحدة</h2>
  """ + code("k8s/kustomization.yaml", title="k8s/kustomization.yaml") + r"""
  <p>
    <code class="inline">kubectl apply -k k8s/</code> يقرأ هذا الملف ويطبّق
    الموارد بالترتيب. لاحظ أنه <b>لا</b> يضمّن <code class="inline">secret.example.yaml</code>
    (لأنه مثال)، ولا يضمّن الـ Secret الحقيقي (يُنشأ بأمر منفصل). حقل
    <code class="inline">images</code> يجعل إعادة التطبيق تشير إلى
    <code class="inline">stable</code>، وهو تاج صالح دائمًا بعد أول بناء.
  </p>

  <h2><span class="num">3.10</span>سير النشر والتراجع</h2>
  """ + diagram(r"""
kubectl set image deployment/readit django=...:build-14
        |
        v
Deployment controller creates NEW ReplicaSet (revision N+1)
        |
        +-- strategy Recreate: scale old RS to 0 first
        |
        v
new Pod: Pending -> ContainerCreating -> Running
        |
        +-- readiness /healthz/ 200 -> Ready
        |
        v
rollout status returns; Service endpoints now include the Pod
        |
        +-- smoke test via kubectl exec
        |
        v  failure?
   rollout undo -> previous ReplicaSet -> old image
""", "دورة نشر وتراجع") + r"""

  <h2><span class="num">3.11</span>أوامر تشخيص أساسية</h2>
  <div class="code"><div class="code-title"><span class="dot"></span>bash — Kubernetes day-2</div><pre><code><span class="line"><span class="ln">1</span> kubectl -n deployx get deploy,pods,svc,pvc,ingress -o wide</span><span class="line"><span class="ln">2</span> kubectl -n deployx describe pod -l app=readit</span><span class="line"><span class="ln">3</span> kubectl -n deployx logs deploy/readit -f</span><span class="line"><span class="ln">4</span> kubectl -n deployx rollout status deploy/readit</span><span class="line"><span class="ln">5</span> kubectl -n deployx rollout undo deploy/readit</span><span class="line"><span class="ln">6</span> kubectl -n deployx exec deploy/readit -- python manage.py check --deploy</span><span class="line"><span class="ln">7</span> kubectl -n deployx exec deploy/readit -- python manage.py seed</span><span class="line"><span class="ln">8</span> kubectl auth can-i patch deployments -n deployx    # from agent: yes</span><span class="line"><span class="ln">9</span> kubectl auth can-i get secrets -n deployx          # from agent: no</span></code></pre></div>

  <div class="callout tip">
    <div class="callout-title">💡 لماذا Deployment وليس StatefulSet؟</div>
    <div class="callout-body">
      StatefulSet مناسب لقواعد البيانات الموزعة التي تحتاج هوية ثابتة لكل نسخة.
      هنا لدينا نسخة واحدة وملف SQLite؛ Deployment أبسط ويكفي. عند الانتقال
      إلى PostgreSQL ستُنشر القاعدة كـ StatefulSet/Operator، ويبقى التطبيق
      Deployment عاديًا قابلًا للتوسع.
    </div>
  </div>
</section>
"""
