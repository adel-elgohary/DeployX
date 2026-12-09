from common import table, callout, diagram, code

HTML = r"""
<section class="chapter" id="ch11-runbook">
  <div class="chapter-band">
    <span class="chapter-kicker">CHAPTER 11</span>
    <span class="chapter-num">11</span>
    <h1>Runbook التشغيل اليومي</h1>
    <p class="chapter-sub">ماذا تفعل صباحًا، عند نشر، عند فشل، عند تدوير سر، وعند تنظيف البيئة</p>
  </div>

  <p>
    الـ Runbook هو الفرق بين «فريق يعرف المشروع» و«فريق يعرف ماذا يفعل في
    الساعة 2 صباحًا». كل أمر هنا مأخوذ من المشروع نفسه ومُختبر على البيئة
    الحية. لا خطوات نظرية.
  </p>

  <h2><span class="num">11.1</span>فحص الصباح (5 دقائق)</h2>
  <p>
    الهدف: تتأكد أن كل الطبقات سليمة قبل أي عمل. الترتيب من الأسفل للأعلى:
  </p>
  <div class="code"><div class="code-title"><span class="dot"></span>bash — morning health check</div><pre><code><span class="line"><span class="ln">1</span> # 1) البنية التحتية: لا drift</span><span class="line"><span class="ln">2</span> terraform -chdir=infra plan -detailed-exitcode; echo "exit=$?  # 0=no changes, 2=drift"</span><span class="line"><span class="ln">3</span> </span><span class="line"><span class="ln">4</span> # 2) الكلاستر</span><span class="line"><span class="ln">5</span> kubectl get nodes -o wide</span><span class="line"><span class="ln">6</span> kubectl -n deployx get deploy,pods,svc,pvc,ingress</span><span class="line"><span class="ln">7</span> kubectl -n monitoring get pods | head -20</span><span class="line"><span class="ln">8</span> </span><span class="line"><span class="ln">9</span> # 3) التطبيق من الخارج</span><span class="line"><span class="ln">10</span> ALB=$(kubectl -n deployx get ingress readit -o jsonpath='{.status.loadBalancer.ingress[0].hostname}')</span><span class="line"><span class="ln">11</span> curl -fsS "http://$ALB/healthz/"; echo</span><span class="line"><span class="ln">12</span> curl -fsS -o /dev/null -w 'home=%{http_code}\n' "http://$ALB/"</span><span class="line"><span class="ln">13</span> </span><span class="line"><span class="ln">14</span> # 4) المراقبة</span><span class="line"><span class="ln">15</span> curl -fsS "http://$ALB/prometheus/-/healthy"; echo</span><span class="line"><span class="ln">16</span> curl -fsS -o /dev/null -w 'grafana=%{http_code}\n' "http://$ALB/grafana/login"</span></code></pre></div>

  <h3>ما الذي يعتبر «غير طبيعي»؟</h3>
""" + table(
    ["المؤشر", "سليم", "يستدعي تحقيق"],
    [
        ["nodes", "2 Ready", "أي NotReady أو عدد أقل"],
        ["readit replicas", "1/1", "0/1 أو Restarts متزايدة"],
        ["PVC", "Bound", "Pending"],
        ["/healthz/", "200 + JSON", "أي 5xx/timeout"],
        ["Prometheus targets", "19/19", "أي target down"],
        ["Alertmanager", "Watchdog firing فقط", "KubePodNotReady / KubeContainerWaiting"],
    ],
    widths=["24%", "34%", "42%"],
) + r"""

  <h2><span class="num">11.2</span>نشر إصدار جديد</h2>
  <p>
    النشر الطبيعي <b>لا يتم يدويًا</b>؛ يتم بدفع commit إلى <code class="inline">main</code>
    ثم Build Now (أو webhook). لكن لو احتجت نشر صورة موجودة دون بناء:
  </p>
  <div class="code"><div class="code-title"><span class="dot"></span>bash — deploy a specific build</div><pre><code><span class="line"><span class="ln">1</span> REGISTRY=610699583602.dkr.ecr.us-east-1.amazonaws.com</span><span class="line"><span class="ln">2</span> REPO=devops27/reddit-clone</span><span class="line"><span class="ln">3</span> TAG=build-14</span><span class="line"><span class="ln">4</span> </span><span class="line"><span class="ln">5</span> kubectl -n deployx set image deployment/readit \</span><span class="line"><span class="ln">6</span>   django=$REGISTRY/$REPO:$TAG</span><span class="line"><span class="ln">7</span> kubectl -n deployx rollout status deployment/readit --timeout=180s</span><span class="line"><span class="ln">8</span> POD=$(kubectl -n deployx get pod -l app=readit -o jsonpath='{.items[0].metadata.name}')</span><span class="line"><span class="ln">9</span> kubectl -n deployx exec $POD -- python -c "import urllib.request;print(urllib.request.urlopen('http://127.0.0.1:8000/healthz/').read().decode())"</span></code></pre></div>

  <div class="callout tip">
    <div class="callout-title">💡 قاعدة النشر</div>
    <div class="callout-body">
      استخدم <code class="inline">build-N</code> دائمًا في النشر. لا تنشر
      <code class="inline">latest</code>؛ لأنه لا يخبرك — ولا الـ Git history —
      ما الذي يعمل فعلًا. الـ Deployment يحتفظ بالصورة الدقيقة في كل revision،
      وهذا ما يجعل <code class="inline">rollout undo</code> موثوقًا.
    </div>
  </div>

  <h2><span class="num">11.3</span>التراجع (Rollback)</h2>
""" + diagram(r"""
symptom detected
   |
   v
kubectl -n deployx rollout history deploy/readit     (see revisions)
   |
   v
kubectl -n deployx rollout undo deploy/readit          (to previous)
   |            or: --to-revision=N
   v
strategy Recreate: old pods -> 0, new RS -> 1
   |
   v
rollout status --timeout=180s
   |
   v
smoke test /healthz/ == 200  ->  incident closed
""", "مسار التراجع الكامل") + r"""
  <div class="code"><div class="code-title"><span class="dot"></span>bash — rollback</div><pre><code><span class="line"><span class="ln">1</span> kubectl -n deployx rollout history deployment/readit</span><span class="line"><span class="ln">2</span> kubectl -n deployx rollout undo deployment/readit</span><span class="line"><span class="ln">3</span> kubectl -n deployx rollout status deployment/readit</span><span class="line"><span class="ln">4</span> kubectl -n deployx get deploy readit -o jsonpath='{.spec.template.spec.containers[0].image}'; echo</span></code></pre></div>

  <h2><span class="num">11.4</span>نسخ البيانات احتياطيًا (SQLite)</h2>
  <p>
    قاعدة البيانات ملف واحد داخل الـ PVC. أفضل نسخة احتياطية متسقة تُؤخذ
    بأمر SQLite نفسه (لا <code class="inline">cp</code> أثناء الكتابة):
  </p>
  <div class="code"><div class="code-title"><span class="dot"></span>bash — consistent backup</div><pre><code><span class="line"><span class="ln">1</span> POD=$(kubectl -n deployx get pod -l app=readit -o jsonpath='{.items[0].metadata.name}')</span><span class="line"><span class="ln">2</span> kubectl -n deployx exec $POD -- sh -c 'python -c "import sqlite3;src=sqlite3.connect(\"/data/db.sqlite3\");dst=sqlite3.connect(\"/tmp/backup.sqlite3\");src.backup(dst);dst.close();src.close()"'</span><span class="line"><span class="ln">3</span> kubectl -n deployx cp $POD:/tmp/backup.sqlite3 ./db-backup-$(date +%Y%m%d-%H%M).sqlite3</span><span class="line"><span class="ln">4</span> ls -lh ./db-backup-*.sqlite3</span><span class="line"><span class="ln">5</span> kubectl -n deployx exec $POD -- rm -f /tmp/backup.sqlite3</span></code></pre></div>
  <p>
    الاستعادة: أوقف الكتابة (scale to 0 أو maintenance)، انسخ الملف إلى
    <code class="inline">/data/db.sqlite3</code>، ثم أعد التشغيل. اختبر النسخة
    على قاعدة مؤقتة قبل الاستعادة الفعلية:
    <code class="inline">sqlite3 backup.sqlite3 "PRAGMA integrity_check;"</code>.
  </p>

  <h2><span class="num">11.5</span>تدوير الأسرار (Rotation)</h2>
""" + table(
    ["السر", "من أين", "كيف تُحدّث القيمة", "الأثر"],
    [
        ["Telegram bot token", "BotFather → /revoke", "أعد إنشاء <code class='inline'>alertmanager-telegram-config</code> وطبّقه", "Alertmanager يقرأ السر عند إعادة التحميل/إعادة التشغيل فقط"],
        ["SonarQube token", "My Account → Security → Revoke", "<code class='inline'>kubectl -n jenkins create secret generic sonarqube-token ... --dry-run=client -o yaml | kubectl apply -f -</code>", "البناء القادم يستخدم التوكن الجديد"],
        ["DJANGO_SECRET_KEY", "<code class='inline'>openssl rand -base64 48</code>", "حدّث <code class='inline'>readit-secrets</code> ثم <code class='inline'>rollout restart</code>", "كل الجلسات/التوكنات الحالية تُبطل"],
        ["Jenkins admin", "Manage Jenkins → Users", "غيّر كلمة المرور من الواجهة", "الجلسات الحالية قد تحتاج إعادة دخول"],
        ["Grafana admin", "Secret <code class='inline'>grafana-admin-credentials</code>", "حدّث الـ secret ثم أعد تشغيل Grafana", "تسجيل دخول جديد"],
    ],
    widths=["19%", "20%", "39%", "22%"],
    cls="compact",
) + r"""

  <h2><span class="num">11.6</span>ماذا تفعل لو وقع الموقع؟</h2>
""" + diagram(r"""
ALB returns 5xx / timeout
   |
   +-- kubectl get pods: Running?  --no--> describe pod (Events) -> fix scheduling/image/probe
   |
   +-- Running but CrashLoop? ------> logs --previous -> app error -> rollback
   |
   +-- Running & Ready? ------------> exec /healthz/ -> 200?
   |                                     |no -> app/db issue -> logs + check /data
   |                                     |yes -> check Service endpoints -> Ingress -> ALB
   |
   +-- All green but user says slow --> Grafana: CPU throttling, memory, PVC usage
                                        -> scale/node/resize/RDS decision
""", "شجرة قرار عند تعطّل الخدمة") + r"""

  <table class="tbl">
    <colgroup><col style="width:26%"><col style="width:74%"></colgroup>
    <thead><tr><th>الخطوة</th><th>الأمر / الفحص</th></tr></thead>
    <tbody>
      <tr><td>1. هل الـ Pod حي؟</td><td><code>kubectl -n deployx get pods</code></td></tr>
      <tr><td>2. لماذا لا يبدأ؟</td><td><code>kubectl -n deployx describe pod -l app=readit</code> — اقرأ Events</td></tr>
      <tr><td>3. هل يموت بعد البدء؟</td><td><code>kubectl -n deployx logs deploy/readit --previous</code></td></tr>
      <tr><td>4. هل التطبيق يستجيب داخليًا؟</td><td><code>kubectl -n deployx exec deploy/readit -- python -c "import urllib.request;print(urllib.request.urlopen('http://127.0.0.1:8000/healthz/').status)"</code></td></tr>
      <tr><td>5. هل الـ Service يوجّه؟</td><td><code>kubectl -n deployx get endpoints readit</code></td></tr>
      <tr><td>6. هل الـ Ingress/ALB سليم؟</td><td><code>kubectl -n deployx describe ingress readit</code></td></tr>
      <tr><td>7. هل المشكلة في النشر الأخير؟</td><td><code>kubectl -n deployx rollout undo deployment/readit</code></td></tr>
    </tbody>
  </table>

  <h2><span class="num">11.7</span>إعادة تشغيل مكوّن</h2>
  <div class="code"><div class="code-title"><span class="dot"></span>bash — targeted restarts</div><pre><code><span class="line"><span class="ln">1</span> # التطبيق (rollout جديد بنفس الصورة)</span><span class="line"><span class="ln">2</span> kubectl -n deployx rollout restart deployment/readit</span><span class="line"><span class="ln">3</span> kubectl -n deployx rollout status deployment/readit</span><span class="line"><span class="ln">4</span> </span><span class="line"><span class="ln">5</span> # Grafana / Alertmanager (StatefulSet/Deployment داخل monitoring)</span><span class="line"><span class="ln">6</span> kubectl -n monitoring rollout restart deployment/monitoring-grafana</span><span class="line"><span class="ln">7</span> kubectl -n monitoring delete pod -l app.kubernetes.io/name=alertmanager</span><span class="line"><span class="ln">8</span> </span><span class="line"><span class="ln">9</span> # Jenkins agent (يُعاد إنشاؤه عند البناء القادم)</span><span class="line"><span class="ln">10</span> kubectl -n jenkins delete pod -l jenkins=slave --ignore-not-found</span></code></pre></div>

  <h2><span class="num">11.8</span>فحص الـ pipeline بعد تغيير الصلاحيات</h2>
  <p>
    أي تغيير في RBAC أو IRSA يحتاج إثباتًا، لا افتراضًا. من داخل agent Pod:
  </p>
  <div class="code"><div class="code-title"><span class="dot"></span>bash — permission proof</div><pre><code><span class="line"><span class="ln">1</span> kubectl auth can-i patch deployments -n deployx     # must be yes</span><span class="line"><span class="ln">2</span> kubectl auth can-i get pods/log -n deployx          # must be yes</span><span class="line"><span class="ln">3</span> kubectl auth can-i get secrets -n deployx           # must be no</span><span class="line"><span class="ln">4</span> kubectl auth can-i delete deployments -n deployx    # must be no</span><span class="line"><span class="ln">5</span> aws sts get-caller-identity                          # assumed-role/devops27-jenkins-agent</span><span class="line"><span class="ln">6</span> aws ecr get-login-password --region us-east-1 >/dev/null &amp;&amp; echo "ECR auth OK"</span></code></pre></div>

  <h2><span class="num">11.9</span>جدول الصيانة الدورية</h2>
""" + table(
    ["كل", "المهمة", "لماذا"],
    [
        ["يوميًا", "فحص الصباح (11.1)", "اكتشاف مبكر قبل أن يشتكي المستخدم"],
        ["أسبوعيًا", "نسخة SQLite احتياطية + اختبار استعادتها", "نسخة لم تُختبر = لا نسخة"],
        ["أسبوعيًا", "مراجعة Prometheus alerts + restarts", "أنماط متكررة تكشف مشكلة أصلية"],
        ["شهريًا", "تحديث الصور الأساسية + Trivy", "ثغرات جديدة تظهر يوميًا"],
        ["شهريًا", "تدوير الأسرار الحسّاسة", "تقليل أثر أي تسريب غير معروف"],
        ["ربع سنويًا", "terraform plan + upgrade versions", "تجنّب drift وتقادم الإصدارات"],
    ],
    widths=["16%", "40%", "44%"],
) + r"""

  <h2><span class="num">11.10</span>التنظيف الكامل (بترتيب آمن)</h2>
  <div class="code"><div class="code-title"><span class="dot"></span>bash — teardown</div><pre><code><span class="line"><span class="ln">1</span> # 1) Kubernetes أولًا (يحرّر ALB rules وPVCs)</span><span class="line"><span class="ln">2</span> kubectl delete ingress -n deployx --all</span><span class="line"><span class="ln">3</span> kubectl delete svc --all -n deployx</span><span class="line"><span class="ln">4</span> kubectl delete pvc --all -n deployx</span><span class="line"><span class="ln">5</span> kubectl delete namespace deployx</span><span class="line"><span class="ln">6</span> helm uninstall monitoring -n monitoring</span><span class="line"><span class="ln">7</span> </span><span class="line"><span class="ln">8</span> # 2) البنية التحتية</span><span class="line"><span class="ln">9</span> terraform -chdir=infra destroy</span><span class="line"><span class="ln">10</span> </span><span class="line"><span class="ln">11</span> # 3) صندوق الحالة أخيرًا (اختياري)</span><span class="line"><span class="ln">12</span> terraform -chdir=bootstrap destroy</span></code></pre></div>
  <div class="callout warn">
    <div class="callout-title">⚠️ لماذا هذا الترتيب؟</div>
    <div class="callout-body">
      لو حذفت الـ VPC قبل الـ Ingress، سيبقى الـ ALB معلّقًا ويمنع حذف الشبكة.
      ولو حذفت الـ bucket قبل <code class="inline">infra</code>، تفقد الـ state
      ولا يستطيع Terraform تتبّع الموارد. الترتيب أعلاه يمنع كلا المشكلتين.
      أيضًا ECR لا يُحذف لو فيه صور (<code class="inline">force_delete=false</code>)
      — أفرغه يدويًا أولًا.
    </div>
  </div>
</section>
"""
