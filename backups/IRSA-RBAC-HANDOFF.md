# IRSA + RBAC للـ Jenkins Kubernetes Agent — تجهيز للمراجعة

> ⚠️ **مستند تاريخي (2026-12-03).** التطبيق الحالي هو Django Readit باسم `readit` في namespace `deployx`. التعليمات الحالية في `README.md` بالجذر. الأمثلة القديمة اللي بتستخدم `app` / `webapp` / `flask` اتحولت لـ `deployx` / `readit` / `django`.

- **التاريخ:** 2026-12-03
- **الأكونت:** `610699583602` — **الرجن:** `us-east-1`
- **الـ cluster:** `devops27-eks`
- **الحالة:** تم تجهيز Terraform + Kubernetes manifests + Plan. **لم يتم أي Apply أو تعديل على AWS أو الـ cluster.**

---

## 1) الملخص

Kaniko / Trivy / kubectl بيشتغلوا كـ Containers داخل Jenkins Agent Pod على EKS، فالـ Pod مش بيورث الـ IAM role بتاع الـ Jenkins EC2. الحل:

1. **IRSA role** جديد اسمه `devops27-jenkins-agent` مربوط بالـ ServiceAccount `jenkins` في namespace `jenkins`، وبصلاحية **Push/Pull على الـ ECR repositories `devops27/reddit-clone` و`devops27/flask-task-manager` فقط**.
2. **RBAC least-privilege** للـ ServiceAccount نفسه: يحدّث الـ Deployment `webapp` في namespace `app` ويتابع الـ rollout، من غير وصول لـ Secrets أو Delete/Create.

### الـ Plan

| الخطة | النتيجة |
|---|---|
| `tfplan-irsa-only-review` (IRSA + الـ ECR repo اللي الـ policy بتعتمد عليه، targeted) | **4 to add, 0 to change, 0 to destroy** |
| `tfplan-ecr-review` (الـ ECR repo الجديد فقط، targeted) | **1 to add, 0 to change, 0 to destroy** |
| `tfplan-irsa-review` (الكامل: IRSA + SG + ECR) | **4 to add, 1 to change, 0 to destroy** |

- **لا يوجد Replace ولا Destroy** في أي من الخطط.
- الـ 4 إضافات: `aws_iam_role.jenkins_agent`, `aws_iam_policy.jenkins_agent_ecr_push`, `aws_iam_role_policy_attachment.jenkins_agent_ecr_push`, و`aws_ecr_repository.flask_task_manager`.
- الـ 1 change في الخطة الكاملة هو تعديل الـ Security Group اللي وافقت عليه قبل كده (إزالة `0.0.0.0/0`).

الملفات:
- `infra\irsa-jenkins-agent.tf`
- `infra\manifests\jenkins-agent-irsa-rbac.yaml`
- `infra\ecr.tf` (فيه دلوقتي repo تاني: `devops27/flask-task-manager`)
- `infra\tfplan-irsa-only-review` (binary — محلي، غير مرفوع) / `backups\plan-irsa-only.txt`
- `infra\tfplan-ecr-review` (binary — محلي، غير مرفوع) / `backups\plan-ecr.txt`
- `infra\tfplan-irsa-review` (binary — محلي، غير مرفوع) / `backups\plan-irsa-full.txt`

> ⚠️ `infra\tfplan-review` القديم كان **SG فقط** (قبل إضافة IRSA). بعد إضافة IRSA استخدم `tfplan-irsa-only-review` أو `tfplan-irsa-review`.
> الخطة الكاملة `tfplan-irsa-review` **بقت 4 adds** بعد إضافة الـ ECR repo التاني.

---

## 2) تفاصيل الـ IRSA Role

