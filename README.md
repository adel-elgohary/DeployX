# DeployX — Reddit Clone على AWS EKS

> **DevOps-Project-27** — منصة نشر متكاملة (CI/CD + Infrastructure as Code + Kubernetes) لتطبيق **Reddit Clone** مبني بـ Flask، بتشغيل آمن على **Amazon EKS**.

<p align="center">
  <img alt="Terraform" src="https://img.shields.io/badge/Terraform-1.11+-7B42BC?logo=terraform&logoColor=white">
  <img alt="AWS" src="https://img.shields.io/badge/AWS-us--east--1-FF9900?logo=amazonaws&logoColor=white">
  <img alt="EKS" src="https://img.shields.io/badge/Kubernetes-1.36-326CE5?logo=kubernetes&logoColor=white">
  <img alt="Jenkins" src="https://img.shields.io/badge/Jenkins-CI-D24939?logo=jenkins&logoColor=white">
  <img alt="Docker" src="https://img.shields.io/badge/Docker-Kaniko-2496ED?logo=docker&logoColor=white">
  <img alt="Flask" src="https://img.shields.io/badge/Flask-Python-000000?logo=flask&logoColor=white">
  <img alt="ArgoCD" src="https://img.shields.io/badge/ArgoCD-GitOps-EF7B4D?logo=argo&logoColor=white">
  <img alt="Prometheus" src="https://img.shields.io/badge/Prometheus-Monitoring-E6522C?logo=prometheus&logoColor=white">
</p>

---

## الفهرس

