from common import table, callout, diagram, code

HTML = r"""
<section class="chapter" id="ch7-monitoring">
  <div class="chapter-band">
    <span class="chapter-kicker">CHAPTER 07</span>
    <span class="chapter-num">07</span>
    <h1>Prometheus · Grafana · Telegram</h1>
    <p class="chapter-sub">قِس ما تعمل به: مقاييس حقيقية، لوحة واحدة، وإنذار يصل حيث تكون</p>
  </div>

  <p>
    بعد النشر، السؤال يتغير من «هل نجح البناء؟» إلى «هل النظام سليم الآن؟».
    المراقبة تجيب بثلاث طبقات: <b>جمع</b> المقاييس (Prometheus)،
    <b>عرضها</b> (Grafana)، و<b>التنبيه</b> عند تجاوز حدود (Alertmanager →
    Telegram). كلها مثبّتة عبر <code class="inline">kube-prometheus-stack</code>
    في namespace <code class="inline">monitoring</code>، بمخازن gp2 دائمة.
  </p>

  <h2><span class="num">7.1</span>المكوّنات</h2>
  """ + diagram(r"""
+-------------------- namespace: monitoring --------------------+
| Prometheus        scrapes + stores time series                |
|   |-- node-exporter    (host metrics)                          |
|   |-- kube-state-metrics (object state: replicas, phases)      |
|   |-- kubelet/cAdvisor (container CPU/memory/network)          |
|   |-- kube-apiserver, etcd, scheduler, controller-manager      |
|   |-- Alertmanager     (routing + dedup + silence)             |
|   |-- Grafana          (dashboards, queries Prometheus)        |
+---------------------------------------------------------------+
        |  Ingress: /prometheus (30), /grafana (20)
        v
   shared ALB -> public
        |
        +--> Telegram bot (warning/critical, send_resolved)
""", "بنية المراقبة") + r"""

  <h2><span class="num">7.2</span>19/19 targets: ماذا يعني؟</h2>
  <p>
    Prometheus يكتشف أهدافًا (targets) عبر ServiceMonitors/PodMonitors
    ويطلب <code class="inline">/metrics</code> من كل منها كل دورة scrape.
    «19/19 up» يعني أن كل الأهداف المعرّفة ترد بنجاح؛ لو سقط أحدها يصبح
    down ويظهر في الـ Targets page. القواعد: <b>134 alert</b> و<b>86 recording</b>
    و<b>0 evaluation errors</b>.
  </p>
  """ + table(
    ["المصدر", "يقدّم", "مثال استخدام"],
    [
        ["kube-state-metrics", "حالة الكائنات: replicas، pod phase، restarts", "Readit replicas ready / desired"],
        ["cAdvisor (kubelet)", "استهلاك الحاويات: CPU، memory، network، throttling", "Django CPU + memory + RX/TX"],
        ["node-exporter", "مقاييس العقدة: CPU، RAM، disk، network", "health node"],
        ["kubelet", "صحة الـ kubelet والـ volumes", "PVC usage"],
        ["Prometheus نفسه", "أداء الاستعلامات والتنبيهات", "alertmanager_notifications_total"],
    ],
    widths=["24%", "44%", "32%"],
  ) + r"""

  <h2><span class="num">7.3</span>لوحة Readit Monitoring (Django)</h2>
  <p>
    اللوحة (uid <code class="inline">webapp-monitoring</code>) مكتوبة كـ JSON
    وتُسلَّم كـ ConfigMap بوسم <code class="inline">grafana_dashboard=1</code>،
    فيلتقطها sidecar الخاص بـ Grafana تلقائيًا. تحتوي 13 panel:
  </p>
  """ + table(
    ["#", "Panel", "النوع", "ما تقرأه"],
    [
        ["1", "Replicas Ready", "stat", "kube_deployment_status_replicas_ready"],
        ["2", "Container Restarts", "stat", "kube_pod_container_status_restarts_total"],
        ["3", "SQLite Volume Used", "stat", "kubelet_volume_stats_used_bytes / capacity"],
        ["4", "Pod Ready", "stat", "kube_pod_status_ready"],
        ["5", "Desired Replicas", "stat", "kube_deployment_spec_replicas"],
        ["6", "Pod CPU (mCPU)", "stat", "rate(container_cpu_usage_seconds_total[5m])"],
        ["7", "Readit CPU Usage", "timeseries", "نفس المقياس كسلسلة زمنية"],
        ["8", "Readit Memory Usage", "timeseries", "container_memory_working_set_bytes"],
        ["9", "Readit Network Traffic", "timeseries", "container_network_receive/transmit_bytes_total"],
        ["10", "Readit Pod Phase", "timeseries", "kube_pod_status_phase"],
        ["11", "CPU Throttling", "timeseries", "container_cpu_cfs_throttled_seconds_total"],
        ["12", "SQLite Volume Usage", "timeseries", "kubelet_volume_stats_used_bytes"],
        ["13", "Notes", "text", "شرح ما تعرضه اللوحة"],
    ],
    widths=["6%", "28%", "14%", "52%"],
    cls="compact",
  ) + r"""
  <p>
    كل الاستعلامات مقيّدة بـ <code class="inline">namespace="deployx"</code>
    و<code class="inline">container="django"</code> حيث ينطبق، فلا تختلط
    مقاييس المراقبة بتطبيقنا.
  </p>

  <h3>أمثلة PromQL مع الشرح</h3>
  <div class="code"><div class="code-title"><span class="dot"></span>PromQL — استعلامات اللوحة</div><pre><code><span class="line"><span class="ln">1</span> # نسخ جاهزة من Deployment</span><span class="line"><span class="ln">2</span> kube_deployment_status_replicas_ready{namespace="deployx",deployment="readit"}</span><span class="line"><span class="ln">3</span> </span><span class="line"><span class="ln">4</span> # إجمالي إعادة تشغيل الحاويات</span><span class="line"><span class="ln">5</span> sum(kube_pod_container_status_restarts_total{namespace="deployx"})</span><span class="line"><span class="ln">6</span> </span><span class="line"><span class="ln">7</span> # استخدام CPU بالملي-كور خلال 5 دقائق</span><span class="line"><span class="ln">8</span> sum(rate(container_cpu_usage_seconds_total{namespace="deployx",container="django"}[5m])) * 1000</span><span class="line"><span class="ln">9</span> </span><span class="line"><span class="ln">10</span> # الذاكرة العاملة (MiB)</span><span class="line"><span class="ln">11</span> sum(container_memory_working_set_bytes{namespace="deployx",container="django"}) / 1024 / 1024</span><span class="line"><span class="ln">12</span> </span><span class="line"><span class="ln">13</span> # نسبة استخدام volume الـ SQLite</span><span class="line"><span class="ln">14</span> kubelet_volume_stats_used_bytes{namespace="deployx",persistentvolumeclaim="readit-data"}</span><span class="line"><span class="ln">15</span>   / kubelet_volume_stats_capacity_bytes{namespace="deployx",persistentvolumeclaim="readit-data"} * 100</span><span class="line"><span class="ln">16</span> </span><span class="line"><span class="ln">17</span> # معدل الإرسال عبر الشبكة (bytes/s)</span><span class="line"><span class="ln">18</span> sum(rate(container_network_transmit_bytes_total{namespace="deployx"}[5m]))</span></code></pre></div>
  <p>
    <b>rate()</b> يحوّل عدادًا تراكميًا (counter) إلى معدل تغيّر لكل ثانية.
    <b>sum()</b> يجمع عبر النسخ/الحاويات. <b>[5m]</b> نافذة زمنية. بدون
    <code class="inline">rate</code> سترى رقمًا يتزايد للأبد ولا معنى له.
  </p>

  <h2><span class="num">7.4</span>Alertmanager: كيف يُوجَّه الإنذار؟</h2>
  """ + code("k8s/monitoring/alertmanager-telegram.example.yaml", title="alertmanager-telegram.example.yaml (قوالب فقط، التوكن مستبدل)") + r"""
  <p>
    اقرأ الملف كشجرة قرار:
  </p>
  <ul>
    <li><b>route.receiver = "null"</b>: الافتراضي صامت — لا نريد كل شيء على Telegram.</li>
    <li><b>route.routes[0]</b>: <code class="inline">alertname="Watchdog"</code> → null. هذا إنذار يعمل دائمًا للتأكد أن المنظومة حيّة، وإرساله إلى Telegram سيكون ضجيجًا.</li>
    <li><b>route.routes[1]</b>: <code class="inline">severity=~"critical|warning"</code> → telegram. هذا هو المسار المهم.</li>
    <li><b>group_by: namespace</b>: تجميع الإنذارات المتعلقة بنفس namespace في رسالة واحدة.</li>
    <li><b>group_wait 30s / group_interval 5m / repeat_interval 12h</b>: انتظار قصير للتجميع، ثم تحديث كل 5 دقائق، وتذكير كل 12 ساعة لو ما زال firing.</li>
    <li><b>inhibit_rules</b>: إنذار critical يمنع warning/info لنفس alertname وnamespace — لا تريد رسالتين عن نفس المشكلة.</li>
    <li><b>send_resolved: true</b>: رسالة ثانية عند الحل، مهمة لمعرفة أن المشكلة انتهت.</li>
    <li><b>parse_mode: HTML</b>: يسمح بتنسيق الرسالة.</li>
  </ul>

  <div class="callout danger">
    <div class="callout-title">⛔ أين التوكن الحقيقي؟</div>
    <div class="callout-body">
      في ملف <code class="inline">k8s/monitoring/alertmanager-telegram.yaml</code>
      وهو <b>git-ignored</b> (سطر 58 من .gitignore). الملف في المستودع
      يحمل <code class="inline">__BOT_TOKEN__</code> فقط. لو ظهر توكن حقيقي في
      محادثة أو log، <b>دوّره فورًا</b> عبر BotFather.
    </div>
  </div>

  <h2><span class="num">7.5</span>اختبار الإرسال end-to-end</h2>
  <p>
    اختبار «هل الإعداد صحيح؟» لا يكون بقراءة YAML، بل بحقن إنذار حقيقي في
    Alertmanager API ومراقبة العدّادات:
  </p>
  <div class="code"><div class="code-title"><span class="dot"></span>bash — حقن إنذار تجريبي</div><pre><code><span class="line"><span class="ln">1</span> # 1) اعرف الخدمة</span><span class="line"><span class="ln">2</span> kubectl -n monitoring get svc | grep alertmanager</span><span class="line"><span class="ln">3</span> </span><span class="line"><span class="ln">4</span> # 2) احقن إنذارًا تجريبيًا عبر Alertmanager API</span><span class="line"><span class="ln">5</span> kubectl -n monitoring port-forward svc/alertmanager-operated 9093:9093 &amp;</span><span class="line"><span class="ln">6</span> curl -s -X POST localhost:9093/api/v1/alerts -H 'Content-Type: application/json' -d '[{"labels":{"alertname":"DeployXTelegramTest","severity":"warning","namespace":"deployx"},"annotations":{"summary":"DeployX test alert"}}]'</span><span class="line"><span class="ln">7</span> # 3) اقرأ العدّادات قبل/بعد</span><span class="line"><span class="ln">8</span> kubectl -n monitoring exec alertmanager-monitoring-kube-prometheus-alertmanager-0 \</span><span class="line"><span class="ln">9</span>   -c alertmanager -- wget -qO- localhost:9093/metrics \</span><span class="line"><span class="ln">10</span>   | grep alertmanager_notifications_total</span></code></pre></div>
  <p>
    النتيجة الفعلية: <code class="inline">notifications_total</code> زاد من 2 إلى 3،
    و<code class="inline">failed_total=0</code>، ثم حُلّ الإنذار ووصلت رسالة
    <b>RESOLVED</b>. هذا دليل أن السلسلة كاملة تعمل: Prometheus → Alertmanager →
    Telegram bot → chat.
  </p>

  <h2><span class="num">7.6</span>ماذا نراقب ولماذا؟</h2>
  """ + table(
    ["ما نراقبه", "الإنذار النموذجي", "ماذا يعني للمشروع"],
    [
        ["Pod not ready", "KubePodNotReady", "النشر فشل أو التطبيق لا يستجيب."],
        ["Restarts متزايدة", "KubeContainerWaiting / restart rate", "liveness يفشل أو OOM."],
        ["CPU throttling", "CPUThrottlingHigh", "limits منخفضة أو استعلام بطيء."],
        ["Volume usage", "KubePersistentVolumeFillingUp", "SQLite تقترب من الامتلاء."],
        ["Disk pressure", "NodeFilesystemAlmostOutOfSpace", "نودز تحتاج تنظيف."],
        ["Targets down", "TargetDown", "مكوّن مراقبة نفسه تعطّل."],
    ],
    widths=["24%", "34%", "42%"],
  ) + r"""

  <h2><span class="num">7.7</span>الوصول</h2>
  <p>
    نفس عنوان ALB المشترك:
  </p>
  <div class="code"><div class="code-title"><span class="dot"></span>bash — التحقق</div><pre><code><span class="line"><span class="ln">1</span> ALB=$(kubectl -n deployx get ingress readit -o jsonpath='{.status.loadBalancer.ingress[0].hostname}')</span><span class="line"><span class="ln">2</span> curl -fsS "http://$ALB/healthz/"</span><span class="line"><span class="ln">3</span> curl -fsS "http://$ALB/prometheus/-/healthy"</span><span class="line"><span class="ln">4</span> curl -fsS -o /dev/null -w '%{http_code}\n' "http://$ALB/grafana/login"</span></code></pre></div>

  <div class="callout warn">
    <div class="callout-title">⚠️ قيود معروفة</div>
    <div class="callout-body">
      Prometheus مكشوف عبر ALB بلا مصادقة (قيد lab موثّق). Grafana له login.
      لا توجد بعد مقاييس HTTP على مستوى التطبيق (request rate/latency/status)
      لأن الصورة لا تصدّر <code class="inline">/metrics</code>؛ الحل المقترح:
      <code class="inline">django-prometheus</code> + ServiceMonitor.
    </div>
  </div>
</section>
"""
