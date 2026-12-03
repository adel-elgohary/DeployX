terraform {
  required_version = ">= 1.11.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }

  # Remote state, created by ../bootstrap.
  # S3 native locking (use_lockfile) replaces the old DynamoDB lock table.
  backend "s3" {
    bucket       = "devops27-tfstate-610699583602"
    key          = "infra/terraform.tfstate"
    region       = "us-east-1"
    encrypt      = true
    use_lockfile = true
  }
}

provider "aws" {
  region  = var.aws_region
  profile = var.aws_profile

  default_tags {
    tags = local.tags
  }
}



# Kubernetes workloads (namespace, Deployment, Service, RBAC) are applied from
# the k8s/ directory with `kubectl apply -k k8s/`. Terraform intentionally only
# manages AWS infrastructure; it does not own or import Kubernetes objects.
