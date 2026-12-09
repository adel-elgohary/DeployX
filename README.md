# DeployX — Django Readit on AWS EKS

> **DevOps-Project-27** — an end-to-end delivery platform (CI/CD + Infrastructure as Code + Kubernetes) for a **Django Reddit-style application** running securely on **Amazon EKS**.

<p align="center">
  <img alt="Terraform" src="https://img.shields.io/badge/Terraform-1.11+-7B42BC?logo=terraform&logoColor=white">
  <img alt="AWS" src="https://img.shields.io/badge/AWS-us--east--1-FF9900?logo=amazonaws&logoColor=white">
  <img alt="EKS" src="https://img.shields.io/badge/Kubernetes-1.36-326CE5?logo=kubernetes&logoColor=white">
  <img alt="Jenkins" src="https://img.shields.io/badge/Jenkins-CI-D24939?logo=jenkins&logoColor=white">
  <img alt="Docker" src="https://img.shields.io/badge/Docker-Kaniko-2496ED?logo=docker&logoColor=white">
  <img alt="Django" src="https://img.shields.io/badge/Django-5.2-092E20?logo=django&logoColor=white">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white">
  <img alt="Prometheus" src="https://img.shields.io/badge/Prometheus-Monitoring-E6522C?logo=prometheus&logoColor=white">
</p>

---

## Table of Contents

