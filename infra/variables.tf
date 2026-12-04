variable "project_name" {
  description = "Short project name used in tags and resource names."
  type        = string
  default     = "devops27"
}

variable "aws_region" {
  description = "AWS region for all resources."
  type        = string
  default     = "us-east-1"
}

variable "aws_profile" {
  description = "AWS CLI profile used by the AWS provider. Keep it identical to the identity that owns the remote state."
  type        = string
  default     = "default"
}

# -----------------------------------------------------------------------------
# VPC
# -----------------------------------------------------------------------------
variable "vpc_cidr" {
  description = "CIDR block for the VPC."
  type        = string
  default     = "10.0.0.0/16"
}

variable "az_count" {
  description = "Number of availability zones to use (EKS control plane needs at least 2)."
  type        = number
  default     = 3
}

variable "private_subnets" {
  description = "Private subnet CIDRs (EKS worker nodes live here)."
  type        = list(string)
  default     = ["10.0.1.0/24", "10.0.2.0/24", "10.0.3.0/24"]
}

variable "public_subnets" {
  description = "Public subnet CIDRs (NAT gateway and Jenkins live here)."
  type        = list(string)
  default     = ["10.0.101.0/24", "10.0.102.0/24", "10.0.103.0/24"]
}

# -----------------------------------------------------------------------------
# EKS
# -----------------------------------------------------------------------------
variable "cluster_name" {
  description = "Name of the EKS cluster."
  type        = string
  default     = "devops27-eks"
}

variable "kubernetes_version" {
  description = "EKS Kubernetes version."
  type        = string
  default     = "1.36"
}

variable "cluster_public_access_cidrs" {
  description = "CIDRs allowed to reach the public EKS API endpoint. Restrict this in real environments."
  type        = list(string)
  default     = ["0.0.0.0/0"]
}

variable "node_instance_types" {
  description = "Instance types for the managed node group."
  type        = list(string)
  default     = ["t3.medium"]
}

variable "node_desired_size" {
  description = "Desired number of worker nodes."
  type        = number
  default     = 2
}

variable "node_min_size" {
  description = "Minimum number of worker nodes."
  type        = number
  default     = 1
}

variable "node_max_size" {
  description = "Maximum number of worker nodes."
  type        = number
  default     = 3
}

# -----------------------------------------------------------------------------
# Jenkins EC2
# -----------------------------------------------------------------------------
variable "jenkins_instance_type" {
  description = "Instance type for the Jenkins server."
  type        = string
  default     = "t3.medium"
}

variable "jenkins_volume_size" {
  description = "Root EBS volume size (GB) for the Jenkins server."
  type        = number
  default     = 30
}

variable "admin_cidr" {
  description = "Your public IP in CIDR form (e.g. 203.0.113.10/32) allowed to reach Jenkins and SonarQube."
  type        = string

  validation {
    condition     = can(cidrhost(var.admin_cidr, 0)) && var.admin_cidr != "0.0.0.0/0"
    error_message = "admin_cidr must be a valid CIDR and must not be 0.0.0.0/0."
  }
}

variable "additional_admin_cidrs" {
  description = "Extra public CIDRs (e.g. team members' IPs) allowed to reach Jenkins and SonarQube. Never use 0.0.0.0/0."
  type        = list(string)
  default     = []

  validation {
    condition = alltrue([
      for cidr in var.additional_admin_cidrs : can(cidrhost(cidr, 0)) && cidr != "0.0.0.0/0"
    ])
    error_message = "Each additional_admin_cidrs entry must be a valid CIDR and must not be 0.0.0.0/0."
  }
}

variable "tags" {
  description = "Extra tags merged into the default tags."
  type        = map(string)
  default     = {}
}
