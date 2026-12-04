# Jenkins CI/CD → ECR → EKS — ورقة تنسيق

> ⚠️ **مستند تاريخي (2026-12-03).** التطبيق الحالي هو Django Readit باسم `readit` في namespace `deployx`، وصورة ECR هي `devops27/reddit-clone`. التعليمات الحالية في `README.md` بالجذر.

- **التاريخ:** 2026-12-03
- **الأكونت:** `610699583602` — **الرجن:** `us-east-1`
- **الـ cluster:** `devops27-eks` (Kubernetes `1.36`, ACTIVE)
- **الـ Jenkins:** EC2 `i-0ec83143079d35296` — `44.218.200.38` — `http://44.218.200.38:8080`

---

## 1) الأسماء الثابتة (استخدمها كما هي)

| العنصر | القيمة |
|---|---|
| ECR repository name | `devops27/reddit-clone` |
| ECR registry | `610699583602.dkr.ecr.us-east-1.amazonaws.com` |
| ECR image URI | `610699583602.dkr.ecr.us-east-1.amazonaws.com/devops27/reddit-clone` |
| EKS cluster | `devops27-eks` |
| Region | `us-east-1` |
| Namespace | `app` |
| Deployment | `webapp` |
| Container اللي بيتغير | `flask` (في Pod فيه كمان sidecar اسمه `nginx`) |
| Container port | `8000` (flask) — nginx بيسمع على `80` |
| Service | `webapp` — type `LoadBalancer` — port `80` → targetPort `80` (nodePort `30228`) |
| Health endpoint | `GET /health` (nginx بيعمل proxy لـ flask على `127.0.0.1:8000`) |
| ELB DNS | `af6f42c2a7f424ce1a320cc74742ed6e-810742127.us-east-1.elb.amazonaws.com` |
| ECR image scanning | `scanOnPush = true` |
| ECR tag mutability | `MUTABLE` (يفضّل tags غير قابلة للتغيير من نوع `build-<N>` / git SHA) |
| ECR lifecycle | يحتفظ بآخر **10 صور** |

### حالة الـ ECR حاليًا

- الـ repository موجود ومُنشأ بواسطة Terraform.
- **عدد الصور = 0** (`imageDetails: []`) — لسه مفيش أي push حصل.
- مفيش repository policy (same-account access فقط، وده كافي).

> **repo تاني:** `devops27/flask-task-manager` اتضاف في `infra/ecr.tf` كـ repository مستقل ولسه محتاج `terraform apply`.
> الـ IRSA policy اتوسّعت تشمل الـ repositoryين (`reddit-clone` + `flask-task-manager`)، فنجاح الـ `terraform apply` للـ IRSA مربوط بإنشاء الـ ECR repo التاني كمان (dependency).

---

## 2) هل الـ EKS جاهز؟

| المورد | الحالة |
|---|---|
| Namespace `app` | موجود |
| Deployment `webapp` | **2/2 Ready** — صورة حالية `moaz215/devops-webapp:build-2` (Docker Hub) |
| Service `webapp` | LoadBalancer — ELB شغال |
| ConfigMap `nginx-conf` | موجود — reverse proxy من 80 لـ 8000 |
| Node group | `devops27-ng-...` — 2 × `t3.medium` — Ready |

> **مهم:** الـ Namespace / Deployment / Service / ConfigMap **مش مُدارين بواسطة Terraform** (اتعملوا بـ `kubectl`). **لا تضيفهم للـ Terraform ولا تعمل import لهم** — الـ Terraform بيدير الـ AWS infrastructure فقط (VPC/EKS/ECR/IAM/EC2).

---

## 3) صلاحيات Jenkins

### الـ Jenkins EC2 role: `devops27-jenkins`

| الصلاحية | الغرض |
|---|---|
| `AmazonEC2ContainerRegistryPowerUser` | ECR auth + push + pull |
| `AmazonSSMManagedInstanceCore` | SSM Session Manager |
| Inline `devops27-jenkins-eks` | `eks:DescribeCluster`, `eks:ListClusters`, `eks:AccessKubernetesApi` |
| EKS Access Entry | `AmazonEKSClusterAdminPolicy` (cluster scope) |

- الـ instance profile `devops27-jenkins` متركّب على الـ EC2 فعلًا.
- `aws ecr get-login-password --region us-east-1` شغال من على الـ Jenkins.
- `kubectl get nodes` شغال من على الـ Jenkins (kubeconfig متظبط عبر systemd unit `kubeconfig-devops27.service`).
- الاتصال بالـ EKS من الـ Jenkins بيمشي على الـ **private endpoint** (SG rule: Jenkins SG → cluster SG على 443).

### الـ Node Group role

- فيه `AmazonEC2ContainerRegistryReadOnly` → الـ nodes تقدر تعمل pull من ECR **بدون imagePullSecrets**.
- **مفيهوش push** — وده مقصود.

### ✅ مكان التشغيل مؤكد: Kubernetes Agent Pod على EKS

- Kaniko / Trivy / kubectl كلهم Containers داخل Jenkins Agent Pod على EKS (مش على Jenkins EC2).
- الـ Pod **مش** بيورث الـ Jenkins EC2 instance profile، والـ node role عنده ECR **ReadOnly** فقط → لازم **IRSA**.
- تم تجهيز (بدون apply):
  - IRSA role: `devops27-jenkins-agent` مربوط بـ `system:serviceaccount:jenkins:jenkins`.
  - صلاحية Push/Pull على `devops27/reddit-clone` و`devops27/flask-task-manager` فقط.
  - RBAC least-privilege: `kubectl set image` + `rollout status/undo` + pods/logs في namespace `app` فقط.
