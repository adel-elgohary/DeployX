from common import table, callout, diagram, code, h2, h3

HTML = r"""
<section class="chapter" id="ch5-jenkins">
  <div class="chapter-band">
    <span class="chapter-kicker">CHAPTER 05</span>
    <span class="chapter-num">05</span>
    <h1>Jenkins CI/CD: من commit إلى Pod</h1>
    <p class="chapter-sub">ثماني مراحل: اختبار، جودة، بناء، فحص أمني، رفع، نشر، تحقّق — مع الحماية</p>
  </div>

  <p>
    الـ pipeline هو العمود الفقري للمشروع. ليس مجرد «أوامر متتالية»؛ كل مرحلة
    لها <b>بوابة</b>: الاختبارات تمنع كودًا مكسورًا، SonarQube يمنع دينًا تقنيًا
    جديدًا، Trivy يمنع CVE حرجة، والـ smoke test يمنع نشرًا لا يستجيب. سنقرأ
    الـ Jenkinsfile كاملًا ثم نفصّل كل مرحلة.
  </p>

  <h2><span class="num">5.1</span>المعمارية: controller على EC2، agent على EKS</h2>
  """ + diagram(r"""
+--------------------- EC2 (Jenkins controller) ---------------------+
|  Jenkins 2.5xx + Java 21 + SonarQube container (:9000)             |
|  - schedules builds, stores credentials, serves UI (:8080)         |
+------------------------------+-------------------------------------+
                               | Kubernetes plugin
                               | creates agent Pod in namespace jenkins
                               v
+----------------------- EKS node (agent Pod) -----------------------+
|  jnlp        : connects to controller                              |
|  python      : unit tests                                          |
|  sonar       : sonar-scanner                                       |
|  awscli      : ECR auth via IRSA                                   |
|  kaniko      : build image (no daemon)                             |
|  trivy       : vuln scan on tar                                    |
|  crane       : push + tag                                          |
|  kubectl     : set image + rollout + smoke                         |
+--------------------------------------------------------------------+
""", "أين يعمل كل جزء") + r"""
  <p>
    لماذا هذا الفصل؟ لأن بناء الصور وscans تحتاج CPU/RAM؛ تشغيلها على
    controller صغير سيقتله. الـ Pod يُنشأ عند الحاجة ويُحذف بعدها، فتكلفة
    الخمول صفر.
  </p>

  <h2><span class="num">5.2</span>تعريف الـ agent</h2>
  """ + code("Jenkinsfile", ranges=[(1, 91)], title="Jenkinsfile — agent pod + environment") + r"""
  <p>
    كل container يعمل أمر <code class="inline">cat</code> مع <code class="inline">tty: true</code>
    ليبقى حيًّا (نمط sidecar). الـ pipeline يستدعي <code class="inline">container('name') { ... }</code>
    وينفّذ الأوامر داخله. لاحظ:
  </p>
  <ul>
    <li><b>volumes: docker-config emptyDir</b>: مجلد مشترك بين awscli وkaniko وcrane، يمرّر مصادقة ECR دون كتابة على disk دائم.</li>
    <li><b>sonar container</b>: يقرأ <code class="inline">SONAR_TOKEN</code> من Kubernetes Secret <code class="inline">sonarqube-token</code> عبر <code class="inline">secretKeyRef</code>. لا token في الـ Jenkinsfile.</li>
    <li><b>options</b>: timeout 30 دقيقة (يمنع تعليق)، timestamps (كل سطر بتاريخه)، احتفاظ بآخر 20 build.</li>
    <li><b>environment</b>: الصور والـ tags. <code class="inline">IMAGE_TAG = "build-${env.BUILD_NUMBER}"</code> يجعل كل بناء فريدًا وقابلًا للتراجع.</li>
  </ul>

  <h2><span class="num">5.3</span>Checkout</h2>
  """ + code("Jenkinsfile", ranges=[(93, 107)], title="Jenkinsfile — Checkout") + r"""
  <p>
    <code class="inline">checkout scm</code> يسحب الفرع المرتبط بالـ job. ثم
    فحص سريع لوجود الملفات الأساسية. لماذا؟ لأن فشلًا مبكرًا برسالة واضحة
    («ملف Dockerfile غير موجود») أفضل من فشل غامض داخل Kaniko بعد دقائق.
    <code class="inline">set -eu</code> يجعل أي أمر فاشل يوقف السكربت فورًا.
  </p>

  <h2><span class="num">5.4</span>Unit Tests</h2>
  """ + code("Jenkinsfile", ranges=[(109, 121)], title="Jenkinsfile — Unit Tests") + r"""
  <p>
    الاختبارات تعمل في container <code class="inline">python:3.12-slim</code>،
    وتثبّت نفس requirements. لا تحتاج قاعدة بيانات خارجية: Django ينشئ
    قاعدة مؤقتة. لو فشل أي اختبار، تتوقف كل المراحل التالية — لا صورة
    مبنية من كود مكسور.
  </p>

  <h2><span class="num">5.5</span>SonarQube Analysis</h2>
  """ + code("Jenkinsfile", ranges=[(123, 137)], title="Jenkinsfile — SonarQube") + r"""
  <p>
    الـ scanner يقرأ <code class="inline">app/sonar-project.properties</code>
    ويرسل النتائج إلى <code class="inline">http://10.0.101.13:9000</code>
    (IP خاص داخل VPC). لم نستخدم Jenkins plugin لأن:
  </p>
  <ul>
    <li>الـ plugin يعتمد على إصدار Jenkins وقد يتوقف عن الصيانة.</li>
    <li>الـ container يعطي إصدار scanner محدّد وثابت في كل بناء.</li>
    <li>الـ token يُدار كـ Kubernetes Secret لا كـ Jenkins credential.</li>
  </ul>

  <h2><span class="num">5.6</span>ECR Authentication</h2>
  """ + code("Jenkinsfile", ranges=[(139, 158)], title="Jenkinsfile — ECR auth") + r"""
  <p>
    هذا أكثر جزء حساس أمنيًا، ولاحظ التفاصيل:
  </p>
  <ul>
    <li><b>set +x</b>: يمنع Jenkins من طباعة الأوامر في السجل بعد هذه النقطة (لئلا يظهر التوكن).</li>
    <li><b>umask 077 + chmod 600</b>: ملف <code class="inline">config.json</code> لا يقرأه إلا المالك.</li>
    <li><b>aws sts get-caller-identity</b>: تأكيد أن IRSA يعمل ويعرض الـ assumed role — دليل تشخيصي مهم.</li>
    <li><b>base64</b>: صيغة Docker auth هي <code class="inline">base64("AWS:&lt;token&gt;")</code>.</li>
    <li><b>unset TOKEN AUTH</b>: حذف المتغيرات من البيئة بعد الكتابة.</li>
  </ul>
  <div class="callout note">
    <div class="callout-title">ℹ️ لماذا لا نستخدم <code class="inline">aws ecr get-login-password | docker login</code>؟</div>
    <div class="callout-body">
      لأنه لا يوجد Docker daemon في الـ Pod. Kaniko وcrane يقرآن ملف
      <code class="inline">config.json</code> مباشرة، لذا نكتبه في الـ emptyDir
      المشترك.
    </div>
  </div>

  <h2><span class="num">5.7</span>Build (Kaniko)</h2>
  """ + code("Jenkinsfile", ranges=[(160, 176)], title="Jenkinsfile — Kaniko build") + r"""
  <p>
    <code class="inline">--no-push --tarPath readit.tar</code> يعني: ابنِ الصورة
    واحفظها كـ tar، دون رفع. لماذا؟ لأننا نريد فحصها بـ Trivy <b>قبل</b>
    الرفع. لو رفعناها أولًا ثم فشل الفحص، ستكون صورة خطرة موجودة في ECR ويمكن
    سحبها. هذا هو معنى «بوابة قبل الرفع».
  </p>

  <h2><span class="num">5.8</span>Trivy Security Scan</h2>
  """ + code("Jenkinsfile", ranges=[(178, 193)], title="Jenkinsfile — Trivy") + r"""
  <p>
    <code class="inline">--severity HIGH,CRITICAL --exit-code 1</code>: أي ثغرة
    عالية أو حرجة = فشل البناء. <code class="inline">--input</code> يقرأ من
    الـ tar مباشرة (لا يحتاج سحب من registry). <code class="inline">--scanners vuln</code>
    يركّز على ثغرات الحزم؛ يمكن إضافة <code class="inline">secret</code> و
    <code class="inline">misconfig</code> لفحص أوسع.
  </p>

  <h2><span class="num">5.9</span>Push إلى ECR</h2>
  """ + code("Jenkinsfile", ranges=[(195, 208)], title="Jenkinsfile — crane push + tags") + r"""
  <p>
    ثلاثة tags لكل صورة:
  </p>
  """ + table(
    ["Tag", "الغرض", "مثال"],
    [
        ["build-N", "ثابت وفريد — يُستخدم في النشر والتتبع", "build-14"],
        ["latest", "آخر صورة ناجحة (اختصار)", "latest"],
        ["stable", "يُشار إليه في k8s/deployment.yaml عند إعادة تطبيق الـ manifests", "stable"],
    ],
    widths=["20%", "48%", "32%"],
  ) + r"""
  <p>
    النشر يستخدم <code class="inline">build-N</code> لا <code class="inline">latest</code>،
    لأن <code class="inline">latest</code> متغيّر ولا يخبرك بالضبط ما يعمل.
    الـ Deployment بعد النشر يحمل الصورة المثبّتة في revision.
  </p>

  <h2><span class="num">5.10</span>Deploy إلى EKS</h2>
  """ + code("Jenkinsfile", ranges=[(210, 230)], title="Jenkinsfile — deploy") + r"""
  <p>
    <code class="inline">kubectl set image</code> يعدّل الـ Deployment، فيُنشئ
    controller نسخة جديدة (Recreate) ويوقف القديمة. <code class="inline">rollout status --timeout=180s</code>
    ينتظر حتى تصبح النسخة الجديدة Ready، أو يفشل البناء لو تجاوزت المهلة —
    فلا «نجاح كاذب». تعليق الكود يشرح لماذا لا يوجد
    <code class="inline">when { branch 'main' }</code>: الـ job مربوط أصلًا
    بفرع main، و<code class="inline">BRANCH_NAME</code> غير مضبوط في
    Pipeline-from-SCM، فكان الشرط سيتخطى المرحلة دائمًا.
  </p>

  <h2><span class="num">5.11</span>Health Verification</h2>
  """ + code("Jenkinsfile", ranges=[(232, 246)], title="Jenkinsfile — smoke test") + r"""
  <p>
    هذا الاختبار يعمل <b>داخل</b> الـ Pod بعد النشر:
  </p>
  <ul>
    <li>يجد اسم الـ Pod عبر <code class="inline">jsonpath</code>.</li>
    <li><code class="inline">kubectl exec</code> يشغّل Python صغيرًا يطلب <code class="inline">http://127.0.0.1:8000/healthz/</code>.</li>
    <li>يفشل إذا لم يكن status=200.</li>
  </ul>
  <p>
    لماذا لا نستخدم <code class="inline">curl</code> على ALB خارجي؟ لأن ALB قد
    يستغرق دقائق ليسجّل target جديدًا، ولسنا نريد أن يفشل البناء بسبب تأخر
    AWS. الفحص الداخلي يثبت أن التطبيق نفسه يعمل؛ اختبار الـ ALB يتم بعده يدويًا
    أو من مراقبة.
  </p>

  <h2><span class="num">5.12</span>post.failure: تشخيص تلقائي</h2>
  """ + code("Jenkinsfile", ranges=[(249, 259)], title="Jenkinsfile — post block") + r"""
  <p>
    عند الفشل، يطبع الـ pipeline حالة الـ pods ووصف الـ deployment. هذا يوفّر
    دقائق من التحقيق اليدوي: بدل أن تفتح terminal، تجد الحالة في سجل البناء.
    <code class="inline">|| true</code> يمنع فشل الـ cleanup من إخفاء الخطأ الأصلي.
  </p>

  <h2><span class="num">5.13</span>خط الأمان: أين تُمنع الأخطاء؟</h2>
  """ + diagram(r"""
commit
  |
  +-- tests fail?............ STOP (no image)
  |
  +-- SonarQube gate?........ STOP (quality debt)
  |
  +-- Kaniko build fail?..... STOP (no tar)
  |
  +-- Trivy HIGH/CRITICAL?... STOP (not pushed to ECR)
  |
  +-- push fails?............ STOP (no new image)
  |
  +-- rollout timeout?....... STOP + post diagnostics
  |
  +-- smoke test != 200?..... STOP (deployment marked failed)
  |
  v
SUCCESS -> immutable build-N artifact
""", "بوابات الجودة والأمان في التسلسل") + r"""

  <h2><span class="num">5.14</span>التحقق اليدوي بعد البناء</h2>
  <div class="code"><div class="code-title"><span class="dot"></span>bash — تتبّع build ناجح</div><pre><code><span class="line"><span class="ln">1</span> aws ecr describe-images --repository-name devops27/reddit-clone \</span><span class="line"><span class="ln">2</span>   --query 'sort_by(imageDetails,&amp;imagePushedAt)[-1].[imageTags,imagePushedAt]'</span><span class="line"><span class="ln">3</span> kubectl -n deployx get deploy readit -o jsonpath='{.spec.template.spec.containers[0].image}'</span><span class="line"><span class="ln">4</span> kubectl -n deployx rollout history deploy/readit</span><span class="line"><span class="ln">5</span> kubectl -n deployx logs deploy/readit --tail=50</span></code></pre></div>

  <div class="callout ok">
    <div class="callout-title">✅ Build #14 — النتيجة الفعلية</div>
    <div class="callout-body">
      الاختبارات نجحت، SonarQube نجح (quality gate OK)، Kaniko بنى
      <code class="inline">build-14</code>، Trivy لم يجد HIGH/CRITICAL، الصورة
      رُفعت ووُسمت latest+stable، النشر اكتمل، و
      <code class="inline">GET /healthz/</code> رجع
      <code class="inline">{"status":"ok","app":"readit"}</code>.
    </div>
  </div>
</section>
"""
