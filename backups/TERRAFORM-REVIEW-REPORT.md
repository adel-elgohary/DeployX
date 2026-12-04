# تقرير مراجعة Terraform — DevOps-27

> ⚠️ **مستند تاريخي (2026-12-03).** المشروع اتقدّم بعده: التطبيق بقى Django Readit (`readit` في `deployx`). راجع `README.md` بالجذر للحالة والتعليمات الحالية.

- **التاريخ:** 2026-12-03
- **الأكونت:** `610699583602` (user: `adel`)
- **الرجن:** `us-east-1`
- **Terraform:** `v1.17.2` — AWS provider `v6.74.0`
- **طبيعة العملية:** قراءة فقط + `terraform plan`. **لم يتم أي `apply` أو `destroy` أو `import` أو تعديل على الـ State.**

---

## 1) الملخص التنفيذي

| البند | النتيجة |
|---|---|
| الموارد المدارة في State | **80 resource + 20 data source = 100 entry** |
| `Plan: add` | **4** (3 IRSA + 1 ECR repo جديد) — الخطة الحالية |
| `Plan: change` | **1** (تعديل in-place على Security Group بتاع Jenkins) |
| `Plan: destroy` | **0** |
| `Replace` / `forces replacement` | **لا يوجد** |
| Bootstrap state | **No changes** |

> **تحديث 2026-12-03 (بعد قرار المستخدم):** الـ 1 change بقى **مقصود**: إزالة قاعدة `0.0.0.0/0` من منفذ 8080 وإضافة IP المراجعة الحالي `156.199.32.139/32`. تم تعديل الـ config وإعادة توليد الـ plan — **بدون apply**. تفاصيله في القسم 5.

> **تحديث 2026-12-03 (IRSA):** تم تجهيز IRSA للـ Jenkins Kubernetes agent + RBAC least-privilege في خطة منفصلة:
> `tfplan-irsa-only-review` = **3 to add / 0 change / 0 destroy**، و`tfplan-irsa-review` = **4 to add / 1 SG change / 0 destroy**.
> التفاصيل: `backups\IRSA-RBAC-HANDOFF.md`.

> **تحديث 2026-12-03 (ECR):** اتضاف ECR repository جديد `devops27/flask-task-manager` في `infra\ecr.tf` من غير أي تعديل على `aws_ecr_repository.app`:
> `tfplan-ecr-review` = **1 to add / 0 change / 0 destroy**. الخطة الكاملة بقت **4 to add / 1 change / 0 destroy**.
> الـ repo الجديد **لسه مش موجود على AWS** ومحتاج apply بعد الموافقة.
>
> **تحديث 2026-12-03 (IRSA scope):** الـ IRSA policy `devops27-jenkins-agent-ecr-push` اتوسّعت تشمل الـ repositoryين (`reddit-clone` + `flask-task-manager`) مع **الاحتفاظ بنفس الـ actions وصلاحيات `reddit-clone`** بدون حذف أو تقليل. الـ policy لسه **create** (مش موجودة على AWS)، فمفيش update/replace على مورد موجود. `tfplan-irsa-only-review` بقى **4 to add** لأن الـ policy بتعتمد على ARN بتاع الـ ECR repo الجديد.

---

## 2) مكان الـ State وحالته الأمنية

### 2.1 الـ State الأساسي (infra)

| البند | القيمة |
|---|---|
| Backend | S3 |
| Bucket | `devops27-tfstate-610699583602` |
| Key | `infra/terraform.tfstate` |
| Region | `us-east-1` |
| Latest Version ID | `nN9IygYvitKqRhY2wc.8mDMsSQDw0fgS` |
| Size | `257,417` bytes |
| Last Modified | `2026-12-02T20:41:49Z` |
| ETag (MD5) | `eb79c68370286150eaa57393783bebef` |
| Encryption | SSE `AES256` |
| Versioning | **Enabled** — 12 نسخة محفوظة، **0 delete markers** على ملف الـ state |
| Public Access Block | **مفعّل بالكامل** (BlockPublicAcls / IgnorePublicAcls / BlockPublicPolicy / RestrictPublicBuckets) |
| Bucket Policy | **Deny غير المشفّر** (`aws:SecureTransport=false`) — TLS فقط |
| Lifecycle | إلغاء الـ multipart غير المكتمل + الاحتفاظ بالنسخ القديمة **90 يوم** |
| Locking | `use_lockfile = true` (lock object: `infra/terraform.tfstate.tflock`) |