### Trust Policy

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "AllowJenkinsAgentServiceAccount",
      "Effect": "Allow",
      "Action": "sts:AssumeRoleWithWebIdentity",
      "Principal": {
        "Federated": "arn:aws:iam::610699583602:oidc-provider/oidc.eks.us-east-1.amazonaws.com/id/F4C9A1B92F3EE2FBA9063CA9ABE56EB0"
      },
      "Condition": {
        "StringEquals": {
          "oidc.eks.us-east-1.amazonaws.com/id/F4C9A1B92F3EE2FBA9063CA9ABE56EB0:aud": "sts.amazonaws.com",
          "oidc.eks.us-east-1.amazonaws.com/id/F4C9A1B92F3EE2FBA9063CA9ABE56EB0:sub": "system:serviceaccount:jenkins:jenkins"
        }
      }
    }
  ]
}
```

- مربوط بـ **ServiceAccount واحد فقط**: `jenkins` في namespace `jenkins`.
- مفيش أي ServiceAccount تاني في الـ cluster يقدر يستخدم الـ role.

### Permissions Policy

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "EcrGetAuthorizationToken",
      "Effect": "Allow",
      "Action": "ecr:GetAuthorizationToken",
      "Resource": "*"
    },
    {
      "Sid": "EcrRepositoryPushPull",
      "Effect": "Allow",
      "Action": [
        "ecr:BatchCheckLayerAvailability",
        "ecr:InitiateLayerUpload",
        "ecr:UploadLayerPart",
        "ecr:CompleteLayerUpload",
        "ecr:PutImage",
        "ecr:BatchGetImage",
        "ecr:GetDownloadUrlForLayer",
        "ecr:DescribeImages",
        "ecr:DescribeRepositories",
        "ecr:ListImages"
      ],
      "Resource": [
        "arn:aws:ecr:us-east-1:610699583602:repository/devops27/reddit-clone",
        "arn:aws:ecr:us-east-1:610699583602:repository/devops27/flask-task-manager"
      ]
    }
  ]
}
```

> `ecr:GetAuthorizationToken` لازم يكون `Resource: "*"` لأن AWS ما بتدعمش تخصيصه لـ repository معين. لكنه مجرد token؛ الصلاحيات الفعلية محددة في الـ statement التانية، وهي محصورة على الـ repositoryين دول بس. مفيش أي وصول لـ ECR repositories تانية.

---

## 3) مراجعة الـ RBAC الحالية

### الوضع الحالي (موجود فعلاً على الـ cluster)

**ServiceAccount:** `jenkins` في namespace `jenkins` — **بدون** IRSA annotation حاليًا.

**Role `jenkins-deployer` في namespace `app`** — صلاحيات واسعة:

| Resource | Verbs |
|---|---|
| deployments, replicasets, pods, services, configmaps, **secrets**, ingresses | get, list, watch, **create, update, patch, delete** |

- ده معناه إن الـ Agent pod يقدر يقرأ **Secrets** في `app` ويحذف/ينشئ resources — أكبر من المطلوب.
- `kubectl auth can-i patch deployments -n app` حاليًا بيرجع **yes** (بسبب الـ Role الواسع).

**Role `jenkins-agents` في namespace `jenkins`** — صلاحيات:
- pods, pods/exec, pods/log, events → create/delete/get/list/patch/update/watch.
- مش مطلوب لعملية الـ deploy نفسها (الـ Jenkins controller على EC2 هو اللي بينشئ الـ agent pods). يستاهل مراجعة لو مش مستخدم.

> **اختياري (بعد التأكد إنه مش مستخدم — مش منفذ):**
> ```bash
> kubectl -n jenkins delete rolebinding jenkins-agents
> kubectl -n jenkins delete role jenkins-agents
> ```

### المقترح (least privilege)

`infra\manifests\jenkins-agent-irsa-rbac.yaml` بيحدّث نفس الـ Role `jenkins-deployer` (نفس الاسم، فمفيش RoleBinding جديد) للقواعد دي:

| Resource | Verbs | الغرض |
|---|---|---|
| `deployments` (apps) | get, list, watch, patch, update | `kubectl set image` + `rollout undo` |
| `replicasets` (apps) | get, list, watch | متابعة الـ rollout |
| `pods` | get, list, watch | فحص الـ pods |
| `pods/log` | get | قراءة اللوجز عند الفشل |
| `services` | get, list | smoke test / قراءة الـ ELB |
| `events` | get, list, watch | تشخيص الـ rollout |

