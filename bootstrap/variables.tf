variable "project_name" {
  description = "Short project name used in tags and resource names."
  type        = string
  default     = "devops27"
}

variable "aws_region" {
  description = "AWS region for the Terraform state bucket."
  type        = string
  default     = "us-east-1"
}

variable "aws_profile" {
  description = "AWS CLI profile used by Terraform."
  type        = string
  default     = "terraform.test"
}

variable "state_bucket_name" {
  description = "Globally unique S3 bucket name for Terraform remote state."
  type        = string
}

variable "force_destroy_state_bucket" {
  description = "Allow `terraform destroy` to delete the state bucket even if it still contains objects."
  type        = bool
  default     = false
}