**تحقق السلامة:** الـ ETag للسحابة مطابق تمامًا لـ MD5 النسخة المحلية التي نزّلناها → الملف اللي عندنا هو نفس اللي على S3.

### 2.2 نسخ احتياطية محلية (اتعملت أثناء المراجعة)

| الملف | الحجم | SHA256 |
|---|---|---|
| `backups\infra-terraform.tfstate.20261203-131253` | 257,417 | `919C1656B85B0D64A26F5E4A866FF0E084D5D1171061D28586FE7A3EF71254C6` |
| `backups\bootstrap-terraform.tfstate.20261203-131253` | 14,534 | `69FFD44A34FE53C565658D4236EBAD77096BC3FDE2FEA15FD5C6615F7E74978B` |

### 2.3 الـ State الخاص بـ bootstrap

- **محلي** في `bootstrap\terraform.tfstate` (14,534 bytes) — 9 entries (bucket + settings).
- `terraform plan` على bootstrap: **No changes. Your infrastructure matches the configuration.**
- ملاحظة: الـ bootstrap state محلي فقط وغير موجود على S3. ده مقبول لأنه أنشأ الـ bucket نفسه، لكن **لازم يتحفظ مع الـ Backup** (النسخة موجودة في `backups\`).

---

## 3) جرد الموارد: Terraform State مقابل AWS

### 3.1 الموارد المُدارة بواسطة Terraform (80 resource)

| المجموعة | أمثلة / عدد |
|---|---|
| **VPC (module.vpc)** | VPC `vpc-0a15d27526baa3e24`، 3 public + 3 private subnets، IGW، NAT Gateway + EIP، Route Tables + Associations، Default SG/NACL/RT |
| **EKS (module.eks)** | Cluster `devops27-eks`، Node Group `devops27-ng-0e8ca0b31595adafcdb29c7a10`، Launch Template، Cluster/Node SGs + rules، OIDC Provider، KMS Key + Alias، CloudWatch Log Group، Access Entries + Policy Associations، Addons (`vpc-cni`, `coredns`, `kube-proxy`)، IAM Roles/Attachments |
| **EBS CSI** | Addon `aws-ebs-csi-driver`، IAM Role `devops27-ebs-csi` + Attachment |
| **ECR** | `devops27/reddit-clone` + Lifecycle Policy، و`devops27/flask-task-manager` (جديد، بدون lifecycle) |
| **Jenkins** | EC2 `i-0ec83143079d35296`، EIP `44.218.200.38` + Association، SG `sg-09062da6820e65fae`، IAM Role/Profile/Policies، SG rule للـ EKS 443 |

### 3.2 موارد موجودة على AWS وليست في الـ State — **لا تُستورد**

| المورد | السبب |
|---|---|
| Namespace `app` + Deployment `webapp` (2 pods) + Service `webapp` | بتُدار بواسطة `kubectl`/Jenkins، ومش جزء من Terraform بالاتفاق |
| Classic ELB `af6f42c2a7f424ce1a320cc74742ed6e` (`app/webapp`, internet-facing, port 80 → 30228) | Kubernetes أنشأه تلقائيًا لـ Service type=LoadBalancer |
| SG `sg-011fd5669b00dcede` (`k8s-elb-...`) | Kubernetes أنشأه مع الـ ELB |
| EBS volumes بتاعة العقد (`vol-0293...`, `vol-0b97...`) | ضمن الـ Node Group / ASG — implicit |
| EBS root volume بتاع Jenkins (`vol-0fc321b0ee6c081bc`, 30 GB) | ضمن `aws_instance.jenkins` — implicit |
| Snapshot `snap-0fe3e9a1889faacf2` (Jenkins backup, 30 GB, encrypted) | Backup يدوي، مش infra |
| S3 bucket `devops27-tfstate-610699583602` | مُدار في stack الـ `bootstrap` المنفصل |
| EKS cluster primary SG `sg-0affcf6f2d9f728b1` | EKS ينشئه تلقائيًا؛ Terraform بيدير **الـ tags** بتاعته فقط |

**الخلاصة:** مفيش أي مورد Terraform ناقص من AWS (الـ plan فيه 0 to add)، ومفيش موارد AWS مطلوب استيرادها. أي مورد بره الـ state هو مورد Kubernetes/Backup/Implicit وده متوقع.

---

## 4) نتيجة `terraform plan` (كاملة — قسم الأكشنز)

```
Terraform used the selected providers to generate the following execution
plan. Resource actions are indicated with the following symbols:
  ~ update in-place

Terraform will perform the following actions:

  # aws_security_group.jenkins will be updated in-place
  ~ resource "aws_security_group" "jenkins" {
        id                     = "sg-09062da6820e65fae"
      ~ ingress                = [
          - {
              - cidr_blocks      = [
                  - "156.198.215.89/32",
                ]
              - description      = "Jenkins web UI"
              - from_port        = 8080
              ...
            },
          - {
              - cidr_blocks      = [
                  - "156.198.215.89/32",
                ]
              - description      = "SonarQube"
              - from_port        = 9000
              ...
            },
          - {
              - cidr_blocks      = [
                  - "156.199.20.14/32",
                  - "0.0.0.0/0",
                ]
              - from_port        = 8080
              ...
            },
          + {
              + cidr_blocks      = [
                  + "156.198.215.89/32",
                  + "156.199.20.14/32",
                  + "156.199.32.139/32",
                ]
              + description      = "Jenkins web UI"
              + from_port        = 8080
              ...
            },
          + {
              + cidr_blocks      = [
                  + "156.198.215.89/32",
                  + "156.199.20.14/32",
                  + "156.199.32.139/32",
                ]
              + description      = "SonarQube"
              + from_port        = 9000
              ...
            },
        ]
        name                   = "devops27-jenkins-2821a82d813803d17a91d6ecf6"
        tags                   = {
            "Name" = "devops27-jenkins-sg"
        }
        # (9 unchanged attributes hidden)
    }

Plan: 0 to add, 1 to change, 0 to destroy.
```

> الـ excerpt ده **تاريخي لتغيير الـ SG لوحده** (قبل IRSA وقبل ECR). الخطة الكاملة الحالية في `backups\plan-irsa-full.txt` = **4 to add / 1 to change / 0 to destroy**. شكل الـ diff بيعرض حذف/إضافة الـ ingress block كوحدة، لكن **المحصلة الصافية**: إزالة `0.0.0.0/0` فقط + إضافة `156.199.32.139/32`، مع الاحتفاظ بـ `156.198.215.89/32` و`156.199.20.14/32`.

- البحث في ملف الـ plan عن `destroy | replace | forces replacement` → **النتيجة الوحيدة هي سطر الإجمالي `0 to destroy`**. لا يوجد أي Replace.
- **مفيش أي تغيير على EKS / VPC / EC2 / ECR / IAM / EIP.** التغيير الوحيد هو الـ SG.

---

## 5) الـ drift وتصحيحه (تم تعديل الـ config — بدون Apply)

### الوضع قبل التصحيح

**على AWS** — SG `sg-09062da6820e65fae` منفذ **8080** كان فيه 3 CIDRs:

| CIDR | المصدر | الوصف |
|---|---|---|
| `156.198.215.89/32` | **Terraform** (`var.admin_cidr`) | Jenkins web UI |
| `156.199.20.14/32` | **إضافة يدوية من الـ Console** | بدون description |
| `0.0.0.0/0` | **إضافة يدوية من الـ Console** | بدون description — **مكشوف للعالم** |

منفذ **9000** (SonarQube) كان `156.198.215.89/32` فقط.

### التصحيح اللي اتعمل في الـ config

- اتضاف متغيّر جديد `additional_admin_cidrs` (list) في `infra\variables.tf`.
- `infra\jenkins.tf` بقى يستخدم `concat([var.admin_cidr], var.additional_admin_cidrs)` للمنفذين 8080 و9000.
- `infra\terraform.tfvars` (غير مرفوع على Git) اتضاف فيه:
  ```hcl
  additional_admin_cidrs = [
    "156.199.20.14/32",
    "156.199.32.139/32",   # IP المراجعة الحالي (اتأكد بـ api.ipify.org)
  ]
  ```
- تم إعادة توليد `tfplan-irsa-review` بعد التعديل (ويشمل الآن إضافة IRSA + تعديل الـ SG).

### المحصلة الصافية للـ plan الجديد

- ✅ **إزالة `0.0.0.0/0`** من منفذ 8080.
- ✅ **إضافة `156.199.32.139/32`** (IP الحالي).
- ✅ **الاحتفاظ** بـ `156.198.215.89/32` و`156.199.20.14/32`.
- ℹ️ منفذ **9000 (SonarQube)** هيسمح بنفس الـ 3 IPs كمان (لأن المتغيّر مشترك). لو عايز SonarQube على IP واحد فقط، نقدر نفصل المتغيّرات.
- ⚠️ **لسه مفيش Apply.** الـ plan الجديد جاهز للمراجعة فقط.

### ملاحظة مهمة عن ثبات الـ IP

IP الجهاز اتغيّر أثناء المراجعة من `156.198.215.89` → `156.199.32.139` (الـ `.20.14` كان إضافة يدوية قديمة). لو الـ ISP بيغيّر الـ IP، أضف الجديد في `additional_admin_cidrs` وأعد الـ plan. البديل الأكثر أمانًا: استخدام **SSM Session Manager port forwarding** للوصول لـ Jenkins/SonarQube بدل فتح المنافذ، أو تثبيت IP ثابت (Elastic IP للـ ISP / VPN).

---

## 6) تأكيدات الأمان

- ✅ **0 to destroy** — لا حذف لأي مورد.
- ✅ **0 to replace** — لا استبدال لأي مورد (خصوصًا EC2 Jenkins اللي `user_data_replace_on_change = true`).
- ✅ لم يتم تعديل `user_data` أو أي template → مفيش خطر Replace للـ EC2.
- ✅ لم يتم أي `import` — والموارد الـ Kubernetes/ELB **لا يجب** استيرادها.
- ✅ **لم يتم أي تغيير على AWS**: كل أوامر AWS كانت قراءة فقط (`describe-*`, `list-*`, `head-object`).
- ✅ التغيير الوحيد كان في **ملفات config المحلية** (`variables.tf`, `jenkins.tf`, `terraform.tfvars`) بناءً على قرار المستخدم.
- ⚠️ `terraform plan` اتنفذ بـ `-lock=false` لتجنّب كتابة lock، ومفيش أي كتابة على الـ state.

---

## 7) الملفات المسلّمة

| الملف | المحتوى |
|---|---|
| `infra\tfplan-review` | الـ plan binary القديم (تعديل SG فقط — قبل إضافة IRSA/ECR) — محلي/gitignored |
| `infra\tfplan-irsa-only-review` | Plan binary — IRSA فقط (3 add / 0 change / 0 destroy) — محلي/gitignored |
| `infra\tfplan-ecr-review` | Plan binary — ECR repo الجديد فقط (1 add / 0 change / 0 destroy) — محلي/gitignored |
| `infra\tfplan-irsa-review` | Plan binary — IRSA + SG + ECR (4 add / 1 change / 0 destroy) — محلي/gitignored |
| `backups\plan-irsa-only.txt` | `terraform show` للـ IRSA فقط |
| `backups\plan-ecr.txt` | `terraform show` لخطة الـ ECR repo الجديد |
| `backups\plan-irsa-full.txt` | `terraform show` للخطة الكاملة (IRSA + SG + ECR) |
| `backups\state-list.txt` | قائمة الـ 100 entry |
| `backups\infra-terraform.tfstate.20261203-131253` | نسخة الـ state (مطابقة لـ S3) |
| `backups\bootstrap-terraform.tfstate.20261203-131253` | نسخة bootstrap state |
| `backups\TERRAFORM-REVIEW-REPORT.md` | هذا التقرير |

### أوامر إعادة التحقق (قراءة فقط)

```powershell
$env:AWS_PROFILE = "tf-admin-exec"
cd "E:\Documnets\DEPI Project\infra"
terraform state list
terraform plan -no-color -input=false -lock=false
```

لإعادة إنشاء الخطط الثلاث بعد أي تعديل على الـ config:

```powershell
# IRSA فقط (targeted)
terraform plan -no-color -input=false -lock=false `
  -target="aws_iam_role.jenkins_agent" `
  -target="aws_iam_policy.jenkins_agent_ecr_push" `
  -target="aws_iam_role_policy_attachment.jenkins_agent_ecr_push" `
  -out=tfplan-irsa-only-review

# ECR repo الجديد فقط (targeted)
terraform plan -no-color -input=false -lock=false `
  -target="aws_ecr_repository.flask_task_manager" `
  -out=tfplan-ecr-review

# الخطة الكاملة
terraform plan -no-color -input=false -lock=false -out=tfplan-irsa-review

# نص للقراءة
terraform show -no-color tfplan-irsa-only-review | Set-Content ..\backups\plan-irsa-only.txt
terraform show -no-color tfplan-ecr-review       | Set-Content ..\backups\plan-ecr.txt
terraform show -no-color tfplan-irsa-review      | Set-Content ..\backups\plan-irsa-full.txt
```
