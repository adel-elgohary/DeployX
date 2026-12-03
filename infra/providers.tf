terraform {
  required_version = ">= 1.11.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }

    kubernetes = {
      source  = "hashicorp/kubernetes"
      version = "~> 2.0"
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



# Kubernetes provider for the existing EKS cluster.
data "aws_eks_cluster" "deployx" {
  name = var.cluster_name
}

provider "kubernetes" {
  host                   = data.aws_eks_cluster.deployx.endpoint
  cluster_ca_certificate = base64decode(data.aws_eks_cluster.deployx.certificate_authority[0].data)

  exec {
    api_version = "client.authentication.k8s.io/v1beta1"
    command     = "aws"
    args = [
      "eks", "get-token",
      "--cluster-name", var.cluster_name,
      "--region", var.aws_region
    ]

    env = {
      AWS_PROFILE = var.aws_profile
    }
  }
}