- **بدون** `secrets` / `configmaps` / `ingresses`.
- **بدون** `create` أو `delete`.
- الـ RoleBinding الحالي يفضل زي ما هو (SA `jenkins` من namespace `jenkins`).

> لو الـ Jenkinsfile بيستخدم `kubectl apply` لملفات فيها ConfigMap/Secret/Ingress، هنحتاج نضيف الصلاحيات المحددة دي. حاليًا الـ manifest مغطي `set image` + `rollout status` + `rollout undo` + logs فقط.

### ليه مفيش EKS Access Entry للـ IRSA role؟

- الـ `kubectl` جوّه الـ Pod بيتكلم مع Kubernetes API باستخدام **ServiceAccount token** (in-cluster config)، مش باستخدام الـ IAM credentials.
- لذلك الصلاحية بتيجي من **RoleBinding** (Kubernetes RBAC) مش من EKS Access Entry.
- الـ EKS Access Entry الحالي بتاع `devops27-jenkins` (EC2 role) بيفضل زي ما هو للـ controller.

---

## 4) خطوات التطبيق (بعد الموافقة فقط)

> ⚠️ **مفيش أي خطوة اتنفذت.** دي خطوات مقترحة للمراجعة.

### الخطوة 1 — AWS (Terraform)

```powershell
$env:AWS_PROFILE = "tf-admin-exec"
cd "E:\Documnets\DEPI Project\infra"

# راجع الأول
terraform show tfplan-irsa-only-review

# بعد الموافقة
terraform apply tfplan-irsa-only-review
```

أو لو عايز تطبق الخطة الكاملة (IRSA + تعديل SG):

```powershell
terraform apply tfplan-irsa-review
```

### الخطوة 2 — تأكيد الـ Role ARN

```powershell
terraform output -raw jenkins_agent_role_arn
# المتوقع: arn:aws:iam::610699583602:role/devops27-jenkins-agent
```

لو الـ ARN مختلف، حدّثه في `infra\manifests\jenkins-agent-irsa-rbac.yaml` قبل التطبيق.

### الخطوة 3 — Kubernetes (IRSA annotation + RBAC)

```powershell
aws eks update-kubeconfig --name devops27-eks --region us-east-1 --profile tf-admin-exec
kubectl apply -f "E:\Documnets\DEPI Project\infra\manifests\jenkins-agent-irsa-rbac.yaml"
```

### الخطوة 4 — إعادة إنشاء الـ Agent Pods

الـ IRSA env vars بتتحقن وقت إنشاء الـ Pod. الـ Pods القديمة مش هتاخد الصلاحية الجديدة.

```powershell
kubectl -n jenkins get pods
# بعد التأكد إن مفيش build شغال:
kubectl -n jenkins delete pod <agent-pod-name>
# Jenkins هيعمل Pod جديد بالـ annotation + الصلاحيات
```

> تأكد إن الـ Jenkins pod template بيستخدم `serviceAccountName: jenkins` و`automountServiceAccountToken: true` (الافتراضي true). الـ Pods الحالية فعلًا شغالة بـ SA `jenkins`.

### الخطوة 5 — التحقق من جوّه Agent Pod جديد

```bash
# IRSA
aws sts get-caller-identity
# المتوقع: arn:aws:sts::610699583602:assumed-role/devops27-jenkins-agent/...

# ECR
aws ecr get-login-password --region us-east-1 >/dev/null && echo "ECR OK"

# RBAC
kubectl auth can-i patch deployments -n app     # yes
kubectl auth can-i list pods -n app             # yes
kubectl auth can-i get secrets -n app           # no
kubectl auth can-i delete deployments -n app    # no
```

---

## 5) Kaniko + ECR auth من جوّه الـ Pod

### الوضع الحالي في الـ pod template (اتفحص من Pod شغال)

> بعد إضافة الـ IRSA annotation وإعادة إنشاء الـ Pod، الـ env vars (`AWS_ROLE_ARN`, `AWS_WEB_IDENTITY_TOKEN_FILE`, `AWS_REGION`) بتتحقن تلقائيًا في كل الـ containers (بما فيها الـ init containers).