1. [Overview](#overview)
2. [Live Environment](#live-environment)
3. [Architecture](#architecture)
4. [Components](#components)
5. [CI/CD Pipeline](#cicd-pipeline)
6. [Repository Structure](#repository-structure)
7. [Tech Stack](#tech-stack)
8. [Full Deployment — Step by Step](#full-deployment--step-by-step)
9. [Kubernetes Operations](#kubernetes-operations)
10. [Run the App Locally](#run-the-app-locally)
11. [Security](#security)
12. [Cost](#cost)
13. [Project Status](#project-status)
14. [Troubleshooting](#troubleshooting)
15. [Cleanup](#cleanup)
16. [Team & Responsibilities](#team--responsibilities)
17. [Design Notes](#design-notes)

---

## Overview

**DeployX** covers the full application lifecycle, from code to a public URL:

- **Readit** — a Django Reddit clone with users, communities, posts, nested comments, voting, sorting, search, profiles, and an admin panel. It runs in the `deployx` Kubernetes namespace.
- **Full infrastructure as code with Terraform** — VPC, EKS, ECR, IAM, and Jenkins, with remote state on S3 and native locking (`use_lockfile`).
- **Jenkins CI/CD** on EC2 that builds images with **Kaniko** inside Kubernetes agent Pods, runs **Django unit tests**, **SonarQube code-quality analysis**, and a **Trivy security scan**, pushes to **Amazon ECR**, and deploys to EKS.
- **Least-privilege access** — IRSA for the build agent instead of the EC2 instance profile, plus RBAC scoped to the `deployx` namespace.
- **Persistence** — SQLite on a `gp2` EBS volume provisioned through the EBS CSI Driver, so user accounts and posts survive pod restarts.
- **Public access** — a shared internet-facing **AWS ALB** (AWS Load Balancer Controller) routes `/` to Readit and `/grafana` + `/prometheus` to the monitoring stack, with `/healthz/` probes.
- **Monitoring** — **Prometheus + Grafana** (`kube-prometheus-stack`) with persistent storage, dashboards, and alerting.

> **Design principle:** Terraform manages **AWS infrastructure only**. Kubernetes application resources (Namespace / Deployment / Service / ConfigMap / PVC / RBAC) live in `k8s/` and are applied with `kubectl`, never imported into Terraform.

---

## Live Environment

> The shared ALB DNS name is provisioned by AWS and changes if the ALB is recreated. Read the current value with:
> `kubectl -n deployx get ingress readit -o jsonpath='{.status.loadBalancer.ingress[0].hostname}'`

| Service | URL |
|---|---|
| **Readit (Django)** | `http://k8s-devops27sharedpub-b4ff1661a6-926683279.us-east-1.elb.amazonaws.com/` |
| **Prometheus** | `http://k8s-devops27sharedpub-b4ff1661a6-926683279.us-east-1.elb.amazonaws.com/prometheus/` |
| **Grafana** | `http://k8s-devops27sharedpub-b4ff1661a6-926683279.us-east-1.elb.amazonaws.com/grafana/` |
| **Readit dashboard** | `http://k8s-devops27sharedpub-b4ff1661a6-926683279.us-east-1.elb.amazonaws.com/grafana/d/webapp-monitoring/readit-monitoring-django` |
| **Jenkins (CI/CD)** | `http://44.218.200.38:8080` — reachable from the admin CIDRs (and the VPC for build agents) |
| **SonarQube** | `http://44.218.200.38:9000` — reachable from the admin CIDRs (and the VPC for build agents) |

Grafana admin credentials:

```bash
kubectl -n monitoring get secret grafana-admin-credentials \
  -o jsonpath='{.data.admin-user}' | base64 -d; echo
kubectl -n monitoring get secret grafana-admin-credentials \
  -o jsonpath='{.data.admin-password}' | base64 -d; echo
```

**Verified live against the ALB DNS name:**

| Check | Result |
|---|---|
| `GET /` | `200` — Readit home page with the seeded communities/posts |
| `GET /healthz/` and `/health/` | `200` — `{"status": "ok", "app": "readit"}` |
| `GET /login/` then sign in as `ahmed` | `200`, session authenticated |
| `GET /r/django/`, `/search/?q=python` | `200` |
| `GET /static/forum/style.css` | `200` — WhiteNoise serving static files |
| `GET /grafana/login` | `200` — Grafana v13.3.2 |
| `GET /prometheus/-/healthy` | `200` |
| Prometheus active targets | `19/19` up |
| Prometheus rules | `134` alert + `86` recording rules, `0` evaluation errors |
| Grafana dashboards | `28` loaded; **Readit Monitoring (Django)** returns live series (replicas, CPU, memory, network, PVC) |
| Alertmanager | `Watchdog` firing (expected); no stale `KubePodNotReady` alerts |
| Telegram alerting | `warning`/`critical` alerts routed to the Telegram receiver; test alert delivered (`notifications_total=1`, `failed_total=0`) |

---

## Architecture

```mermaid
flowchart LR
    Dev[Developer] -->|git push| GH[GitHub Repo]
    GH -->|"manual build (branch main)"| J["Jenkins EC2<br/>Controller + SonarQube"]
    J -->|schedule build| AG

    subgraph EKS["EKS cluster: devops27-eks"]
        AG["Jenkins Agent Pod<br/>Kaniko · Trivy · crane · kubectl · Python"]
        APP["Deployment readit<br/>Django + Gunicorn :8000"]
        PVC[("PVC readit-data<br/>SQLite · gp2")]
        MON["Prometheus + Grafana<br/>kube-prometheus-stack"]
    end

    AG -->|"Trivy gate + push"| ECR[("Amazon ECR<br/>devops27/reddit-clone")]
    AG -->|kubectl set image| APP
    ECR -->|image pull| APP
    APP --- PVC

    Users[Users] --> ING["Ingress → shared ALB"]
    ING -->|Service ClusterIP| APP
    ING -->|"/grafana · /prometheus"| MON

    TF[Terraform] -->|provision| EKS
    TF -->|provision| ECR
    TF -->|provision| J
```

**Network layout:**

| Item | Details |
|---|---|
| VPC | `10.0.0.0/16` — 3 Availability Zones |
| Private Subnets | `10.0.1.0/24` → `10.0.3.0/24` (worker nodes) |
| Public Subnets | `10.0.101.0/24` → `10.0.103.0/24` (NAT + Jenkins + ALB) |
| NAT | Single gateway (cost optimization — use one per AZ in production) |
| EKS | Private + Public endpoint, PVCs via EBS CSI (IRSA) |

---

## Components

| Component | Description | Status |
|---|---|---|
| **VPC** | Isolated network with public/private subnets and a NAT Gateway | ✅ Done |
| **EKS** | Cluster `devops27-eks` — Kubernetes 1.36, node group `2 × t3.medium` (AL2023) | ✅ Done |
| **EBS CSI Driver** | IRSA role `devops27-ebs-csi` + the cluster's `gp2` StorageClass | ✅ Done |
| **ECR (active)** | `devops27/reddit-clone` — scan on push, lifecycle keeps the last 10 images | ✅ Done |
| **ECR (legacy)** | `devops27/flask-task-manager` — kept for history, no longer deployed | ✅ Done |
| **Jenkins** | EC2 Ubuntu 22.04 + Elastic IP + SSM (no SSH) + IAM Instance Profile | ✅ Done |
| **IRSA for Jenkins Agent** | Role `devops27-jenkins-agent` bound to `system:serviceaccount:jenkins:jenkins` | ✅ Done |
| **RBAC** | Role/RoleBinding `deployx-deployer` scoped to the `deployx` namespace | ✅ Done |
| **SonarQube** | Community Edition on Docker — port `9000` | ✅ Done |
| **Readit (Django)** | `Deployment/readit` + `Service/readit` (ClusterIP) + PVC `readit-data` | ✅ Done |
| **ALB Ingress** | Shared internet-facing ALB group `devops27-shared-public` (`/`, `/grafana`, `/prometheus`) | ✅ Done |
| **CI/CD** | Jenkinsfile: checkout → tests → SonarQube → build → Trivy → push → deploy → health | ✅ Done |
| **Monitoring** | Prometheus + Grafana + Alertmanager (`kube-prometheus-stack`) with `gp2` PVCs | ✅ Done |

---

## CI/CD Pipeline

```text
┌──────────┐   ┌───────────┐   ┌───────────┐   ┌──────────────┐   ┌─────────────┐   ┌───────────┐   ┌───────────┐   ┌────────────┐
│ Checkout │ → │ Django    │ → │ SonarQube │ → │ Build Image  │ → │ Trivy Scan  │ → │ Push ECR  │ → │ Deploy EKS│ → │ Health     │
│  (Git)   │   │ Unit Test │   │ Analysis  │   │  (Kaniko)    │   │ HIGH/CRIT   │   │           │   │ + Rollout │   │ /healthz/  │
└──────────┘   └───────────┘   └───────────┘   └──────────────┘   └─────────────┘   └───────────┘   └───────────┘   └────────────┘
```

### Pipeline Stages

1. **Checkout** — pull the source code from GitHub and verify `app/manage.py`, `app/config/wsgi.py`, `app/Dockerfile`, and `app/requirements.txt`.
2. **Unit Tests** — `python manage.py test` inside a `python:3.12-slim` agent container.
3. **SonarQube Analysis** — `sonar-scanner` runs in the `sonar` container against `app/` using `app/sonar-project.properties`; the token is read from the `sonarqube-token` Kubernetes Secret. Results are published to `deployx-readit` and the quality gate is checked.
4. **Build** — build the image with **Kaniko** from `app/` (no Docker daemon required).
5. **Security Scan** — **Trivy** scans the image tarball; the build fails on `HIGH` or `CRITICAL` findings.
6. **Push** — push to ECR using **IRSA** credentials, then tag the image as `latest` and `stable`.
   - Immutable tag: `build-${BUILD_NUMBER}` — `latest`/`stable` are convenience aliases.
   - `stable` is the tag referenced by `k8s/deployment.yaml`, so re-applying the manifests always points at a valid image.
7. **Deploy** — `kubectl set image deployment/readit django=...` and wait for `rollout status` (only on `main`).
8. **Verify** — in-pod smoke test on `GET /healthz/` (only on `main`).

### Rollback

```bash
kubectl -n deployx rollout undo deployment/readit
kubectl -n deployx rollout status deployment/readit
```

### Where the Build Runs

The Jenkins controller runs on EC2, but **tests, analysis, build, scan, and deploy** all run inside a **Kubernetes agent Pod** on EKS with the containers `awscli`, `kaniko`, `crane`, `trivy`, `sonar`, `kubectl`, `python`, and `jnlp`. The Pod does **not** inherit the EC2 instance profile, which is why **IRSA** is required for ECR access.

---

## Repository Structure

```text
.
├── bootstrap/                        # S3 bucket for Terraform remote state
│   ├── main.tf
│   ├── providers.tf
│   ├── variables.tf
│   ├── outputs.tf
│   └── terraform.tfvars.example
├── infra/                            # AWS infrastructure (VPC + EKS + ECR + Jenkins)
│   ├── providers.tf                  # S3 backend + AWS provider
│   ├── variables.tf                  # includes CIDR validation (no 0.0.0.0/0)
│   ├── locals.tf                     # tags + AZs
│   ├── data.tf                       # AMI + caller identity + AZs
│   ├── vpc.tf                        # VPC module (3 AZs + NAT + ELB tags)
│   ├── eks.tf                        # EKS + Managed Node Group + access entry
│   ├── addons.tf                     # EBS CSI Driver (IRSA)
│   ├── ecr.tf                        # ECR repos (reddit-clone + legacy flask)
│   ├── irsa-jenkins-agent.tf         # IRSA role for the Jenkins agent + ECR policy
│   ├── jenkins.tf                    # EC2 + EIP + IAM + Security Group
│   ├── outputs.tf
│   ├── terraform.tfvars.example
│   ├── templates/
│   │   └── jenkins-user-data.sh.tftpl
│   └── manifests/
│       ├── jenkins-agent-irsa-rbac.yaml  # ServiceAccount IRSA annotation
│       └── storageclass-gp2.yaml         # Cluster default EBS gp2 StorageClass
├── app/                              # Readit — Django application
│   ├── manage.py
│   ├── config/                       # settings + root URLs + WSGI/ASGI
│   ├── forum/                        # models, views, forms, templates, static, tests
│   ├── Dockerfile                    # multi-stage, non-root UID 1001, collectstatic
│   ├── .dockerignore
│   ├── sonar-project.properties       # SonarQube analysis settings
│   └── requirements.txt
├── k8s/                              # Application manifests (single source of truth)
│   ├── namespace.yaml
│   ├── rbac.yaml                     # Role + RoleBinding for the Jenkins agent
│   ├── configmap.yaml                # Django runtime configuration
│   ├── pvc.yaml                      # SQLite data volume (gp2)
│   ├── deployment.yaml               # Deployment readit
│   ├── service.yaml                  # Service readit (ClusterIP)
│   ├── ingress.yaml                  # Shared ALB Ingress (path /)
│   ├── secret.example.yaml           # Example only — never commit the real secret
│   ├── kustomization.yaml
│   └── monitoring/                   # kube-prometheus-stack add-ons
│       ├── grafana-ingress.yaml      # /grafana on the shared ALB
│       ├── prometheus-ingress.yaml   # /prometheus on the shared ALB (health check /prometheus/-/healthy)
│       ├── readit-dashboard-configmap.yaml
│       └── alertmanager-telegram.example.yaml
├── docs/                             # Full engineering guide (source + generated PDF)
│   ├── build_guide.py                # Renders the guide to HTML and prints the PDF
│   ├── guide/                        # Chapters part0 … part13 + common.py + style.css
│   └── DeployX-Full-Guide.pdf        # Generated: 143-page A4 guide
├── demo/                             # Demonstration video pipeline
│   ├── build_video.py                # TTS + screenshots → MP4 (Pillow/imageio/ffmpeg)
│   └── assets/                       # Screenshots and voice-over clips
├── unity-photon-chess-multiplayer/   # Standalone Photon PUN 2 chess scripts (Unity)
│   └── Scripts/
├── Jenkinsfile
└── README.md
```

> **Note:** `demo/DeployX-Demo.mp4` and `docs/DeployX-Full-Guide.html` are generated
> build outputs and are intentionally `.gitignore`d; regenerate them with
> `demo/build_video.py` and `docs/build_guide.py`.

---

## Tech Stack

| Category | Tools |
|---|---|
| **IaC** | Terraform `>= 1.11`, AWS provider `~> 6.0`, `terraform-aws-modules/vpc` 6.9, `terraform-aws-modules/eks` 21.30 |
| **Cloud** | AWS — VPC, EC2, EKS, ECR, IAM, S3, SSM, ELB, EBS |
| **Containers** | Docker, Kaniko, Amazon ECR |
| **Orchestration** | Kubernetes 1.36, EKS Managed Node Group, EBS CSI, IRSA |
| **CI/CD** | Jenkins, Git, SonarQube, Trivy |
| **Application** | Django 5.2, Gunicorn, WhiteNoise, SQLite |
| **Monitoring** | Prometheus, Grafana, Alertmanager (`kube-prometheus-stack`) on `gp2` |
| **Security** | IRSA, least-privilege RBAC, restricted Security Groups, IMDSv2, SSM without SSH, non-root containers, read-only root filesystem |

---

## Full Deployment — Step by Step

Follow the steps in order. Commands are shown for **bash**; PowerShell equivalents are noted where they differ.

### 0. Prerequisites

| Tool | Version |
|---|---|
| Terraform | `>= 1.11` (tested on 1.17.2) |
| AWS CLI | v2 |
| kubectl | compatible with 1.36 (±1 minor) |
| Python | 3.12 (local tests only) |
| Git | any recent version |
| AWS Profile | permissions to create VPC / EKS / IAM / EC2 / S3 / ECR |

```bash
git clone https://github.com/adel-elgohary/DeployX.git
cd DeployX
aws configure --profile tf-admin-exec    # or `aws login`
export AWS_PROFILE=tf-admin-exec
```

PowerShell:

```powershell
$env:AWS_PROFILE = "tf-admin-exec"
```

### 1. Create the remote-state bucket (once)

```bash
cd bootstrap
cp terraform.tfvars.example terraform.tfvars
terraform init
terraform plan
terraform apply
cd ..
```

This creates `devops27-tfstate-610699583602` with versioning, SSE, public-access block, and HTTPS-only access.

> The bucket name contains the account ID. If you use a different account, update `state_bucket_name` in `bootstrap/terraform.tfvars` **and** the `backend "s3"` block in `infra/providers.tf`.

### 2. Provision the infrastructure

```bash
cd infra
cp terraform.tfvars.example terraform.tfvars
```

Edit `terraform.tfvars`:

```hcl
aws_profile = "tf-admin-exec"
admin_cidr  = "YOUR.PUBLIC.IP/32"       # get it from https://checkip.amazonaws.com
additional_admin_cidrs = []             # add teammates' IPs if needed
```

Then:

```bash
terraform init
terraform plan -out=tfplan
terraform apply tfplan
cd ..
```

This creates/updates:

- VPC, subnets, NAT, and route tables.
- EKS 1.36 cluster + managed node group (2 × `t3.medium`).
- EBS CSI driver + IRSA role.
- ECR repositories `devops27/reddit-clone` and `devops27/flask-task-manager`.
- Jenkins EC2 (Ubuntu 22.04, Elastic IP, SSM, IAM instance profile) + SonarQube.
- IRSA role `devops27-jenkins-agent` with push/pull on both ECR repos.
- Jenkins security group (`8080`/`9000` from `admin_cidr` + `additional_admin_cidrs`, plus the VPC CIDR for EKS build agents).

> ⏱️ The apply takes roughly **15–20 minutes** (EKS control plane).
> ⚠️ **Never** run `apply` without reviewing `terraform plan`, and **never** run `destroy` or `replace` without approval.

### 3. Configure kubectl

```bash
terraform -chdir=infra output -raw configure_kubectl | bash
# PowerShell:
# terraform -chdir=infra output -raw configure_kubectl | Invoke-Expression
kubectl get nodes
```

### 4. Verify the default StorageClass

The SQLite PVC uses the cluster's default `gp2` StorageClass:

```bash
kubectl get storageclass gp2
```

The EBS CSI driver is already installed by Terraform (`aws_eks_addon.ebs_csi`).

### 5. Bind the IRSA role to the Jenkins agent ServiceAccount

```bash
kubectl apply -f infra/manifests/jenkins-agent-irsa-rbac.yaml
kubectl -n jenkins annotate serviceaccount jenkins \
  eks.amazonaws.com/role-arn="$(terraform -chdir=infra output -raw jenkins_agent_role_arn)" \
  --overwrite
```

> IRSA environment variables are injected when a Pod is created. Delete any
> currently running Jenkins agent pod so the next build starts a fresh one:
> `kubectl -n jenkins get pods` → `kubectl -n jenkins delete pod <agent-pod>`.

Verify from a new agent Pod later:

```bash
aws sts get-caller-identity
# arn:aws:sts::610699583602:assumed-role/devops27-jenkins-agent/...
aws ecr get-login-password --region us-east-1 >/dev/null && echo "ECR OK"
```

### 6. Create the namespace, RBAC, config, secret, and PVC

```bash
# Namespace + RBAC
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/rbac.yaml

# Runtime configuration (non-secret)
kubectl apply -f k8s/configmap.yaml

# Django secret key (generate a fresh one — never commit it)
kubectl -n deployx create secret generic readit-secrets \
  --from-literal=DJANGO_SECRET_KEY="$(openssl rand -base64 48)" \
  --dry-run=client -o yaml | kubectl apply -f -

# SQLite volume
kubectl apply -f k8s/pvc.yaml
kubectl -n deployx get pvc readit-data
```

PowerShell secret generation:

```powershell
$key = python -c "import secrets; print(secrets.token_urlsafe(50))"
kubectl -n deployx create secret generic readit-secrets `
  --from-literal=DJANGO_SECRET_KEY="$key" --dry-run=client -o yaml | kubectl apply -f -
```

### 7. Apply the application manifests

```bash
kubectl apply -k k8s/
kubectl -n deployx get deploy,svc,pods
```

At this point the Pod will be in `ImagePullBackOff` until the first image reaches ECR — that is expected. The `stable` tag does not exist yet; the first pipeline run creates it. The next steps build and push it.

### 8. Jenkins configuration

Get the Jenkins URL, open a shell through SSM (no SSH), and read the initial admin password:

```bash
terraform -chdir=infra output jenkins_url
terraform -chdir=infra output jenkins_ssm_command          # opens an SSM shell
# Run this inside the SSM session:
terraform -chdir=infra output -raw jenkins_initial_password_command
```

In Jenkins:

1. Install the suggested plugins plus **Kubernetes**, **Git**, and **Pipeline**.
2. **Manage Jenkins → Clouds → Add a Kubernetes cloud**:
   - Kubernetes URL: `https://kubernetes.default.svc` (in-cluster) or the cluster endpoint.
   - Kubernetes namespace: `jenkins`.
   - Credentials: the `jenkins` ServiceAccount (or a token).
   - Jenkins URL: `http://<jenkins-internal-ip>:8080`.
3. **Manage Jenkins → Tools** — configure JDK `jdk`, NodeJS `nodejs`, and Dependency-Check `DP-Check` (optional; the SonarQube scan uses its own container).
4. **SonarQube token** — in SonarQube go to **My Account → Security** and generate a token, then store it as a Kubernetes Secret in the agent namespace:
   ```bash
   kubectl -n jenkins create secret generic sonarqube-token --from-literal=token=<SONAR_TOKEN>
   ```
   The pipeline runs `sonar-scanner` from the `sonarsource/sonar-scanner-cli:5.0.1` container, so no Jenkins SonarQube plugin is required. Project settings live in `app/sonar-project.properties`.
5. Create a **Pipeline** job:
   - Definition: **Pipeline script from SCM**.
   - SCM: this GitHub repository.
   - Branch: `*/main`.
   - Script path: `Jenkinsfile`.
6. Trigger builds with **Build Now**, or enable the GitHub webhook / SCM polling so pushes to `main` start a build automatically.

> The agent Pod runs in the `jenkins` namespace with ServiceAccount `jenkins`. IRSA and the `deployx-deployer` RoleBinding both target that ServiceAccount.

### 9. Run the first build

Push a commit to `main`, or click **Build Now**. The pipeline will:

1. Run the Django tests.
2. Build `app/` with Kaniko.
3. Scan the image with Trivy.
4. Push `build-N` to `devops27/reddit-clone` and tag it `latest` + `stable`.
5. Run `kubectl set image deployment/readit django=...`.
6. Wait for rollout and call `/healthz/` inside the new Pod.

Watch it:

```bash
kubectl -n deployx get pods -w
kubectl -n deployx logs deploy/readit -f
```

### 10. Verify the public URL

```bash
kubectl -n deployx get ingress readit
# NAME     CLASS   HOSTS   ADDRESS                                                                    PORTS
# readit   alb     *       k8s-devops27sharedpub-....us-east-1.elb.amazonaws.com                     80

ALB="$(kubectl -n deployx get ingress readit -o jsonpath='{.status.loadBalancer.ingress[0].hostname}')"
curl "http://${ALB}/healthz/"
# {"status": "ok", "app": "readit"}
```

Open `http://<ALB>/` in a browser. The shared ALB can take **2–5 minutes** to register the new target group after the Ingress is created.

### 11. Verify Prometheus and Grafana

The monitoring stack is exposed through the same ALB:

```bash
curl "http://${ALB}/prometheus/-/healthy"      # Prometheus
curl -I "http://${ALB}/grafana/login"          # Grafana (302/200)
```

Open:

- **Prometheus:** `http://<ALB>/prometheus/`
- **Grafana:** `http://<ALB>/grafana/`

Grafana credentials are stored in the `grafana-admin-credentials` Secret:

```bash
kubectl -n monitoring get secret grafana-admin-credentials \
  -o jsonpath='{.data.admin-user}' | base64 -d; echo
kubectl -n monitoring get secret grafana-admin-credentials \
  -o jsonpath='{.data.admin-password}' | base64 -d; echo
```

Grafana ships with the **Readit Monitoring (Django)** dashboard
(`/grafana/d/webapp-monitoring/readit-monitoring-django`). It is delivered as a
sidecar ConfigMap (`k8s/monitoring/readit-dashboard-configmap.yaml`) and reads
real cAdvisor / kube-state-metrics series for the `deployx` namespace: replicas
ready, restarts, pod CPU/memory, network traffic, CPU throttling, and SQLite
volume usage.

Alertmanager is wired to a Telegram bot: `warning` and `critical` alerts are
delivered with `send_resolved`, while the always-firing `Watchdog` alert stays
on the silent `null` receiver. The effective config lives in the git-ignored
`k8s/monitoring/alertmanager-telegram.yaml` secret (`alertmanager-telegram-config`)
and is referenced from the Alertmanager CR via `spec.configSecret`. The
placeholder template and the exact commands are in `k8s/monitoring/README.md`.

To add app-level HTTP metrics (request rate, latency, status codes), install
`django-prometheus`, expose `/metrics`, and add a `ServiceMonitor` selecting
`app=readit` on port `http`.

### 12. Seed demo data (optional)

```bash
kubectl -n deployx exec deploy/readit -- python manage.py seed
# Demo users: ahmed, sara, mostafa, nour, omar, mariam — password: demo12345
```

Create an admin user:

```bash
kubectl -n deployx exec -it deploy/readit -- python manage.py createsuperuser
# then open http://<ALB>/admin/
```

---

## Kubernetes Operations

| Task | Command |
|---|---|
| Pods / Service / PVC | `kubectl -n deployx get pods,svc,pvc -o wide` |
| Logs | `kubectl -n deployx logs deploy/readit -f` |
| Rollout status | `kubectl -n deployx rollout status deploy/readit` |
| Rollback | `kubectl -n deployx rollout undo deploy/readit` |
| Restart | `kubectl -n deployx rollout restart deploy/readit` |
| Shell | `kubectl -n deployx exec -it deploy/readit -- sh` |
| Migrations | `kubectl -n deployx exec deploy/readit -- python manage.py migrate` |
| Seed data | `kubectl -n deployx exec deploy/readit -- python manage.py seed` |
| Django checks | `kubectl -n deployx exec deploy/readit -- python manage.py check --deploy` |
| RBAC check (agent) | `kubectl auth can-i patch deployments -n deployx` → `yes` |
| Secrets check (agent) | `kubectl auth can-i get secrets -n deployx` → `no` |

> ⚠️ `readit` runs **one replica** because SQLite lives on an EBS `ReadWriteOnce` volume. Scaling it to 2+ pods on different nodes causes a `Multi-Attach` error. For horizontal scaling, move to RDS/PostgreSQL first.

### Remove the legacy Flask workload (one-time migration)

If the cluster still runs the previous Flask demo, remove it after `readit` is healthy:

```bash
# Old Flask task manager in the deployx namespace
kubectl -n deployx delete deployment deployx-flask --ignore-not-found
kubectl -n deployx delete service deployx-flask --ignore-not-found

# Old Flask Reddit clone in the app namespace (if present)
kubectl -n app delete deployment webapp --ignore-not-found
kubectl -n app delete service webapp --ignore-not-found
```

The ECR repository `devops27/flask-task-manager` is kept for history and is no longer used by the pipeline.

---

## Run the App Locally

```bash
cd app
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed              # optional demo data
python manage.py createsuperuser   # optional
export DJANGO_DEBUG=true            # Windows: $env:DJANGO_DEBUG = "true"
python manage.py runserver         # http://127.0.0.1:8000
```

Tests:

```bash
python manage.py test
```

Local defaults are development-friendly: `DEBUG` defaults to `False` (set `DJANGO_DEBUG=true` for the dev server), `ALLOWED_HOSTS=localhost,127.0.0.1,testserver`, and a throwaway `SECRET_KEY`. Override with environment variables:

| Variable | Purpose | Example |
|---|---|---|
| `DJANGO_SECRET_KEY` | Signing key | long random string |
| `DJANGO_DEBUG` | Debug mode | `true` / `false` |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated hosts | `localhost,127.0.0.1` |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Comma-separated origins | `https://readit.example.com` |
| `SQLITE_PATH` | SQLite file path | `/data/db.sqlite3` |

---

## Security

| Control | Implementation |
|---|---|
| **No SSH** | Access via AWS Systems Manager Session Manager only |
| **Security Groups** | Jenkins (`8080`) and SonarQube (`9000`) open to `admin_cidr` + `additional_admin_cidrs`; `8080`/`9000` also allow the VPC CIDR so EKS build agents can reach the controller and SonarQube — `0.0.0.0/0` is rejected |
| **IRSA** | ECR access limited to `devops27/reddit-clone` and `devops27/flask-task-manager` only |
| **RBAC** | Jenkins agent can update `deployments` and read pods/logs in `deployx` — **no** Secrets |
| **Trivy Gate** | Blocks images with `HIGH`/`CRITICAL` findings |
| **ECR Scan on Push** | Automatic scan on every image push |
| **IMDSv2** | Enforced on the Jenkins EC2 (`http_tokens = required`) |
| **ECR Encryption** | AES256 |
| **State** | S3 encrypted + versioning + public-access block + native locking |
| **Container** | Non-root UID 1001, read-only root filesystem, all capabilities dropped, `RuntimeDefault` seccomp |
| **Secrets** | Django key injected from a Kubernetes Secret; never committed |

**Hardening notes for a real production environment:**

- Set `cluster_public_access_cidrs = [var.admin_cidr]` (the default is `0.0.0.0/0` for convenience in this lab).
- Replace `AmazonEKSClusterAdminPolicy` for the Jenkins EC2 role with a namespace-scoped access entry.
- Move SQLite to Amazon RDS for PostgreSQL and scale the Deployment horizontally.
- Add NetworkPolicies, a PodDisruptionBudget, and an HPA.
- Put CloudFront/WAF in front of the ALB and restrict `DJANGO_ALLOWED_HOSTS`.
- **Prometheus has no built-in authentication** — in a real environment, put it behind an authenticating proxy or keep it cluster-internal (Grafana can query it without exposing it).

---

## Cost

> Estimates for `us-east-1` — check AWS Pricing for the exact bill.

| Resource | Price/hour |
|---|---|
| EKS Control Plane | ~$0.10 |
| 2 × `t3.medium` (workers) | ~$0.083 |
| Jenkins `t3.medium` | ~$0.042 |
| NAT Gateway | ~$0.045 |
| ALB + EBS + Elastic IP | ~$0.03 |
| **Total** | **~$0.30/hour ≈ $7/day** |

> To reduce cost: stop the EC2 instances when idle, use `single_nat_gateway` (already enabled), and scale down the node group.

---

## Project Status

| Step | Result |
|---|---|
| `terraform validate` (bootstrap) | ✅ Success |
| `terraform validate` (infra) | ✅ Success |
| `terraform apply` for core infrastructure (VPC/EKS/Jenkins) | ✅ Done |
| ECR repositories (`reddit-clone` + legacy `flask-task-manager`) | ✅ Done |
| IRSA role `devops27-jenkins-agent` + ECR policy | ✅ Done |
| Jenkins security group restricted to admin CIDRs | ✅ Done |
| `gp2` StorageClass + EBS CSI Driver | ✅ Done |
| RBAC `deployx-deployer` scoped to `deployx` | ✅ Done |
| Readit Django app (models, views, tests, templates, static) | ✅ Done |
| Multi-stage Dockerfile + WhiteNoise + Gunicorn + migrations | ✅ Done |
| Kubernetes manifests (Deployment/Service/PVC/ConfigMap/Ingress) | ✅ Done |
| Shared ALB Ingress (`/`, `/grafana`, `/prometheus`) | ✅ Done |
| Prometheus + Grafana + Alertmanager (`kube-prometheus-stack`) | ✅ Done |
| Jenkins pipeline (tests → SonarQube → build → scan → push → deploy → health) | ✅ Done — build `#14` end-to-end |
| SonarQube analysis (`deployx-readit`) | ✅ Done — 970 ncloc, 0 bugs, 0 vulnerabilities, quality gate `OK` |
| `/healthz/` probes + ALB target-group health checks | ✅ Done |
| `terraform plan` after apply | ✅ No destructive changes — only in-place EKS addon version bumps (Jenkins AMI is pinned with `ignore_changes`) |

**Real pipeline run (Jenkins build #14):** tests passed → **SonarQube analysis succeeded** (`deployx-readit`: 970 ncloc, 0 bugs, 0 vulnerabilities, quality gate `OK`) → Kaniko built `build-14` → Trivy reported no HIGH/CRITICAL issues → image pushed and tagged `latest` + `stable` → deployed with `kubectl set image deployment/readit django=...` → rollout completed → smoke test `GET /healthz/` returned `{"status": "ok", "app": "readit"}`.

**Post-deploy verification (run once):**

```bash
kubectl -n deployx get deploy,svc,pvc,ingress
kubectl -n deployx get pods
ALB="$(kubectl -n deployx get ingress readit -o jsonpath='{.status.loadBalancer.ingress[0].hostname}')"
curl -fsS "http://${ALB}/healthz/" && echo " OK"
curl -fsS "http://${ALB}/prometheus/-/healthy" && echo " Prometheus OK"
curl -fsS -o /dev/null -w '%{http_code}\n' "http://${ALB}/grafana/login"
aws ecr describe-images --repository-name devops27/reddit-clone --region us-east-1 \
  --query 'sort_by(imageDetails,&imagePushedAt)[-1].[imageTags,imagePushedAt]' --output json
```

---

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| `ImagePullBackOff` on `readit` | The first pipeline build has not pushed an image yet, or IRSA cannot pull | Run the Jenkins job; check the agent's `aws sts get-caller-identity` |
| `Forbidden` in the Deploy stage | `k8s/rbac.yaml` not applied, or wrong ServiceAccount | `kubectl apply -f k8s/rbac.yaml`; confirm SA `jenkins` in namespace `jenkins` |
| `pod has unbound immediate PersistentVolumeClaims` | `gp2` StorageClass missing / EBS CSI not ready | `kubectl get sc gp2`; check `kubectl -n kube-system get pods -l app.kubernetes.io/name=aws-ebs-csi-driver` |
| `Multi-Attach error for volume` | Deployment scaled above 1 replica with an RWO volume | Keep `replicas: 1`, or migrate to RDS |
| `DisallowedHost` | `DJANGO_ALLOWED_HOSTS` does not include the ALB hostname | Set it to `*` (lab) or the exact hostname in `k8s/configmap.yaml` |
| `CSRF verification failed` | Accessing through a custom domain / proxy | Add the origin to `DJANGO_CSRF_TRUSTED_ORIGINS` |
| `502`/timeout from the ALB | Pod not ready, or target group still warming up | `kubectl -n deployx describe pod`; wait 2–5 minutes |
| ALB returns 404 for `/` | Ingress not reconciled or wrong path | `kubectl -n deployx describe ingress readit`; check the ALB controller logs |
| Trivy gate fails | Base image has `HIGH`/`CRITICAL` CVEs | Update the base image or add a justified `.trivyignore` |
| `crane push` denied | IRSA role not bound or missing ECR permissions | Re-annotate the SA; re-check `terraform -chdir=infra output jenkins_agent_role_arn` |

---

## Cleanup

In order (so the state bucket stays available until the end):

```bash
# 1) Remove Kubernetes resources that own the ALB rules / PVCs first
kubectl delete ingress -n deployx --all
kubectl delete svc --all -n deployx
kubectl delete pvc --all -n deployx
kubectl delete namespace deployx

# 2) Remove the monitoring stack (releases its PVCs)
helm uninstall monitoring -n monitoring

# 3) Destroy the infrastructure
cd infra
terraform destroy

# 4) Destroy the state bucket itself (optional)
cd ../bootstrap
terraform destroy
```

> ECR repositories are not deleted by `terraform destroy` if they contain images (`force_delete = false`). Empty them first if you really want to remove them, or set `force_delete = true` for a throwaway account.

---

## Team & Responsibilities

| Area | Responsibility |
|---|---|
| **Infrastructure as Code** | VPC / EKS / ECR / IAM / Jenkins / Remote State |
| **CI/CD** | `Jenkinsfile`, pipeline stages, Trivy/SonarQube gates, credentials |
| **Application** | Django code, tests, Dockerfile, image optimization |
| **Kubernetes** | Deployment / Service / ConfigMap / PVC / RBAC / Ingress |
| **Deployment** | `kubectl` + Kustomize for the Kubernetes resources, driven by the Jenkins pipeline |
| **Monitoring** | Prometheus / Grafana dashboards + alerts |

---

## Design Notes

- **Remote state:** S3 + `use_lockfile = true` (Terraform ≥ 1.11) — the DynamoDB lock table is deprecated.
- **Single NAT Gateway:** cheaper, but a single point of failure; use `one_nat_gateway_per_az = true` in production.
- **EKS 1.36:** a supported release; change it from `terraform.tfvars` if needed.
- **EBS CSI IRSA:** the role uses the cluster OIDC provider, not node role permissions.
- **Jenkins Agent IRSA:** push/pull on the specified ECR repositories only, and RBAC scoped to the `deployx` namespace. The RBAC lives only in `k8s/rbac.yaml` so there is no duplicate/stale copy under `infra/`.
- **SQLite + PVC:** simple and free, but single-replica only. PostgreSQL is the production path.
- **WhiteNoise:** serves collected static files directly from Gunicorn, so no Nginx sidecar is required.
- **Migrations:** run from the container entrypoint (`manage.py migrate`) before Gunicorn starts, against the mounted PVC.
- **Shared ALB Ingress:** a single internet-facing ALB (IngressGroup `devops27-shared-public`) serves Readit at `/` and monitoring at `/grafana` + `/prometheus`, instead of one ELB per Service. Lower `group.order` wins, so Grafana (`20`) and Prometheus (`30`) are matched before the app's catch-all `/` (`40`).
- **Monitoring:** `kube-prometheus-stack` (Prometheus, Alertmanager, Grafana, node-exporter, kube-state-metrics) is installed with Helm and persists to `gp2` volumes.
- **Do not** add Kubernetes resources to Terraform or `import` them — the separation between infrastructure and application is intentional.

---

<p align="center">
  <sub>DevOps-Project-27 · DeployX · Built with Terraform, Jenkins, Kubernetes, Django & AWS</sub>
</p>
