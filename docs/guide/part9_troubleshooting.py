from common import table, callout, diagram, code

HTML = r"""
<section class="chapter" id="ch9-errors">
  <div class="chapter-band">
    <span class="chapter-kicker">CHAPTER 09</span>
    <span class="chapter-num">09</span>
    <h1>سجل الأخطاء والحلول</h1>
    <p class="chapter-sub">كل مشكلة واجهناها، سببها الجذري، الحل، وكيف نتأكد أنه انتهى</p>
  </div>

  <p>
    هذا الفصل هو الأكثر فائدة عمليًا، لأن المشاريع الحقيقية لا تُقاس بعدد
    الأخطاء التي لم تحدث، بل بالطريقة التي حُلّت بها. كل بند هنا يتبع نفس
    البنية: <b>العرَض</b> (ما رأيناه) → <b>السبب الجذري</b> (لماذا) →
    <b>الإصلاح</b> (ماذا فعلنا) → <b>التحقق</b> (كيف تأكدنا).
  </p>

  <h2><span class="num">9.1</span>جدول سريع</h2>
  """ + table(
    ["العرَض", "السبب الجذري", "الإصلاح"],
    [
        ["<code class='inline'>ImagePullBackOff</code>", "لا توجد صورة `stable` بعد، أو IRSA لا يسمح بالسحب", "شغّل أول build؛ تحقّق من `aws sts get-caller-identity` في الـ agent"],
        ["<code class='inline'>Forbidden</code> في deploy", "RBAC لم يُطبَّق أو ServiceAccount خطأ", "`kubectl apply -f k8s/rbac.yaml`؛ تأكد SA `jenkins` في ns `jenkins`"],
        ["<code class='inline'>pod has unbound immediate PVCs</code>", "gp2 StorageClass أو EBS CSI غير جاهز", "`kubectl get sc gp2`؛ pods الخاص بـ ebs-csi"],
        ["<code class='inline'>Multi-Attach error</code>", "replicas &gt; 1 مع volume RWO", "أبقِ replicas=1 أو انتقل إلى RDS"],
        ["<code class='inline'>DisallowedHost</code>", "ALLOWED_HOSTS لا يضم ALB hostname", "`*` في lab أو الدومين الدقيق"],
        ["<code class='inline'>CSRF verification failed</code>", "دومين/بروتوكول مختلف", "أضف الأصل إلى CSRF_TRUSTED_ORIGINS"],
        ["ALB 502/timeout", "Pod غير جاهز أو target warming", "describe pod + انتظر 2–5 دقائق"],
        ["ALB 404 لـ `/`", "Ingress لم يُعالَج أو path خطأ", "describe ingress + logs الـ controller"],
        ["Trivy فشل", "CVE عالية/حرجة في base image", "حدّث base أو `.trivyignore` مبرَّر"],
        ["`crane push` مرفوض", "IRSA غير مربوط أو صلاحية ECR ناقصة", "أعد annotation للـ SA وتحقق من الدور"],
    ],
    widths=["24%", "38%", "38%"],
    cls="compact",
  ) + r"""

  <h2><span class="num">9.2</span>403 Forbidden في مرحلة النشر</h2>
  <p>
    <b>العرَض:</b> <code class="inline">kubectl set image</code> يفشل بـ
    <code class="inline">Error from server (Forbidden): deployments.apps "readit" is forbidden</code>.
  </p>
  <p>
    <b>السبب:</b> الـ Jenkins agent يعمل بـ ServiceAccount
    <code class="inline">jenkins</code> في namespace <code class="inline">jenkins</code>،
    ولا يوجد RoleBinding يمنحه صلاحية داخل <code class="inline">deployx</code>.
    امتلاك الـ controller لـ cluster-admin لا ينفع الـ agent.
  </p>
  <p>
    <b>الإصلاح:</b> تطبيق <code class="inline">k8s/rbac.yaml</code>، والتأكد أن
    subject فيه:
  </p>
  <div class="code"><div class="code-title"><span class="dot"></span>YAML — الجزء الحاسم في RoleBinding</div><pre><code><span class="line"><span class="ln">1</span> subjects:</span><span class="line"><span class="ln">2</span>   - kind: ServiceAccount</span><span class="line"><span class="ln">3</span>     name: jenkins</span><span class="line"><span class="ln">4</span>     namespace: jenkins</span><span class="line"><span class="ln">5</span> roleRef:</span><span class="line"><span class="ln">6</span>   kind: Role</span><span class="line"><span class="ln">7</span>   name: deployx-deployer</span></code></pre></div>
  <p>
    <b>التحقق:</b> من داخل الـ agent:
    <code class="inline">kubectl auth can-i patch deployments -n deployx</code>
    → <b>yes</b>، و<code class="inline">kubectl auth can-i get secrets -n deployx</code>
    → <b>no</b>.
  </p>

  <h2><span class="num">9.3</span>Jenkins agent لا يتصل (JNLP timeout)</h2>
  <p>
    <b>العرَض:</b> البناء يبدأ ثم يعلق في «Waiting for agent to connect»، أو
    JNLP يفشل بـ timeout.
  </p>
  <p>
    <b>السبب:</b> الـ agent Pod في EKS يحاول الاتصال بـ Jenkins controller
    على <code class="inline">10.0.101.13:8080</code>. لو Security Group لا
    يسمح بـ 8080 من VPC CIDR، الاتصال يُحجب. المشكلة ليست في Kubernetes plugin
    ولا في kubeconfig.
  </p>
  <p>
    <b>الإصلاح:</b> إضافة قاعدة ingress على SG الخاص بـ Jenkins:
    <code class="inline">8080</code> من <code class="inline">10.0.0.0/16</code>.
    وهذا مُنفَّذ في <code class="inline">jenkins.tf</code> بقاعدة منفصلة
    موصوفة «Jenkins agents from EKS pods».
  </p>
  """ + diagram(r"""
agent Pod (10.0.x.x) --TCP 8080--> Jenkins EC2 (10.0.101.13:8080)
   allow only if SG ingress includes VPC CIDR (or the pod subnet)
   allow only if Jenkins listens on 0.0.0.0 (not 127.0.0.1)

Without either: "Waiting for agent to connect" forever
""", "مسار JNLP بين الـ Pod والـ controller") + r"""

  <h2><span class="num">9.4</span>لماذا أُضيف 8080/9000 من VPC CIDR؟</h2>
  <p>
    في البداية كان المنفذان مفتوحين لـ <code class="inline">admin_cidr</code>
    فقط (IP المطوّر). هذا صحيح للأمان لكنه يمنع <b>agents</b> من الوصول، لأن
    عنوان الـ Pod داخلي. الحل ليس فتحه للعالم، بل إضافة قاعدة مصدرها
    VPC CIDR. النتيجة:
  </p>
  """ + table(
    ["المصدر", "8080", "9000", "لماذا"],
    [
        ["admin CIDRs", "مسموح", "مسموح", "وصول المتصفح من جهازك"],
        ["VPC 10.0.0.0/16", "مسموح", "مسموح", "agents + SonarQube scanner"],
        ["0.0.0.0/0", "مرفوض", "مرفوض", "قاعدة validation تمنعه"],
    ],
    widths=["28%", "22%", "22%", "28%"],
  ) + r"""

  <h2><span class="num">9.5</span>timeout في Playwright أثناء أخذ اللقطات</h2>
  <p>
    <b>العرَض:</b> <code class="inline">page.goto(url, wait_until="networkidle")</code>
    يعلق حتى المهلة، رغم أن الصفحة ظاهرة.
  </p>
  <p>
    <b>السبب:</b> <code class="inline">networkidle</code> ينتظر توقف الشبكة عن
    النشاط لفترة، لكن صفحات Grafana/Prometheus تستمر في فتح اتصالات/استعلامات
    دورية أو websockets، فلا تصل أبدًا إلى «idle».
  </p>
  <p>
    <b>الإصلاح:</b> استخدم <code class="inline">wait_until="domcontentloaded"</code>
    أو <code class="inline">load</code> ثم <code class="inline">wait_for_timeout</code>
    قصير، أو انتظر selector محددًا: <code class="inline">page.wait_for_selector(...)</code>.
  </p>
  <div class="code"><div class="code-title"><span class="dot"></span>python — نمط لقطة موثوق</div><pre><code><span class="line"><span class="ln">1</span> page.goto(url, wait_until="domcontentloaded", timeout=60000)</span><span class="line"><span class="ln">2</span> page.wait_for_selector("text=Readit", timeout=30000)</span><span class="line"><span class="ln">3</span> page.wait_for_timeout(1500)          # let charts settle</span><span class="line"><span class="ln">4</span> page.screenshot(path=out, full_page=False)</span></code></pre></div>

  <h2><span class="num">9.6</span>Trivy يفشل البناء بسبب CVE في Alpine</h2>
  <p>
    <b>العرَض:</b> البناء كان ينجح سابقًا ثم بدأ يفشل عند Trivy بدون تغيير
    الكود.
  </p>
  <p>
    <b>السبب:</b> قاعدة بيانات الثغرات تتحدّث يوميًا. ثغرة جديدة في حزمة
    أساسية (musl/openssl) تظهر HIGH، فيفشل <code class="inline">--exit-code 1</code>.
  </p>
  <p>
    <b>الإصلاح:</b> <code class="inline">apk upgrade --no-cache</code> في
    Dockerfile يحدّث الحزم وقت البناء. لو الثغرة لا تزال بدون إصلاح، يُضاف
    استثناء مبرَّر في <code class="inline">.trivyignore</code> مع تاريخ وسبب
    (وليس تعطيل الفحص).
  </p>

  <h2><span class="num">9.7</span>DisallowedHost بعد إنشاء ALB جديد</h2>
  <p>
    <b>العرَض:</b> الموقع يعطي 400 مع
    <code class="inline">Invalid HTTP_HOST header</code>.
  </p>
  <p>
    <b>السبب:</b> ALB DNS الجديد غير موجود في
    <code class="inline">DJANGO_ALLOWED_HOSTS</code> (وهو ثابت في ConfigMap).
  </p>
  <p>
    <b>الإصلاح في الـ lab:</b> القيمة <code class="inline">"*"</code>.
    <b>في الإنتاج:</b> ضع الدومين الدقيق في ConfigMap، وفعّل TLS، وأضف الأصل
    إلى <code class="inline">CSRF_TRUSTED_ORIGINS</code>.
  </p>

  <h2><span class="num">9.8</span>Multi-Attach: أكبر فخ في SQLite</h2>
  <p>
    <b>العرَض:</b> بعد رفع replicas إلى 2:
    <code class="inline">Multi-Attach error for volume "pvc-..." Volume is already exclusively attached to one node</code>.
  </p>
  <p>
    <b>السبب:</b> EBS volume من نوع RWO يُثبَّت على node واحد؛ Pod على node
    آخر لا يستطيع استخدامه.
  </p>
  <p>
    <b>الإصلاح:</b> replicas=1 وstrategy=Recreate. <b>الحل الدائم:</b>
    PostgreSQL/RDS، ثم يمكن التوسع أفقيًا.
  </p>

  <h2><span class="num">9.9</span>SonarQube: التوكن لا يعمل</h2>
  <p>
    <b>العرَض:</b> <code class="inline">sonar-scanner</code> يرجع 401.
  </p>
  <p>
    <b>الأسباب المحتملة:</b>
  </p>
  <ul>
    <li>الـ Secret في namespace مختلف عن الـ Pod (يجب أن يكون في <code class="inline">jenkins</code>).</li>
    <li>التوكن أُلغي من واجهة SonarQube.</li>
    <li>الـ scanner يتصل بـ <code class="inline">localhost</code> بدل IP الخاص.</li>
    <li>قاعدة SG لا تسمح بـ 9000 من VPC CIDR.</li>
  </ul>

  <h2><span class="num">9.10</span>مبدأ التشخيص: من الداخل إلى الخارج</h2>
  """ + diagram(r"""
1. Is the object correct?
   kubectl -n deployx get deploy readit -o yaml
        |
2. Did the controller act?
   kubectl -n deployx describe deploy/readit   (Events!)
        |
3. Is the Pod healthy?
   kubectl -n deployx describe pod ...          (Events, probes)
        |
4. Does the app respond inside?
   kubectl exec ... -- python -c "urlopen('/healthz/')"
        |
5. Does the Service route?
   kubectl -n deployx get endpoints readit
        |
6. Does the Ingress/ALB route?
   kubectl -n deployx describe ingress readit
        |
7. Does the registry/auth work?
   aws sts get-caller-identity; crane digest ...
        |
8. Does the pipeline see the truth?
   Jenkins console + post-failure diagnostics
""", "ترتيب التحقيق الذي يوفّر الوقت") + r"""

  <div class="callout tip">
    <div class="callout-title">💡 قاعدة: Events قبل Logs</div>
    <div class="callout-body">
      كثير من المشاكل (ImagePullBackOff، فشل الجدولة، PVC غير مربوط، probe
      يفشل) لا تظهر في logs التطبيق أصلًا لأن الحاوية لم تبدأ. ابدأ بـ
      <code class="inline">kubectl describe</code> واقرأ قسم Events، ثم انتقل
      إلى logs.
    </div>
  </div>
</section>
"""
