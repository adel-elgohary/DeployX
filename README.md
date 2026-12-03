# DeployX — Reddit Clone on AWS EKS

> **DevOps-Project-27** — an end-to-end delivery platform (CI/CD + Infrastructure as Code + Kubernetes) for a **Flask-based Reddit Clone** running securely on **Amazon EKS**.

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

## Table of Contents

1. [Overview](#overview)
2. [Architecture](#architecture)
3. [Components](#components)
4. [CI/CD Pipeline](#cicd-pipeline)
5. [Repository Structure](#repository-structure)
6. [Tech Stack](#tech-stack)
7. [Getting Started](#getting-started)
8. [Kubernetes Deployment](#kubernetes-deployment)
9. [Security](#security)
10. [Cost](#cost)
11. [Project Status](#project-status)
12. [Cleanup](#cleanup)
13. [Team & Responsibilities](#team--responsibilities)
14. [Additional Docs](#additional-docs)

---

## Overview

**DeployX** is a complete DevOps project that covers the application lifecycle from code to production:

- **Reddit Clone app** (Flask) running on Kubernetes in the `app` namespace, with an **Nginx** sidecar that handles reverse proxy and static assets.
- **Full infrastructure as code with Terraform** — VPC, EKS, ECR, IAM, and Jenkins — with Remote State on S3 and native locking (`use_lockfile`).
- **Jenkins CI/CD** on EC2 that builds images with **Kaniko** inside Kubernetes agent Pods, runs a **Trivy security scan** before push, then pushes to **Amazon ECR** and deploys to EKS.
- **Least-privilege access** — IRSA for the agent instead of the EC2 instance profile, plus RBAC scoped to the `app` namespace.
- **Monitoring** with Prometheus / Grafana, backed by a `gp3` StorageClass and the EBS CSI Driver.

> **Design principle:** Terraform manages **AWS infrastructure only**. Kubernetes application resources (Deployment / Service / ConfigMap) are managed by the pipelines and manifests — **not** Terraform, and they are never imported.

---

## Architecture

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

**Network layout:**

| Item | Details |
|---|---|
| VPC | `10.0.0.0/16` — 3 Availability Zones |
| Private Subnets | `10.0.1.0/24` → `10.0.3.0/24` (worker nodes) |
| Public Subnets | `10.0.101.0/24` → `10.0.103.0/24` (NAT + Jenkins) |
| NAT | Single gateway (cost optimization — use one per AZ in production) |
| EKS | Private + Public endpoint, PVCs via EBS CSI (IRSA) |

---

## Components

| Component | Description | Status |
|---|---|---|
| **VPC** | Isolated network with public/private subnets and a NAT Gateway | ✅ Created |
| **EKS** | Cluster `devops27-eks` — Kubernetes 1.36, node group `2 × t3.medium` (AL2023) | ✅ Created |
| **EBS CSI Driver** | IRSA role `devops27-ebs-csi` + `gp3` StorageClass | ✅ Created |
| **ECR** | `devops27/reddit-clone` (Scan on push + lifecycle keeps the last 10 images) | ✅ Existing |
| **ECR** | `devops27/flask-task-manager` (separate repository) | ⏸️ In plan |
| **Jenkins** | EC2 Ubuntu 22.04 + Elastic IP + SSM (no SSH) + IAM Instance Profile | ✅ Running |
| **IRSA for Jenkins Agent** | Role `devops27-jenkins-agent` bound to `system:serviceaccount:jenkins:jenkins` | ⏸️ In plan |
| **RBAC** | Role/RoleBinding scoped to the `app` namespace | ⏸️ In plan |
| **SonarQube** | Community Edition on Docker — port `9000` | ✅ Running |
| **Application** | `Deployment/webapp` (flask + nginx) + `LoadBalancer` Service | ✅ 2/2 Ready |
| **Monitoring** | Prometheus + Grafana on `gp3` | 🔧 Team-owned |
| **ArgoCD** | GitOps (CLI installed on Jenkins) | 🔧 In progress |

---

## CI/CD Pipeline

```text
┌──────────┐   ┌──────────────┐   ┌─────────────┐   ┌──────────────┐   ┌───────────┐   ┌────────────┐
│ Checkout │ → │ Build Image  │ → │ Trivy Scan  │ → │ Quality Gate │ → │ Push ECR  │ → │ Deploy EKS │
│  (Git)   │   │  (Kaniko)    │   │ HIGH/CRIT   │   │  0 critical  │   │           │   │ + Verify   │
└──────────┘   └──────────────┘   └─────────────┘   └──────────────┘   └───────────┘   └────────────┘
```

### Pipeline Stages

1. **Checkout** — pull the source code from GitHub.
2. **Build** — build the Docker image with **Kaniko** inside the agent Pod (no Docker daemon required).
3. **Security Scan** — **Trivy** scans the image before push; the gate fails on `HIGH` or `CRITICAL` findings.
4. **Push** — push the image to ECR using **IRSA** credentials (Push/Pull on the allowed repositories only).
   - Immutable tag: `build-${BUILD_NUMBER}` or `${GIT_COMMIT:0:7}` — never `latest` alone.
5. **Deploy** — `kubectl set image deployment/webapp flask=...` followed by `rollout status`.
6. **Verify** — smoke test on `GET /health` through the ELB.

### Rollback

```bash
kubectl -n app rollout undo deployment/webapp
```

### Where the Build Runs

The Jenkins controller runs on EC2, but **build, scan, and deploy** all run inside a **Kubernetes agent Pod** on EKS with the containers `kaniko`, `crane`, `kubectl`, `trivy`, and `jnlp`. That is why the Pod does **not** inherit the EC2 instance profile permissions — and why **IRSA** is required.

---

## Repository Structure

```text
.
├── bootstrap/                       # S3 bucket for Terraform Remote State
│   ├── main.tf
│   ├── providers.tf
│   ├── variables.tf
│   ├── outputs.tf
│   └── terraform.tfvars.example
├── infra/                           # Core infrastructure (VPC + EKS + ECR + Jenkins)
│   ├── providers.tf                 # S3 backend + AWS provider
│   ├── variables.tf
│   ├── locals.tf                    # tags + AZs
│   ├── data.tf                      # AMI + caller identity + AZs
│   ├── vpc.tf                       # VPC module (3 AZs + NAT)
│   ├── eks.tf                       # EKS + Managed Node Group + Access Entry
│   ├── addons.tf                    # EBS CSI Driver (IRSA)
│   ├── ecr.tf                       # ECR repos (reddit-clone + flask-task-manager)
│   ├── irsa-jenkins-agent.tf        # IRSA role for the Jenkins agent + ECR policy
│   ├── jenkins.tf                   # EC2 + EIP + IAM + Security Group
│   ├── outputs.tf
│   ├── terraform.tfvars.example
│   ├── templates/
│   │   └── jenkins-user-data.sh.tftpl
│   └── manifests/
│       ├── jenkins-agent-irsa-rbac.yaml  # SA annotation + least-privilege RBAC
│       └── storageclass-gp3.yaml         # StorageClass for Prometheus/Grafana
└── README.md
```

> **Important:** The application itself (`Dockerfile`, Flask code, Jenkinsfile, Deployment/Service manifests) is owned by the relevant team repositories/paths — it is not part of Terraform.

---

## Tech Stack

| Category | Tools |
|---|---|
| **IaC** | Terraform `>= 1.11`, AWS provider `~> 6.0`, `terraform-aws-modules/vpc` 6.9, `terraform-aws-modules/eks` 21.30 |
| **Cloud** | AWS — VPC, EC2, EKS, ECR, IAM, S3, SSM, ELB |
| **Containers** | Docker, Kaniko, Amazon ECR |
| **Orchestration** | Kubernetes 1.36, EKS Managed Node Group, EBS CSI, IRSA |
| **CI/CD** | Jenkins, Git, SonarQube, Trivy, ArgoCD CLI |
| **Application** | Flask (Python), Nginx |
| **Monitoring** | Prometheus, Grafana (`gp3` StorageClass) |
| **Security** | IRSA, RBAC Least Privilege, restricted Security Groups, IMDSv2, SSM without SSH |

---

## Getting Started

### Prerequisites

| Tool | Version |
|---|---|
| Terraform | `>= 1.11` (tested on 1.17.2) |
| AWS CLI | v2 |
| kubectl | compatible with 1.36 (±1 minor) |
| AWS Profile | permissions to create VPC / EKS / IAM / EC2 / S3 / ECR |

### a) Prepare the variable files

```bash
cp bootstrap/terraform.tfvars.example bootstrap/terraform.tfvars
cp infra/terraform.tfvars.example      infra/terraform.tfvars
```

Then set `aws_profile` and `admin_cidr` in `infra/terraform.tfvars` (and `additional_admin_cidrs` if more than one team IP is needed).

### b) Create the Remote State bucket

```bash
cd bootstrap
terraform init
terraform plan
terraform apply
```

This creates the `devops27-tfstate-610699583602` bucket with Versioning + SSE + Public Access Block + HTTPS-only access.

### c) Provision the infrastructure

```bash
cd ../infra
terraform init
terraform plan -out=tfplan
terraform apply tfplan
```

> ⏱️ The apply takes roughly **15–20 minutes** (EKS control plane).
> ⚠️ **Never** run `apply` without an explicit `terraform plan` review, and **never** run `destroy` or `replace` without approval.

### d) Set up Jenkins

```bash
terraform output jenkins_url
terraform output jenkins_ssm_command          # shell access via SSM (no SSH)
terraform output jenkins_initial_password_command
```

- Tools installed automatically on EC2: **Java 21, Jenkins, Docker, AWS CLI v2, kubectl, Terraform, Trivy, Node.js 22, ArgoCD CLI, SonarQube (`:9000`)**.
- Jenkins Tools configuration: JDK `jdk`, NodeJS `nodejs`, SonarQube Scanner `sonar-scanner`, Dependency-Check `DP-Check`.

### e) Configure kubectl

```bash
terraform output -raw configure_kubectl | Invoke-Expression   # PowerShell
# or
eval "$(terraform output -raw configure_kubectl)"             # bash
```

---

## Kubernetes Deployment

### Namespace and Deployment

| Item | Value |
|---|---|
| Namespace | `app` |
| Deployment | `webapp` — containers: `flask` (`:8000`) + `nginx` (`:80`) |
| Service | `webapp` — `LoadBalancer` — port `80` |
| Health endpoint | `GET /health` |
| Flask image | updated by the pipeline from ECR |
| Nginx sidecar | `nginx:1.27-alpine` (fixed) |

### StorageClass

```bash
kubectl apply -f infra/manifests/storageclass-gp3.yaml
```

### IRSA + RBAC for the Jenkins Agent

```bash
# 1) After applying the IRSA role
terraform -chdir=infra output -raw jenkins_agent_role_arn

# 2) Apply the annotation + RBAC
kubectl apply -f infra/manifests/jenkins-agent-irsa-rbac.yaml

# 3) Recreate the agent pod so it receives the IRSA environment variables
kubectl -n jenkins get pods
kubectl -n jenkins delete pod <agent-pod-name>
```

**Verify from inside a new Pod:**

```bash
aws sts get-caller-identity                     # assumed-role/devops27-jenkins-agent/...
aws ecr get-login-password --region us-east-1 >/dev/null && echo "ECR OK"
kubectl auth can-i patch deployments -n app     # yes
kubectl auth can-i get secrets -n app           # no
```

> ⚠️ The pod template must include an **AWS CLI** container, and the `/kaniko/.docker` volume must be **`emptyDir`** (not a Secret) so the ECR token can be written.
> Full YAML and steps: [`backups/IRSA-RBAC-HANDOFF.md`](backups/IRSA-RBAC-HANDOFF.md).

---

## Security

| Control | Implementation |
|---|---|
| **No SSH** | Access via AWS Systems Manager Session Manager only |
| **Security Groups** | Jenkins (`8080`) and SonarQube (`9000`) restricted to `admin_cidr` + `additional_admin_cidrs` — no `0.0.0.0/0` |
| **IRSA** | ECR access limited to `devops27/reddit-clone` and `devops27/flask-task-manager` only |
| **RBAC** | Jenkins agent can update the Deployment and read pods/logs — **no** Secrets or create/delete |
| **Trivy Gate** | Blocks images with `HIGH`/`CRITICAL` findings |
| **ECR Scan on Push** | Automatic scan on every image push |
| **IMDSv2** | Enforced on the Jenkins EC2 (`http_tokens = required`) |
| **ECR Encryption** | AES256 |
| **State** | S3 encrypted + Versioning + Public Access Block + native locking |

---

## Cost

> Estimates for `us-east-1` — check AWS Pricing for the exact bill.

| Resource | Price/hour |
|---|---|
| EKS Control Plane | ~$0.10 |
| 2 × `t3.medium` (workers) | ~$0.083 |
| Jenkins `t3.medium` | ~$0.042 |
| NAT Gateway | ~$0.045 |
| EBS + Elastic IP | ~$0.02 |
| **Total** | **~$0.29/hour ≈ $7/day** |

> To reduce cost: stop the EC2 instances when idle, use `single_nat_gateway` (already enabled), and scale down the node group.

---

## Project Status

| Step | Result |
|---|---|
| `terraform validate` (bootstrap) | ✅ Success |
| `terraform validate` (infra) | ✅ Success |
| `terraform apply` for core infrastructure (VPC/EKS/Jenkins) | ✅ Done |
| `webapp` deployment on EKS | ✅ 2/2 Ready |
| `terraform plan` for IRSA + ECR + SG | ⏸️ **4 to add / 1 to change / 0 to destroy** — awaiting explicit approval |

**Pending changes (no replace / no destroy):**

- `+` IRSA role `devops27-jenkins-agent` + ECR policy + attachment.
- `+` ECR repository `devops27/flask-task-manager`.
- `~` Jenkins Security Group — in-place only (remove `0.0.0.0/0`).

> Review `backups/plan-irsa-full.txt`, [`backups/TERRAFORM-REVIEW-REPORT.md`](backups/TERRAFORM-REVIEW-REPORT.md), and [`backups/IRSA-RBAC-HANDOFF.md`](backups/IRSA-RBAC-HANDOFF.md) before any apply.

---

## Cleanup

In order (so the state bucket stays available until the end):

```bash
# 1) Remove Kubernetes resources that create a LoadBalancer / PVC first
kubectl delete svc --all -n app
kubectl delete pvc --all -n app

# 2) Destroy the infrastructure
cd infra
terraform destroy

# 3) Destroy the state bucket itself (optional)
cd ../bootstrap
terraform destroy
```

---

## Team & Responsibilities

| Area | Responsibility |
|---|---|
| **Infrastructure as Code** | VPC / EKS / ECR / IAM / Jenkins / Remote State (this repository) |
| **CI/CD** | Jenkinsfile, pipeline stages, Trivy/SonarQube gates, credentials |
| **Application** | Flask code, Dockerfile, image optimization |
| **Kubernetes** | Deployment / Service / ConfigMap / Ingress manifests |
| **GitOps** | ArgoCD applications and cluster sync |
| **Monitoring** | Prometheus / Grafana dashboards + alerts |

---

## Additional Docs

| File | Content |
|---|---|
| [`backups/TERRAFORM-REVIEW-REPORT.md`](backups/TERRAFORM-REVIEW-REPORT.md) | State review + plans + risks |
| [`backups/IRSA-RBAC-HANDOFF.md`](backups/IRSA-RBAC-HANDOFF.md) | IRSA/RBAC details, steps, and YAML |
| [`backups/JENKINS-CICD-HANDOFF.md`](backups/JENKINS-CICD-HANDOFF.md) | CI/CD → ECR → EKS handoff |
| [`backups/plan-irsa-full.txt`](backups/plan-irsa-full.txt) | `terraform show` for the full plan |
| [`backups/plan-irsa-only.txt`](backups/plan-irsa-only.txt) | `terraform show` for the IRSA plan |
| [`backups/plan-ecr.txt`](backups/plan-ecr.txt) | `terraform show` for the new ECR repository plan |

---

## Design Notes

- **Remote State:** S3 + `use_lockfile = true` (Terraform ≥ 1.11) — the DynamoDB lock table is deprecated.
- **Single NAT Gateway:** cheaper, but a single point of failure; use `one_nat_gateway_per_az = true` in production.
- **EKS 1.36:** a supported release; change it from `terraform.tfvars` if needed.
- **EBS CSI IRSA:** the role uses the cluster OIDC provider, not node role permissions.
- **Jenkins Agent IRSA:** Push/Pull on the specified ECR repositories only, and RBAC scoped to the `app` namespace.
- **Do not** add Kubernetes resources to Terraform or `import` them — the separation between infrastructure and application is intentional.

---

<p align="center">
  <sub>DevOps-Project-27 · DeployX · Built with Terraform, Jenkins, Kubernetes & AWS</sub>
</p>
