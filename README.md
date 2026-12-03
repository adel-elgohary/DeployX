# DevOps-Project-27 — AWS + Terraform

البنية التحتية لمشروع **Reddit Clone على EKS** باستخدام Terraform:

- VPC (3 AZs، Private + Public Subnets، NAT Gateway واحد لتقليل التكلفة)
- EKS Cluster + Managed Node Group (`2 × t3.medium`)
- Addons: VPC CNI، CoreDNS، kube-proxy، EBS CSI Driver (IRSA)
- Jenkins EC2 + Elastic IP + IAM Instance Profile + SSM (بدون SSH)
- Remote State على S3 مع قفل عبر `use_lockfile` (بديل DynamoDB الحديث)

> باقي المشروع (Docker image، ArgoCD، Prometheus/Grafana، manifests التطبيق) مسؤولية باقي الفريق.
> Terraform بيدير الـ AWS infrastructure فقط + ملف RBAC الخاص بـ Jenkins agent (مش بيدير Deployment/Service بتوع التطبيق).

---

## 1) هيكل المشروع

```text
.
├── bootstrap/                 # إنشاء S3 bucket الخاص بالـ Terraform state
│   ├── main.tf
│   ├── providers.tf
│   ├── variables.tf
│   ├── outputs.tf
│   └── terraform.tfvars
├── infra/                     # البنية الأساسية (VPC + EKS + Jenkins)
│   ├── providers.tf           # backend + AWS provider
│   ├── variables.tf
│   ├── locals.tf
│   ├── data.tf
│   ├── vpc.tf
│   ├── eks.tf
│   ├── addons.tf              # EBS CSI + IRSA
│   ├── ecr.tf                 # ECR repos (reddit-clone + flask-task-manager)
│   ├── irsa-jenkins-agent.tf  # IRSA role للـ Jenkins Kubernetes agent (ECR push)
│   ├── jenkins.tf
│   ├── outputs.tf
│   ├── terraform.tfvars
│   ├── templates/
│   │   └── jenkins-user-data.sh.tftpl
│   └── manifests/
│       ├── jenkins-agent-irsa-rbac.yaml   # SA annotation + least-privilege RBAC
│       └── storageclass-gp3.yaml
└── README.md
```

---

## 2) المتطلبات

| الأداة | الإصدار |
|---|---|
| Terraform | `>= 1.11` (مُختبر على 1.17.2) |
| AWS CLI | v2 |
| kubectl | 1.36 (نفس إصدار الـ cluster) |
| AWS Profile | يتم تمريره عبر `aws_profile` |

### صلاحيات AWS المطلوبة

المستخدم/الـ Role اللي هيشغّل Terraform لازم يكون عنده صلاحيات إنشاء:

```text
EC2, VPC (subnets, route tables, NAT, IGW, EIP, security groups)
EKS (clusters, node groups, addons, access entries)
IAM (roles, policies, instance profiles, OIDC provider)
S3 (buckets, policies, versioning)
```

أسهل حل لحساب تعليمي: اربط `AdministratorAccess` بالمستخدم.

> **ملاحظة:** البنية الأساسية (VPC/EKS/Jenkins) اتعملها `apply` بالفعل على أكونت `610699583602`
> باستخدام البروفايل `tf-admin-exec`. أي `apply` جديد لازم يكون **بعد مراجعة `terraform plan` صريحة**،
> وممنوع أي `destroy` أو `replace` من غير موافقة.

### تجهيزات اتعملت على الجهاز

- تم تصحيح `region = us-east-1a` إلى `us-east-1` في `~/.aws/config` (مع نسخة احتياطية `config.bak`).
- تم تنزيل Portable **MinGit** في `%LOCALAPPDATA%\MinGit` (Terraform بيحتاجه لتحميل الـ modules من GitHub).
- تم عمل **provider mirror** محلي في `%APPDATA%\terraform.d\plugins` وضبط `%APPDATA%\terraform.rc`،
  لأن تحميل AWS provider (170MB) كان بيعلّق. لو حبيت ترجع للتحميل المباشر، امسح `terraform.rc`.

---

## 3) خطوات التنفيذ

### أ) تجهيز ملفات المتغيرات (على جهاز جديد)

```bash
cp bootstrap/terraform.tfvars.example bootstrap/terraform.tfvars
cp infra/terraform.tfvars.example infra/terraform.tfvars
```

وبعدها عدّل `aws_profile` و`admin_cidr` في `infra/terraform.tfvars`.

### ب) إصلاح إعدادات AWS CLI (مرة واحدة)

الـ region في `~/.aws/config` كان فيه خطأ (`us-east-1a`) وتم تصحيحه إلى `us-east-1`.

```bash
aws sts get-caller-identity --profile tf-admin-exec
```

### ج) إنشاء S3 bucket للـ State

```bash
cd bootstrap
terraform init
terraform plan
terraform apply
```

هينشئ bucket باسم `devops27-tfstate-610699583602` مع:
- Versioning + SSE
- Public access blocked
- منع أي اتصال غير HTTPS

### د) إنشاء البنية الأساسية

```bash
cd ../infra
terraform init
terraform plan
terraform apply
```

مدة الـ apply تقريبًا **15–20 دقيقة** (EKS control plane بياخد وقت).

### حالة التحقق

| الخطوة | النتيجة |
|---|---|
| `terraform validate` للـ bootstrap | ✅ Success |
| `terraform validate` للـ infra | ✅ Success |
| `terraform plan` للـ infra (بعد إضافة IRSA + ECR) | ✅ **4 to add / 1 to change / 0 to destroy** — بدون replace |
| `terraform apply` للبنية الأساسية (VPC/EKS/Jenkins) | ✅ تم |
| `terraform apply` لـ IRSA + ECR + تعديل SG | ⏸️ مستني موافقة صريحة |