- الـ containers: `kaniko`, `crane`, `kubectl`, `trivy`, `jnlp`.
- **مفيش أي container فيه AWS CLI** → لازم نضيف `awscli` container (أو init container) للحصول على ECR token.
- الـ volume `docker-config` حاليًا **Secret** اسمه `dockerhub-creds` ومت mounted:
  - `/kaniko/.docker` في kaniko
  - `/root/.docker` في crane
  - الـ Secret **read-only** → مينفعش Kaniko/crane يكتبوا فيه ECR token.
- الـ `kubectl` container شغال بـ SA token (`kube-api-access`) → مناسب للـ RBAC الجديد.

### المطلوب في pod template

1. غيّر volume `docker-config` من Secret إلى **emptyDir** (أو ضيف emptyDir جديد للـ ECR).
2. ضيف container `awscli` (`amazon/aws-cli`) — هو اللي هيجيب ECR token ويجهز `config.json`.
3. خلي الـ emptyDir مت mounted عند:
   - `/kaniko/.docker` في kaniko
   - `/root/.docker` في crane
   - `/docker-config` في awscli
4. لو محتاج Docker Hub private base images: mount الـ Secret `dockerhub-creds` عند `/dockerhub` في awscli وادمج الـ auths. لو الـ base images public، مش محتاج.
5. تأكد `serviceAccountName: jenkins` و`automountServiceAccountToken: true`.

### مثال pod template (YAML مختصر)

```yaml
serviceAccountName: jenkins
automountServiceAccountToken: true
volumes:
  - name: docker-config
    emptyDir: {}
  # اختياري لو محتاج Docker Hub خاص:
  - name: dockerhub-creds
    secret:
      secretName: dockerhub-creds
      items:
        - key: .dockerconfigjson
          path: config.json
containers:
  - name: awscli
    image: amazon/aws-cli:latest
    command: ["cat"]
    tty: true
    volumeMounts:
      - name: docker-config
        mountPath: /docker-config
      - name: dockerhub-creds
        mountPath: /dockerhub
        readOnly: true
  - name: kaniko
    image: gcr.io/kaniko-project/executor:v1.23.2-debug
    command: ["cat"]
    tty: true
    volumeMounts:
      - name: docker-config
        mountPath: /kaniko/.docker
  - name: crane
    image: gcr.io/go-containerregistry/crane:debug
    command: ["cat"]
    tty: true
    volumeMounts:
      - name: docker-config
        mountPath: /root/.docker
  # ... kubectl / trivy / jnlp كما هي
```

### Pipeline step قبل Kaniko

```groovy
container('awscli') {
  sh '''
    set -e
    TOKEN=$(aws ecr get-login-password --region us-east-1)
    AUTH=$(printf 'AWS:%s' "$TOKEN" | base64 -w0)
    mkdir -p /docker-config
    printf '{"auths":{"610699583602.dkr.ecr.us-east-1.amazonaws.com":{"auth":"%s"}}}' "$AUTH" > /docker-config/config.json
  '''
}
```

لو محتاج تدمج Docker Hub مع ECR (اختياري — لو الـ base images private):

```bash
# لو الصورة فيها jq:
jq -s '.[0] * .[1]' /docker-config/config.json /dockerhub/config.json > /tmp/merged.json \
  && mv /tmp/merged.json /docker-config/config.json
```

> لو `jq`/`python3` مش موجودين في `amazon/aws-cli`، استخدم صورة `python:3-alpine` كـ container مساعد للدمج، أو أبسط حل: خلي الـ base images public واستخدم ECR-only config (الـ secret `dockerhub-creds` كان لـ push على Docker Hub في الاختبار، مش لازم للـ ECR).

> الأفضل توليد التوكن في **pipeline step** قبل Kaniko مباشرة (مش init container) لو الـ agent pod بيعيش أكتر من 12 ساعة، لأن توكن ECR صالح 12 ساعة.

ثم:

