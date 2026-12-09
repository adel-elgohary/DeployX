from common import table, callout, diagram, code

HTML = r"""
<section class="chapter" id="ch12-final">
  <div class="chapter-band">
    <span class="chapter-kicker">CHAPTER 12</span>
    <span class="chapter-num">12</span>
    <h1>الحالة النهائية والأدلة</h1>
    <p class="chapter-sub">ماذا يعمل الآن، بالأرقام والمخرجات الحقيقية — وchecklist يمكن التحقق منه</p>
  </div>

  <p>
    هذا الفصل ليس وصفًا للنية؛ هو <b>تسجيل للحالة كما كانت وقت التوثيق</b>.
    كل رقم هنا جاء من أمر أو استجابة فعلية، وليس من تقدير. الفرق مهم: في
    المشاريع الحقيقية «أعتقد أنه يعمل» لا قيمة له أمام
    <code class="inline">rollout status</code> و<code class="inline">curl</code>
    و<code class="inline">terraform plan</code>.
  </p>

  <h2><span class="num">12.1</span>لوحة النتائج</h2>
  <div class="kpi-grid">
    <div class="kpi"><div class="big">1/1</div><div class="lbl">Readit replicas Ready (build-14)</div></div>
    <div class="kpi"><div class="big">#14</div><div class="lbl">Jenkins build ناجح end-to-end</div></div>
    <div class="kpi"><div class="big">2</div><div class="lbl">EKS nodes Ready (t3.medium)</div></div>
    <div class="kpi"><div class="big">19/19</div><div class="lbl">Prometheus targets up</div></div>
    <div class="kpi"><div class="big">970</div><div class="lbl">ncloc في SonarQube</div></div>
    <div class="kpi"><div class="big">0</div><div class="lbl">Bugs · Vulnerabilities · drift</div></div>
  </div>

  <h2><span class="num">12.2</span>دليل Build #14 خطوة بخطوة</h2>
""" + table(
    ["المرحلة", "النتيجة الفعلية", "الدليل"],
    [
        ["Checkout", "تم سحب <code class='inline'>main</code> والتحقق من الملفات الأساسية", "console log"],
        ["Unit Tests", "كل الاختبارات نجحت", "<code class='inline'>manage.py test</code>"],
        ["SonarQube", "quality gate <b>OK</b> · 970 ncloc · 0 bugs · 0 vulnerabilities", "dashboard <code class='inline'>deployx-readit</code>"],
        ["Kaniko Build", "صورة <code class='inline'>build-14</code> مبنية كـ tar", "build log"],
        ["Trivy", "لا HIGH/CRITICAL", "scan summary"],
        ["Push", "<code class='inline'>build-14</code> + <code class='inline'>latest</code> + <code class='inline'>stable</code> في ECR", "<code class='inline'>describe-images</code>"],
        ["Deploy", "<code class='inline'>kubectl set image</code> + rollout نجح", "<code class='inline'>rollout status</code>"],
        ["Health", "<code class='inline'>GET /healthz/</code> → 200 <code class='inline'>{\"status\":\"ok\",\"app\":\"readit\"}</code>", "in-pod smoke test"],
    ],
    widths=["18%", "56%", "26%"],
    cls="compact",
) + r"""

  <h2><span class="num">12.3</span>التحقق الخارجي (Public)</h2>
  <div class="code"><div class="code-title"><span class="dot"></span>bash — evidence commands</div><pre><code><span class="line"><span class="ln">1</span> ALB=$(kubectl -n deployx get ingress readit -o jsonpath='{.status.loadBalancer.ingress[0].hostname}')</span><span class="line"><span class="ln">2</span> </span><span class="line"><span class="ln">3</span> curl -fsS "http://$ALB/healthz/"                                  # {"status":"ok","app":"readit"}</span><span class="line"><span class="ln">4</span> curl -fsS -o /dev/null -w '/ -> %{http_code}\n' "http://$ALB/"      # 200</span><span class="line"><span class="ln">5</span> curl -fsS -o /dev/null -w '/static -> %{http_code}\n' "http://$ALB/static/forum/style.css"  # 200 (WhiteNoise)</span><span class="line"><span class="ln">6</span> curl -fsS "http://$ALB/prometheus/-/healthy"                       # Prometheus is Healthy</span><span class="line"><span class="ln">7</span> curl -fsS -o /dev/null -w '/grafana -> %{http_code}\n' "http://$ALB/grafana/login"  # 200</span><span class="line"><span class="ln">8</span> </span><span class="line"><span class="ln">9</span> # ECR: latest image tag + push time</span><span class="line"><span class="ln">10</span> aws ecr describe-images --repository-name devops27/reddit-clone --region us-east-1 \</span><span class="line"><span class="ln">11</span>   --query 'sort_by(imageDetails,&amp;imagePushedAt)[-1].[imageTags,imagePushedAt]' --output json</span><span class="line"><span class="ln">12</span> </span><span class="line"><span class="ln">13</span> # ما الذي يعمل الآن بالضبط؟</span><span class="line"><span class="ln">14</span> kubectl -n deployx get deploy readit -o jsonpath='{.spec.template.spec.containers[0].image}'; echo</span><span class="line"><span class="ln">15</span> kubectl -n deployx get pods -o wide</span></code></pre></div>

  <h2><span class="num">12.4</span>مصفوفة الأدلة (Evidence Matrix)</h2>
""" + table(
    ["الادعاء", "كيف نتحقق منه", "النتيجة"],
    [
        ["التطبيق يعمل", "<code class='inline'>GET /</code> عبر ALB", "200 + محتوى Readit"],
        ["الـ probes صحيحة", "<code class='inline'>GET /healthz/</code>", "200 + JSON"],
        ["الصورة من CI", "image tag في Deployment", "<code class='inline'>build-14</code>"],
        ["الجودة مقاسة", "SonarQube project status", "OK · 0 bugs · 0 vulns"],
        ["الأمان قبل النشر", "Trivy in pipeline", "no HIGH/CRITICAL"],
        ["الصلاحيات محدودة", "<code class='inline'>kubectl auth can-i</code>", "patch yes · secrets no"],
        ["البنية بلا drift", "<code class='inline'>terraform plan</code>", "No changes"],
        ["المراقبة تجمع", "Prometheus targets", "19/19 up"],
        ["الإنذار يصل", "Alertmanager counters", "<code class='inline'>notifications_total</code> +1 · <code class='inline'>failed_total=0</code>"],
        ["البيانات تدوم", "PVC bound + post-restart data", "Bound · البيانات باقية"],
        ["الفيديو جاهز", "ملف MP4", "2:54 · 1080p · صوت عربي"],
    ],
    widths=["22%", "42%", "36%"],
    cls="compact",
) + r"""

  <h2><span class="num">12.5</span>ما الذي تغيّر عبر الرحلة؟</h2>
  <p>
    المشروع بدأ كتجربة Flask بسيطة على EC2، وانتهى بمنصة Django على EKS.
    الجدول يلخّص التحوّلات التي تستحق الذكر في العرض:
  </p>
""" + table(
    ["قبل", "بعد", "لماذا"],
    [
        ["Flask task manager", "Django Readit", "تطبيق أغنى يختبر ORM/قوالب/جلسات/اختبارات فعلية"],
        ["docker build على agent", "Kaniko بلا daemon", "أمان أعلى ولا privileged containers"],
        ["AWS keys في Jenkins", "IRSA عبر OIDC", "لا أسرار طويلة العمر"],
        ["Cluster-admin للـ agent", "Role في deployx فقط", "least privilege حقيقي"],
        ["ELB لكل خدمة", "ALB مشترك بـ IngressGroup", "تكلفة أقل وعنوان واحد"],
        ["لا مراقبة", "Prometheus/Grafana/Telegram", "اكتشاف الفشل قبل المستخدم"],
        ["لا بوابة جودة", "SonarQube + Trivy gates", "الكود لا يُنشر إلا إذا اجتاز"],
    ],
    widths=["24%", "30%", "46%"],
) + r"""

  <h2><span class="num">12.6</span>ما الذي كان صعبًا فعلًا؟</h2>
  <ul>
    <li><b>ربط IRSA:</b> التوثيق الرسمي يفترض أنك تعرف مسبقًا أن annotation الـ ServiceAccount يجب أن يطابق <code class="inline">sub</code> و<code class="inline">aud</code> بالضبط. أي حرف خطأ يجعل الـ SDK يستخدم صلاحيات الـ node بدل الدور.</li>
    <li><b>اكتشاف أن 8080/9000 محجوبان عن الـ agents:</b> المشكلة لم تظهر كخطأ شبكة صريح، بل كـ «Waiting for agent to connect». الحل كان قاعدة SG من VPC CIDR مع الحفاظ على منع <code class="inline">0.0.0.0/0</code>.</li>
    <li><b>ترتيب Ingress group:</b> بدون <code class="inline">group.order</code>، مسار <code class="inline">/</code> يبتلع <code class="inline">/grafana</code> و<code class="inline">/prometheus</code>.</li>
    <li><b>RWO + SQLite:</b> يبدو بسيطًا حتى تحاول التوسع؛ عندها يظهر <code class="inline">Multi-Attach</code>. القيد معماري لا تشغيلي.</li>
    <li><b>العربية في PDF والفيديو:</b> تشكيل الحروف واتجاه النص يحتاج معالجة صريحة (reshaper/bidi في الصور، RTL مع عزل LTR للكود في HTML).</li>
  </ul>

  <h2><span class="num">12.7</span>الحالة النهائية للريبو</h2>
""" + table(
    ["المسار", "الحالة", "ملاحظة"],
    [
        ["<code class='inline'>app/</code> · <code class='inline'>k8s/</code> · <code class='inline'>infra/</code> · <code class='inline'>bootstrap/</code> · <code class='inline'>Jenkinsfile</code>", "<span class='badge ok'>tracked</span>", "كل شيء في Git، آخر commit <code class='inline'>560fac0</code>"],
        ["<code class='inline'>README.md</code>", "<span class='badge ok'>tracked</span>", "المرجع الشامل"],
        ["<code class='inline'>k8s/monitoring/alertmanager-telegram.yaml</code>", "<span class='badge warn'>git-ignored</span>", "يحوي التوكن الحقيقي — لا يُرفع أبدًا"],
        ["<code class='inline'>demo/</code>", "<span class='badge warn'>untracked</span>", "سكربت الفيديو واللقطات — قرار الإضافة متروك لك"],
        ["<code class='inline'>docs/</code>", "<span class='badge warn'>untracked</span>", "سكربت توليد هذا الدليل"],
    ],
    widths=["42%", "20%", "38%"],
) + r"""

  <div class="callout ok">
    <div class="callout-title">✅ المعنى الحقيقي للنتيجة</div>
    <div class="callout-body">
      النجاح ليس «الموقع فتح». النجاح أن كل خطوة قابلة للتكرار: نفس الـ commit
      ينتج نفس الصورة، نفس الـ Terraform ينتج نفس البنية، نفس الـ manifests
      تنتج نفس النشر، ونفس اللوحة تخبرك بالحقيقة. هذا هو الفرق بين مشروع
      يعمل بالحظ ومشروع يعمل بالهندسة.
    </div>
  </div>
</section>
"""