> الـ 4 إضافات: IRSA role + policy + attachment + ECR repo جديد (`devops27/flask-task-manager`). الـ 1 change هو تقييد Security Group بتاع Jenkins/SonarQube.
> راجع `backups/TERRAFORM-REVIEW-REPORT.md` و`backups/IRSA-RBAC-HANDOFF.md` قبل أي apply.

---

## 4) بعد الـ Apply

### Jenkins

```bash
terraform output jenkins_url
terraform output jenkins_ssm_command
```

- افتح `http://<JENKINS_IP>:8080`
- الباسورد الأولي:

```bash
# من داخل الـ SSM session
sudo cat /var/lib/jenkins/secrets/initialAdminPassword
```

- الأدوات المثبّتة تلقائيًا: Java 21، Jenkins، Docker، AWS CLI v2، kubectl، Terraform، Trivy، Node.js 22، ArgoCD CLI، SonarQube (`:9000`).

### Jenkins Tools (من الإعدادات)

اعمل Configure Tools وأضف:

| Tool | Name | ملاحظات |
|---|---|---|
| JDK | `jdk` | `/usr/lib/jvm/java-21-openjdk-amd64` |
| NodeJS | `nodejs` | Node 22 |
| SonarQube Scanner | `sonar-scanner` | من Marketplace |
| Dependency-Check | `DP-Check` | من Marketplace |

وأضف:
- SonarQube server باسم `sonar-server` + token باسم `sonar-token`
- Docker Hub credentials لو هتعمل push لـ Docker Hub

### kubeconfig و ArgoCD

```bash
# من جهازك
terraform output configure_kubectl
# نفّذ الأمر الناتج ثم:
kubectl get nodes -o wide
```

أو من داخل Jenkins:

```bash
sudo /usr/local/bin/kubeconfig-devops27.sh
```

الـ Jenkins IAM role مضاف كـ **AmazonEKSClusterAdminPolicy** عن طريق EKS Access Entry،
فـ `kubectl` و `argocd` هيشتغلوا من غير `aws-auth` ConfigMap.

### Jenkins Kubernetes Agent (IRSA + RBAC)

الـ Kaniko/Trivy/kubectl بيشتغلوا كـ containers داخل Jenkins agent Pod على EKS، فالـ Pod **مش** بيورث صلاحيات الـ Jenkins EC2 instance profile. الحل:

1. `terraform apply` ينشئ IRSA role اسمه `devops27-jenkins-agent` مربوط بـ `system:serviceaccount:jenkins:jenkins`.
2. `kubectl apply -f infra/manifests/jenkins-agent-irsa-rbac.yaml` يضيف الـ annotation + Role/RoleBinding محدود على namespace `app`.
3. إعادة إنشاء الـ agent Pods عشان متغيّرات IRSA تتحقن.

التحقق من جوّه Pod جديد:

```bash
aws sts get-caller-identity                    # assumed-role/devops27-jenkins-agent/...
aws ecr get-login-password --region us-east-1 >/dev/null && echo "ECR OK"
kubectl auth can-i patch deployments -n app    # yes
kubectl auth can-i get secrets -n app          # no
```

> ⚠️ الـ pod template لازم يكون فيه container فيه AWS CLI، وvolume `/kaniko/.docker` لازم يكون `emptyDir` (مش Secret) عشان ECR token يتكتب.
> التفاصيل الكاملة وYAML: `backups/IRSA-RBAC-HANDOFF.md`.

### StorageClass لـ Prometheus/Grafana

```bash
kubectl apply -f manifests/storageclass-gp3.yaml
```

---

## 5) التكلفة التقريبية (us-east-1)

| المورد | السعر/ساعة |
|---|---|
| EKS Control Plane | ~$0.10 |
| 2 × t3.medium (workers) | ~$0.083 |
| Jenkins t3.medium | ~$0.042 |
| NAT Gateway | ~$0.045 |
| EBS + EIP | ~$0.02 |
| **الإجمالي** | **~$0.29/ساعة ≈ $7/يوم** |

> عشان توفر فلوس: اعمل `terraform destroy` بعد ما تخلص، أو وقّف الـ EC2 instances.

---

## 6) الحذف

بالترتيب (عشان الـ state bucket يفضل موجود لحد الآخر):

```bash
cd infra
terraform destroy

cd ../bootstrap
terraform destroy   # لو عايز تمسح الـ state نفسه
```

> لو الـ destroy علّق بسبب LoadBalancer/PVC، امسح الـ Kubernetes resources الأول:
> `kubectl delete svc --all`, `kubectl delete pvc --all` في الـ namespaces.

---

## 7) ملاحظات تصميمية

- **Remote State:** S3 + `use_lockfile = true` (Terraform >= 1.11). الـ DynamoDB lock table أصبح deprecated.
- **NAT Gateway واحد:** أرخص، لكن لو الـ AZ وقعت الـ private subnets هتتأثر. للـ production استخدم `one_nat_gateway_per_az = true`.
- **بدون SSH:** الوصول للـ Jenkins عبر AWS Systems Manager Session Manager، والـ Security Group مقفول على `admin_cidr` + `additional_admin_cidrs` فقط (بدون `0.0.0.0/0`).
- **EKS 1.36:** إصدار مدعوم مع دعم قياسي طويل نسبيًا. غيّره من `terraform.tfvars` لو حبيت.
- **EBS CSI IRSA:** الـ role بيستخدم الـ OIDC provider الخاص بالـ cluster، وليس صلاحيات الـ node role.
- **Jenkins Agent IRSA:** صلاحية Push/Pull على الـ ECR repositories `devops27/reddit-clone` و`devops27/flask-task-manager` فقط، والـ RBAC محدود على namespace `app`.
