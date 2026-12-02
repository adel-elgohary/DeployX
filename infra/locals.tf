locals {
  tags = merge(
    {
      Project     = var.project_name
      Environment = "study"
      ManagedBy   = "Terraform"
      Component   = "infra"
    },
    var.tags,
  )

  azs = slice(data.aws_availability_zones.available.names, 0, var.az_count)
}