- التفاصيل الكاملة والـ plan: `backups\IRSA-RBAC-HANDOFF.md`.
- **مهم:** بعد إضافة الـ IRSA annotation لازم تت recreate الـ agent pods عشان env vars تتحقن.
- **مهم:** الـ `kubectl` جوّه الـ Pod يستخدم in-cluster ServiceAccount token (مش kubeconfig بتاع الـ EC2).

---

## 4) Pipeline المقترح بعد Trivy

### الترتيب الآمن

```
Checkout → Build (Kaniko) → Trivy Scan → [GATE: 0 HIGH/CRITICAL] → Push to ECR → Deploy to EKS → Verify rollout
```

- **افحص قبل الـ push** (Trivy على الـ image tar / الـ filesystem) عشان ما ترفعش صورة فيها High/Critical.
- لو الـ scan بيحصل بعد الـ push، خلي الـ Deploy مشروط بالنتيجة، وامسح الصورة لو فشلت (اختياري).

### مرحلة Push (Kaniko + ECR)

> الـ AWS credentials جوّه الـ Pod بتيجي من **IRSA** (تفاصيل: `IRSA-RBAC-HANDOFF.md`).
> الـ pod template الحالي فيه volume `docker-config` كـ Secret `dockerhub-creds` (read-only) ومفيش AWS CLI container.
> لازم تضيف `awscli` container وتغيّر الـ volume لـ **emptyDir** عشان تقدر تكتب `/kaniko/.docker/config.json` بتاع ECR — الخطوات والـ YAML في `IRSA-RBAC-HANDOFF.md`.

```bash
ECR_REGISTRY="610699583602.dkr.ecr.us-east-1.amazonaws.com"
ECR_REPO="devops27/reddit-clone"
TAG="build-${BUILD_NUMBER}"          # أو ${GIT_COMMIT:0:7}

# 1) توكن ECR (صالح 12 ساعة — خده في كل build)
TOKEN=$(aws ecr get-login-password --region us-east-1)

# 2) جهّز docker config لـ Kaniko (الصيغة المطلوبة: base64("AWS:<password>"))
AUTH=$(printf 'AWS:%s' "$TOKEN" | base64 -w0)
mkdir -p /kaniko/.docker
cat > /kaniko/.docker/config.json <<EOF
{"auths":{"${ECR_REGISTRY}":{"auth":"${AUTH}"}}}
EOF

# 3) Build + Push
/kaniko/executor \
  --context "${WORKSPACE}" \
  --dockerfile "${WORKSPACE}/Dockerfile" \
  --destination "${ECR_REGISTRY}/${ECR_REPO}:${TAG}" \
  --destination "${ECR_REGISTRY}/${ECR_REPO}:latest" \
  --cache=true
```

> لو الـ pipeline بيستخدم `docker` مش Kaniko: `aws ecr get-login-password | docker login --username AWS --password-stdin $ECR_REGISTRY` ثم `docker push`.

### مرحلة Deploy

```bash
aws eks update-kubeconfig --name devops27-eks --region us-east-1

IMAGE="${ECR_REGISTRY}/${ECR_REPO}:${TAG}"

# غيّر container اسمه flask فقط — لا تلمس nginx
kubectl -n app set image deployment/webapp flask="${IMAGE}"

kubectl -n app rollout status deployment/webapp --timeout=180s
kubectl -n app get pods -l app=webapp -o wide

# Smoke test عبر الـ ELB
ELB=$(kubectl -n app get svc webapp -o jsonpath='{.status.loadBalancer.ingress[0].hostname}')
curl -fsS "http://${ELB}/health" && echo "OK"
```

### الرجوع (Rollback)

```bash
kubectl -n app rollout undo deployment/webapp
```

---

## 5) قواعد مهمة

1. **لا تعدّل** `user_data` بتاع Jenkins في Terraform — أي تغيير فيه بيعمل **Replace** للـ EC2 (ممنوع حاليًا).
2. **لا تضيف** موارد Kubernetes للـ Terraform ولا تعمل `import` لها.
3. **لا تعمل** `terraform apply` من غير مراجعة الـ plan — الـ plan الحالي فيه تغيير SG واحد (إزالة `0.0.0.0/0` وإضافة IP المراجعة).
4. **الـ ECR repo موجود بالفعل** — متعملش repository جديد ومتغيّرش اسمه.
5. استخدم **tag ثابت** في الـ Deployment (مش `latest` لوحده) عشان الـ rollback يبقى مضمون.
6. صورة الـ flask بتتغير لوحدها؛ الـ nginx sidecar بيفضل `nginx:1.27-alpine`.
7. لو حصل تغيير في الـ Dockerfile/الـ app، الـ ECR lifecycle هيمسح الأقدم بعد 10 صور — استخدم tags مفهومة.

---

## 6) أوامر تحقق سريعة (قراءة فقط)

```bash
# من أي مكان بصلاحيات
aws ecr describe-repositories --repository-name devops27/reddit-clone
aws ecr describe-images --repository-name devops27/reddit-clone
aws eks describe-cluster --name devops27-eks --query 'cluster.status'

# من على Jenkins
aws ecr get-login-password --region us-east-1 >/dev/null && echo "ECR auth OK"
kubectl get nodes
kubectl -n app get deploy,svc,pods
```
