# Pre-Demo Checklist — Friday Night

ملف تشغيلي سريع قبل المناقشة. شغّل الأوامر دي **قبل الموعد بـ 30 دقيقة**.

## Live URLs

| Thing | URL |
|---|---|
| Readit (app) | http://k8s-devops27sharedpub-b4ff1661a6-926683279.us-east-1.elb.amazonaws.com/ |
| Health | http://k8s-devops27sharedpub-b4ff1661a6-926683279.us-east-1.elb.amazonaws.com/healthz/ |
| Grafana | http://k8s-devops27sharedpub-b4ff1661a6-926683279.us-east-1.elb.amazonaws.com/grafana/ |
| Prometheus | http://k8s-devops27sharedpub-b4ff1661a6-926683279.us-east-1.elb.amazonaws.com/prometheus/ |
| Jenkins | http://44.218.200.38:8080 |
| SonarQube | http://44.218.200.38:9000 |

> Jenkins/Sonar مقفولين على CIDRs محددة (مش `0.0.0.0/0`). لو الـIP اتغيّر، شوف قسم *"لو Jenkins/Sonar مش فاتحين"*.

## 1) فحص سريع (PowerShell)

```powershell
$env:AWS_PROFILE="tf-admin-exec"
$ALB="k8s-devops27sharedpub-b4ff1661a6-926683279.us-east-1.elb.amazonaws.com"

kubectl get nodes
kubectl -n deployx get deploy,pods,svc,pvc,ingress -o wide
kubectl -n monitoring get pods

foreach ($u in @("/healthz/","/","/r/django/","/login/","/prometheus/-/healthy","/grafana/login")) {
  try { $r=Invoke-WebRequest "http://$ALB$u" -UseBasicParsing -TimeoutSec 20; "$u => $($r.StatusCode)" }
  catch { $c=$_.Exception.Response.StatusCode.value__; "$u => $c" }
}
```

المتوقع: 2 nodes `Ready`، readit `1/1`، كل الـpods `Running`، وكل الـURLs `200`.

## 2) لو Jenkins/Sonar مش فاتحين (الـIP اتغيّر)

```powershell
# 1) اعرف الـIP الحالي
(Invoke-RestMethod "https://checkip.amazonaws.com").Trim()

# 2) ضيفه في infra/terraform.tfvars تحت additional_admin_cidrs، وبعدين:
cd "E:\Documnets\DEPI Project"
$env:AWS_PROFILE="tf-admin-exec"
terraform -chdir=infra apply -target "aws_security_group.jenkins" -auto-approve
```

بديل مستقل عن الـIP (SSM port-forward، من غير ما تفتح البورت للعالم):

```powershell
aws ssm start-session --target i-0ec83143079d35296 --region us-east-1 --profile tf-admin-exec `
  --document-name AWS-StartPortForwardingSession `
  --parameters '{\"portNumber\":[\"8080\"],\"localPortNumber\":[\"8080\"]}'
# بعدها افتح http://localhost:8080
```
(كرّرها ببورت 9000 لـSonarQube.)

## 3) بيانات الدخول

- **Grafana**: المستخدم `moaz`. الباسورد من السر (متطابق ومُختبَر):
  ```powershell
  $j = kubectl -n monitoring get secret grafana-admin-credentials -o json | ConvertFrom-Json
  [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($j.data.'admin-password'))
  ```
- **SonarQube**: توكن التحليل في `jenkins/sonarqube-token` (Quality Gate = **OK**).
- **Jenkins**: بيانات الأدمن عندك؛ آخر build **#14 SUCCESS**.

## 4) Terraform

```powershell
$env:AWS_PROFILE="tf-admin-exec"
terraform -chdir=infra plan -lock=false -no-color
```
المتوقع: **`0 to add, 0 to destroy`** و3 تغييرات *in-place* لـaddons الـEKS
(vpc-cni/coredns/kube-proxy patch versions). لا يوجد أي destroy.

## 5) رسائل المناقشة (حقائق جاهزة)

- آخر pipeline ناجح: **Jenkins #14** → tests → SonarQube Quality Gate **OK**
  (`deployx-readit`: 970 ncloc, 0 bugs, 0 vulnerabilities) → Kaniko `build-14` →
  Trivy (لا HIGH/CRITICAL) → push ECR → deploy → smoke test `healthz` 200.
- الصورة الحيّة: `.../reddit-clone:build-14` (نفس digest اللي عليه `stable`).
- المراقبة: Prometheus `sum(up)=19`، Grafana فيه داشبورد
  **Readit Monitoring (Django)** (uid `webapp-monitoring`) ببيانات حيّة.
- التنبيهات: Telegram متوصّل — `alertmanager_notifications_total{integration="telegram"}=4`،
  والـfailed = 0.
- الأمان: `DEBUG=false`، `SECRET_KEY` مخصّص (67 حرف) من Secret،
  8080/9000 مش مفتوحين للعالم، containers non-root + read-only rootfs.
- الدليل: `docs/DeployX-Full-Guide.pdf` — 143 صفحة، 0 صفحات فاضية.

## 6) نصايح وقت الديمو

- **متبدأش build جديد في Jenkins** أثناء المناقشة إلا لو طلبوا؛ اعرض console **#14**
  وسجل الـbuilds. (build جديد بياخد دقايق وممكن يتأثر بالشبكة.)
- لو اللجنة طلبت فحص حيّ: `kubectl -n deployx get pods`، `curl /healthz/`،
  افتح Grafana/Prometheus، ووريهم Telegram.
- خلي `docs/DeployX-Full-Guide.pdf` و`demo/DeployX-Demo.mp4` مفتوحين محليًا كاحتياطي.

## 7) حدود معروفة (جاوب بصراحة لو اتسألت)

- **Replica واحدة + SQLite على EBS (ReadWriteOnce)** → استراتيجية `Recreate`؛
  مناسب لبيئة الدراسة، والتوسّع الأفقي محتاج قاعدة بيانات مشتركة (RDS/Postgres).
- **HTTP فقط** على الـALB (مفيش TLS) → ممكن ACM/HTTPS لاحقًا.
- `ALLOWED_HOSTS=*` لأن مفيش domain مخصّص بعد → يتقيّد عند إضافة domain.
- **App-level HTTP metrics** (request rate/latency) مش متكشفة؛ الداشبورد بيستخدم
  kube-state-metrics + cAdvisor. (الطريقة موثّقة في `k8s/monitoring/README.md`.)
- التكلفة ≈ **$9.3/يوم** شاملة الضريبة (~$95 لشهر ديسمبر).