```bash
/kaniko/executor \
  --context "${WORKSPACE}" \
  --dockerfile "${WORKSPACE}/Dockerfile" \
  --destination "610699583602.dkr.ecr.us-east-1.amazonaws.com/devops27/reddit-clone:build-${BUILD_NUMBER}" \
  --destination "610699583602.dkr.ecr.us-east-1.amazonaws.com/devops27/reddit-clone:latest" \
  --cache=true
```

- التوكن صالح 12 ساعة — يتولد في كل build.
- **لا** تحفظ التوكن في ملف داخل الـ repo.
- لو الـ Pipeline بيستخدم `--no-push` حاليًا، اتشال وأضف `--destination`.

### Deploy (kubectl container)

```bash
# جوّه الـ agent pod، kubectl هيستخدم in-cluster config تلقائيًا
kubectl -n app set image deployment/webapp flask="610699583602.dkr.ecr.us-east-1.amazonaws.com/devops27/reddit-clone:build-${BUILD_NUMBER}"
kubectl -n app rollout status deployment/webapp --timeout=180s
kubectl -n app get pods -l app=webapp -o wide

ELB=$(kubectl -n app get svc webapp -o jsonpath='{.status.loadBalancer.ingress[0].hostname}')
curl -fsS "http://${ELB}/health"
```

> **مهم:** متعملش mount لكـ kubeconfig بتاع الـ EC2 (cluster-admin) جوّه الـ agent pod. خلي `kubectl` يستخدم الـ ServiceAccount token عشان يشتغل بالـ RBAC المحدود.

---

## 6) ملاحظات ومخاطر

1. **الـ RBAC الحالي واسع** (Secrets + delete/create). تطبيق الـ manifest هيضيّقه — ده تحسين أمني، لكن راجعه لو الـ pipeline بيعتمد على صلاحيات إضافية.
2. **`jenkins-agents` Role** في namespace `jenkins` مش مطلوب لعملية الـ deploy. لو مش مستخدم، نقدر نشيله بموافقة منفصلة (مش ضمن الخطة الحالية).
3. **الـ Pods القديمة** لازم تت recreate بعد إضافة الـ annotation.
4. **`ecr:GetAuthorizationToken` على `*`** ضروري تقنيًا، ومش بيدّي وصول لريبوهات تانية لأن باقي الـ actions scoped.
5. **الـ IRSA role منفصل تمامًا** عن `devops27-jenkins` (EC2 role) — مفيش تغيير على صلاحيات الـ controller.
6. **مفيش Apply** — الـ plan والـ manifest جاهزين للمراجعة فقط.

---

## 7) ملفات المراجعة

| الملف | المحتوى |
|---|---|
| `infra\irsa-jenkins-agent.tf` | IAM role + trust policy + ECR policy + attachment |
| `infra\manifests\jenkins-agent-irsa-rbac.yaml` | SA annotation + least-privilege Role + RoleBinding |
| `infra\ecr.tf` | ECR repos: `devops27/reddit-clone` + `devops27/flask-task-manager` |
| `infra\tfplan-irsa-only-review` | Plan binary (محلي، gitignored) — 4 add (IRSA + ECR dependency), 0 change, 0 destroy |
| `backups\plan-irsa-only.txt` | `terraform show` للخطة (IRSA فقط) |
| `infra\tfplan-ecr-review` | Plan binary (محلي، gitignored) — 1 add, 0 change, 0 destroy |
| `backups\plan-ecr.txt` | `terraform show` لخطة الـ ECR repo الجديد |
| `infra\tfplan-irsa-review` | Plan binary (محلي، gitignored) — 4 add, 1 change (SG), 0 destroy |
| `backups\plan-irsa-full.txt` | `terraform show` للخطة الكاملة (IRSA + SG + ECR) |

> الخطط أُعيد توليدها في **2026-12-03 14:09:22** بعد توسيع الـ IRSA policy لتشمل الـ repositoryين.
> ملفات الـ plan الـ binary **مش مرفوعة على Git** (متعمّد) — المرفوع هو نص `terraform show` فقط.
> `tfplan-irsa-only-review` بقى بيضم الـ ECR repo (`flask_task_manager`) تلقائيًا كـ dependency لأن الـ policy بتشاور على ARN بتاعه.