1. [نظرة عامة](#1-نظرة-عامة)
2. [المعمارية](#2-المعمارية)
3. [المكونات الرئيسية](#3-المكونات-الرئيسية)
4. [خط CI/CD](#4-خط-cicd)
5. [بنية المستودع](#5-بنية-المستودع)
6. [التقنيات المستخدمة](#6-التقنيات-المستخدمة)
7. [التشغيل من الصفر](#7-التشغيل-من-الصفر)
8. [نشر التطبيق على EKS](#8-نشر-التطبيق-على-eks)
9. [الأمان](#9-الأمان)
10. [التكلفة التقريبية](#10-التكلفة-التقريبية)
11. [حالة المشروع](#11-حالة-المشروع)
12. [التنظيف](#12-التنظيف)
13. [الفريق والمسؤوليات](#13-الفريق-والمسؤوليات)
14. [وثائق إضافية](#14-وثائق-إضافية)

---

## 1) نظرة عامة

**DeployX** مشروع DevOps متكامل بيغطّي دورة حياة التطبيق من الكود لحد الإنتاج:

- **تطبيق Reddit Clone** (Flask) شغال على Kubernetes داخل namespace اسمه `app`، جنبه sidecar لـ **Nginx** بيعمل reverse proxy وبيقدّم الـ static assets.
- **بنية تحتية كاملة بـ Terraform** — VPC، EKS، ECR، IAM، و Jenkins — مع Remote State على S3 وقفل أصلي (`use_lockfile`).
- **Jenkins CI/CD** على EC2، بيبني الصور بـ **Kaniko** جوّه Kubernetes agent Pods، ويعمل **فحص أمني بـ Trivy** قبل الـ push، ثم يرفع على **Amazon ECR** وينشر على EKS.
- **صلاحيات دقيقة (Least Privilege)** — IRSA للـ agent بدل الاعتماد على instance profile، وRBAC محدود على namespace `app`.
- **مراقبة** بـ Prometheus / Grafana مع StorageClass من نوع `gp3` مدعوم بـ EBS CSI Driver.

> **المبدأ الأساسي:** Terraform بيدير **الـ AWS infrastructure فقط**. موارد Kubernetes الخاصة بالتطبيق (Deployment / Service / ConfigMap) بتُدار من الـ pipelines والـ manifests — **مش** من Terraform، ومفيش `import` ليها.

---

## 2) المعمارية

```mermaid
flowchart LR
    Dev[Developer] -->|git push| GH[GitHub Repo]
    GH -->|webhook| J[Jenkins EC2<br/>Controller + SonarQube]
    J -->|schedule build| AG[Jenkins Agent Pod<br/>Kaniko · Trivy · kubectl]

    subgraph EKS[EKS cluster: devops27-eks]
        direction TB
        AG
        APP[Deployment webapp<br/>flask :8000 + nginx :80]
        MON[Prometheus / Grafana]
    end

    AG -->|Trivy gate + push| ECR[(Amazon ECR)]
    AG -->|kubectl set image| APP
    ECR -->|image pull| APP
    APP -->|Service LoadBalancer| ELB[Elastic Load Balancer]
    ELB --> Users[Users]
    MON -.->|scrape metrics| APP

    TF[Terraform] -->|provision| EKS
    TF -->|provision| ECR
    TF -->|provision| J
```

**الشبكة:**

| العنصر | التفاصيل |
|---|---|
| VPC | `10.0.0.0/16` — 3 Availability Zones |
| Private Subnets | `10.0.1.0/24` → `10.0.3.0/24` (الـ worker nodes) |
| Public Subnets | `10.0.101.0/24` → `10.0.103.0/24` (NAT + Jenkins) |
| NAT | Gateway واحد (توفير تكلفة — للـ production يفضّل واحد لكل AZ) |
| EKS | Private + Public endpoint، PVC عبر EBS CSI (IRSA) |

---

## 3) المكونات الرئيسية

| المكوّن | الوصف | الحالة |
|---|---|---|
| **VPC** | شبكة معزولة بـ public/private subnets وNAT Gateway | ✅ منشأ |
| **EKS** | Cluster `devops27-eks` — Kubernetes 1.36، node group `2 × t3.medium` (AL2023) | ✅ منشأ |
| **EBS CSI Driver** | IRSA role `devops27-ebs-csi` + StorageClass `gp3` | ✅ منشأ |
| **ECR** | `devops27/reddit-clone` (Scan on push + Lifecycle آخر 10 صور) | ✅ موجود |
| **ECR** | `devops27/flask-task-manager` (repository مستقل) | ⏸️ في الـ plan |
| **Jenkins** | EC2 Ubuntu 22.04 + Elastic IP + SSM (بدون SSH) + IAM Instance Profile | ✅ شغال |
| **IRSA للـ Jenkins Agent** | role `devops27-jenkins-agent` مربوط بـ `system:serviceaccount:jenkins:jenkins` | ⏸️ في الـ plan |
| **RBAC** | Role/RoleBinding محدود على namespace `app` | ⏸️ في الـ plan |
| **SonarQube** | Community Edition على Docker — منفذ `9000` | ✅ شغال |
| **التطبيق** | `Deployment/webapp` (flask + nginx) + `Service` من نوع LoadBalancer | ✅ 2/2 Ready |
| **Monitoring** | Prometheus + Grafana على `gp3` | 🔧 مسؤولية فريق المراقبة |
| **ArgoCD** | GitOps (الـ CLI متثبّت على Jenkins) | 🔧 قيد التكامل |

---

## 4) خط CI/CD

```text
┌──────────┐   ┌──────────────┐   ┌─────────────┐   ┌──────────────┐   ┌───────────┐   ┌────────────┐
│ Checkout │ → │ Build Image  │ → │ Trivy Scan  │ → │ Quality Gate │ → │ Push ECR  │ → │ Deploy EKS │
│  (Git)   │   │  (Kaniko)    │   │ HIGH/CRIT   │   │  0 critical  │   │           │   │ + Verify   │
└──────────┘   └──────────────┘   └─────────────┘   └──────────────┘   └───────────┘   └────────────┘
```

### مراحل الـ Pipeline

1. **Checkout** — سحب الكود من GitHub.
2. **Build** — بناء صورة Docker بـ **Kaniko** جوّه الـ agent Pod (بدون Docker daemon).
3. **Security Scan** — **Trivy** بيفحص الصورة قبل الـ push؛ البوابة بتفشل لو فيه `HIGH` أو `CRITICAL`.
4. **Push** — رفع الصورة على ECR بصلاحيات **IRSA** (Push/Pull على الـ repos المحددة فقط).
   - Tag ثابت: `build-${BUILD_NUMBER}` أو `${GIT_COMMIT:0:7}` — مش `latest` لوحده.
5. **Deploy** — `kubectl set image deployment/webapp flask=...` ثم `rollout status`.
6. **Verify** — Smoke test على `GET /health` عبر الـ ELB.

### الاسترجاع (Rollback)

```bash
kubectl -n app rollout undo deployment/webapp
```

### مكان تشغيل الـ Build

الـ Jenkins controller على EC2، لكن **البناء والفحص والنشر** بيحصلوا داخل **Kubernetes agent Pod** على EKS فيه containers: `kaniko`, `crane`, `kubectl`, `trivy`, `jnlp`. علشان كده الـ Pod مش بيورث صلاحيات الـ EC2 instance profile — وده اللي خلّى **IRSA** ضروري.

---

## 5) بنية المستودع

```text
.
├── bootstrap/                       # إنشاء S3 bucket للـ Terraform Remote State
│   ├── main.tf
│   ├── providers.tf
│   ├── variables.tf
│   ├── outputs.tf
│   └── terraform.tfvars.example
├── infra/                           # البنية التحتية الأساسية (VPC + EKS + ECR + Jenkins)
│   ├── providers.tf                 # S3 backend + AWS provider
│   ├── variables.tf
│   ├── locals.tf                    # tags + AZs
│   ├── data.tf                      # AMI + caller identity + AZs
│   ├── vpc.tf                       # VPC module (3 AZs + NAT)
│   ├── eks.tf                       # EKS + Managed Node Group + Access Entry
│   ├── addons.tf                    # EBS CSI Driver (IRSA)
│   ├── ecr.tf                       # ECR repos (reddit-clone + flask-task-manager)
│   ├── irsa-jenkins-agent.tf        # IRSA role للـ Jenkins agent + ECR policy
│   ├── jenkins.tf                   # EC2 + EIP + IAM + Security Group
│   ├── outputs.tf
│   ├── terraform.tfvars.example
│   ├── templates/
│   │   └── jenkins-user-data.sh.tftpl
│   └── manifests/
│       ├── jenkins-agent-irsa-rbac.yaml  # SA annotation + least-privilege RBAC
│       └── storageclass-gp3.yaml         # StorageClass لـ Prometheus/Grafana
└── README.md
```

> **مهم:** التطبيق نفسه (`Dockerfile`، كود Flask، Jenkinsfile، manifests الـ Deployment/Service) بيتُدار في مستودعات/مسارات الفريق المختصة، مش جزء من الـ Terraform.

---

## 6) التقنيات المستخدمة

| الفئة | الأدوات |
|---|---|
| **IaC** | Terraform `>= 1.11`، AWS provider `~> 6.0`، `terraform-aws-modules/vpc` 6.9، `terraform-aws-modules/eks` 21.30 |
| **السحابة** | AWS — VPC, EC2, EKS, ECR, IAM, S3, SSM, ELB |
| **الحاويات** | Docker، Kaniko، Amazon ECR |
| **التنسيق** | Kubernetes 1.36، EKS Managed Node Group، EBS CSI، IRSA |
| **CI/CD** | Jenkins، Git، SonarQube، Trivy، ArgoCD CLI |
| **التطبيق** | Flask (Python)، Nginx |
| **المراقبة** | Prometheus، Grafana (StorageClass `gp3`) |
| **الأمان** | IRSA، RBAC Least Privilege، Security Groups مقيّدة، IMDSv2، SSM بدون SSH |

---

## 7) التشغيل من الصفر

### المتطلبات

| الأداة | الإصدار |
|---|---|
| Terraform | `>= 1.11` (مُختبر على 1.17.2) |
| AWS CLI | v2 |
| kubectl | متوافق مع 1.36 (±1 minor) |
| AWS Profile | صلاحيات إنشاء VPC / EKS / IAM / EC2 / S3 / ECR |

### أ) تجهيز ملفات المتغيرات

```bash
cp bootstrap/terraform.tfvars.example bootstrap/terraform.tfvars
cp infra/terraform.tfvars.example      infra/terraform.tfvars
```

عدّل `aws_profile` و`admin_cidr` في `infra/terraform.tfvars` (والـ `additional_admin_cidrs` لو فيه أكتر من IP للفريق).

### ب) إنشاء Remote State Bucket

```bash
cd bootstrap
terraform init
terraform plan
terraform apply
```

هينشئ bucket باسم `devops27-tfstate-610699583602` مع Versioning + SSE + Public Access Block + منع الاتصال غير HTTPS.

### ج) إنشاء البنية التحتية

```bash
cd ../infra
terraform init
terraform plan -out=tfplan
terraform apply tfplan
```

> ⏱️ مدة الـ apply تقريبًا **15–20 دقيقة** (EKS control plane).
> ⚠️ **ممنوع** أي `apply` من غير مراجعة `terraform plan` صريحة، و**ممنوع** أي `destroy` أو `replace` بدون موافقة.

### د) تجهيز Jenkins

```bash
terraform output jenkins_url
terraform output jenkins_ssm_command          # دخول بدون SSH عبر SSM
terraform output jenkins_initial_password_command
```

- الأدوات المتثبّتة تلقائيًا على الـ EC2: **Java 21، Jenkins، Docker، AWS CLI v2، kubectl، Terraform، Trivy، Node.js 22، ArgoCD CLI، SonarQube (`:9000`)**.
- إعداد الـ Tools في Jenkins: JDK `jdk`، NodeJS `nodejs`، SonarQube Scanner `sonar-scanner`، Dependency-Check `DP-Check`.

### هـ) ربط kubectl بالـ Cluster

```bash
terraform output -raw configure_kubectl | Invoke-Expression   # PowerShell
# أو
eval "$(terraform output -raw configure_kubectl)"             # bash
```

---

## 8) نشر التطبيق على EKS

### الـ Namespace والـ Deployment

| العنصر | القيمة |
|---|---|
| Namespace | `app` |
| Deployment | `webapp` — containers: `flask` (`:8000`) + `nginx` (`:80`) |
| Service | `webapp` — `LoadBalancer` — port `80` |
| Health endpoint | `GET /health` |
| صورة الـ flask | تُحدَّث من الـ pipeline على ECR |
| sidecar الـ nginx | `nginx:1.27-alpine` (ثابت) |

### الـ StorageClass

```bash
kubectl apply -f infra/manifests/storageclass-gp3.yaml
```

### IRSA + RBAC للـ Jenkins Agent

```bash
# 1) بعد apply الـ IRSA role
terraform -chdir=infra output -raw jenkins_agent_role_arn

# 2) طبّق الـ annotation + الـ RBAC
kubectl apply -f infra/manifests/jenkins-agent-irsa-rbac.yaml

# 3) أعد إنشاء الـ agent pod لتلقي متغيّرات IRSA
kubectl -n jenkins get pods
kubectl -n jenkins delete pod <agent-pod-name>
```

**التحقق من جوّه Pod جديد:**

```bash
aws sts get-caller-identity                     # assumed-role/devops27-jenkins-agent/...
aws ecr get-login-password --region us-east-1 >/dev/null && echo "ECR OK"
kubectl auth can-i patch deployments -n app     # yes
kubectl auth can-i get secrets -n app           # no
```

> ⚠️ الـ pod template لازم يكون فيه container فيه **AWS CLI**، وvolume `/kaniko/.docker` لازم يكون **`emptyDir`** (مش Secret) علشان ECR token يتكتب.
> تفاصيل الـ YAML والخطوات: [`backups/IRSA-RBAC-HANDOFF.md`](backups/IRSA-RBAC-HANDOFF.md).

---

## 9) الأمان

| الضابط | التطبيق |
|---|---|
| **بدون SSH** | الوصول بـ AWS Systems Manager Session Manager فقط |
| **Security Groups** | Jenkins (`8080`) وSonarQube (`9000`) مقفولين على `admin_cidr` + `additional_admin_cidrs` — بدون `0.0.0.0/0` |
| **IRSA** | صلاحيات ECR مقصورة على `devops27/reddit-clone` و`devops27/flask-task-manager` فقط |
| **RBAC** | Jenkins agent يحدّث الـ Deployment ويقرأ pods/logs — **بدون** Secrets أو create/delete |
| **Trivy Gate** | منع نشر الصور اللي فيها `HIGH`/`CRITICAL` |
| **ECR Scan on Push** | فحص تلقائي لكل صورة عند الرفع |
| **IMDSv2** | إجباري على Jenkins EC2 (`http_tokens = required`) |
| **ECR Encryption** | AES256 |
| **State** | S3 مشفّر + Versioning + Public Access Block + قفل أصلي |

---

## 10) التكلفة التقريبية

> أرقام تقديرية لمنطقة `us-east-1` — راجع AWS Pricing للحساب النهائي.

| المورد | السعر/ساعة |
|---|---|
| EKS Control Plane | ~$0.10 |
| 2 × `t3.medium` (workers) | ~$0.083 |
| Jenkins `t3.medium` | ~$0.042 |
| NAT Gateway | ~$0.045 |
| EBS + Elastic IP | ~$0.02 |
| **الإجمالي** | **~$0.29/ساعة ≈ $7/يوم** |

> لتقليل التكلفة: أوقف الـ EC2 instances لما مش مستخدمة، أو استخدم `single_nat_gateway` (مطبّق بالفعل) وقلّل عدد الـ nodes.

---

## 11) حالة المشروع

| الخطوة | النتيجة |
|---|---|
| `terraform validate` (bootstrap) | ✅ Success |
| `terraform validate` (infra) | ✅ Success |
| `terraform apply` للبنية الأساسية (VPC/EKS/Jenkins) | ✅ تم |
| التطبيق `webapp` على EKS | ✅ 2/2 Ready |
| `terraform plan` للـ IRSA + ECR + SG | ⏸️ **4 to add / 1 to change / 0 to destroy** — مستني موافقة صريحة |

**التغييرات المنتظرة (بدون replace / بدون destroy):**

- `+` IRSA role `devops27-jenkins-agent` + ECR policy + attachment.
- `+` ECR repository `devops27/flask-task-manager`.
- `~` Security Group بتاع Jenkins — in-place فقط (إزالة `0.0.0.0/0`).

> راجع `backups/plan-irsa-full.txt` و[`backups/TERRAFORM-REVIEW-REPORT.md`](backups/TERRAFORM-REVIEW-REPORT.md) و[`backups/IRSA-RBAC-HANDOFF.md`](backups/IRSA-RBAC-HANDOFF.md) قبل أي apply.

---

## 12) التنظيف

بالترتيب (علشان الـ state bucket يفضل موجود لحد الآخر):

```bash
# 1) امسح موارد Kubernetes اللي بتعمل LoadBalancer / PVC الأول
kubectl delete svc --all -n app
kubectl delete pvc --all -n app

# 2) امسح البنية التحتية
cd infra
terraform destroy

# 3) امسح الـ state bucket نفسه (اختياري)
cd ../bootstrap
terraform destroy
```

---

## 13) الفريق والمسؤوليات

| المجال | المسؤولية |
|---|---|
| **Infrastructure as Code** | VPC / EKS / ECR / IAM / Jenkins / Remote State (هذا المستودع) |
| **CI/CD** | Jenkinsfile، Pipeline stages، Trivy/SonarQube gates، credentials |
| **Application** | كود Flask، Dockerfile، تحسين الصورة |
| **Kubernetes** | Deployment / Service / ConfigMap / Ingress manifests |
| **GitOps** | ArgoCD applications وتزامن الـ cluster |
| **Monitoring** | Prometheus / Grafana dashboards + alerts |

---

## 14) وثائق إضافية

| الملف | المحتوى |
|---|---|
| [`backups/TERRAFORM-REVIEW-REPORT.md`](backups/TERRAFORM-REVIEW-REPORT.md) | تقرير مراجعة State + الـ plans + المخاطر |
| [`backups/IRSA-RBAC-HANDOFF.md`](backups/IRSA-RBAC-HANDOFF.md) | شرح IRSA/RBAC + خطوات التطبيق + YAML |
| [`backups/JENKINS-CICD-HANDOFF.md`](backups/JENKINS-CICD-HANDOFF.md) | تنسيق CI/CD → ECR → EKS |
| [`backups/plan-irsa-full.txt`](backups/plan-irsa-full.txt) | `terraform show` للخطة الكاملة |
| [`backups/plan-irsa-only.txt`](backups/plan-irsa-only.txt) | `terraform show` لخطة IRSA |
| [`backups/plan-ecr.txt`](backups/plan-ecr.txt) | `terraform show` لخطة الـ ECR repo الجديد |

---

## ملاحظات تصميمية

- **Remote State:** S3 + `use_lockfile = true` (Terraform ≥ 1.11) — الـ DynamoDB lock table أصبح deprecated.
- **NAT Gateway واحد:** أرخص، لكنه نقطة فشل واحدة؛ للـ production استخدم `one_nat_gateway_per_az = true`.
- **EKS 1.36:** نسخة مدعومة؛ غيّرها من `terraform.tfvars` لو حبيت.
- **EBS CSI IRSA:** الـ role بيستخدم OIDC provider الخاص بالـ cluster، مش صلاحيات الـ node role.
- **Jenkins Agent IRSA:** Push/Pull على الـ ECR repositories المحددة فقط، والـ RBAC محدود على namespace `app`.
- **ممنوع** إضافة موارد Kubernetes للـ Terraform أو عمل `import` لها — الفصل بين الـ infrastructure والتطبيق مقصود.

---

<p align="center">
  <sub>DevOps-Project-27 · DeployX · Built with Terraform, Jenkins, Kubernetes & AWS</sub>
</p>
