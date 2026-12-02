output "aws_account_id" {
  description = "AWS account ID."
  value       = data.aws_caller_identity.current.account_id
}

output "region" {
  description = "AWS region."
  value       = var.aws_region
}

output "vpc_id" {
  description = "VPC ID."
  value       = module.vpc.vpc_id
}

output "cluster_name" {
  description = "EKS cluster name."
  value       = module.eks.cluster_name
}

output "cluster_endpoint" {
  description = "EKS cluster API endpoint."
  value       = module.eks.cluster_endpoint
}

output "cluster_version" {
  description = "EKS Kubernetes version."
  value       = module.eks.cluster_version
}

output "cluster_oidc_provider_arn" {
  description = "OIDC provider ARN used by IRSA roles."
  value       = module.eks.oidc_provider_arn
}

output "ebs_csi_role_arn" {
  description = "IAM role used by the EBS CSI driver."
  value       = aws_iam_role.ebs_csi.arn
}

output "configure_kubectl" {
  description = "Command to configure kubectl locally."
  value       = "aws eks update-kubeconfig --name ${module.eks.cluster_name} --region ${var.aws_region} --profile ${var.aws_profile}"
}

output "jenkins_instance_id" {
  description = "Jenkins EC2 instance ID."
  value       = aws_instance.jenkins.id
}

output "jenkins_public_ip" {
  description = "Elastic IP of the Jenkins server."
  value       = aws_eip.jenkins.public_ip
}

output "jenkins_url" {
  description = "Jenkins web UI."
  value       = "http://${aws_eip.jenkins.public_ip}:8080"
}

output "sonarqube_url" {
  description = "SonarQube web UI."
  value       = "http://${aws_eip.jenkins.public_ip}:9000"
}

output "jenkins_ssm_command" {
  description = "Open a shell on the Jenkins server without SSH."
  value       = "aws ssm start-session --target ${aws_instance.jenkins.id} --region ${var.aws_region} --profile ${var.aws_profile}"
}

output "jenkins_initial_password_command" {
  description = "Command to read the initial Jenkins admin password (via SSM)."
  value       = "sudo cat /var/lib/jenkins/secrets/initialAdminPassword"
}
