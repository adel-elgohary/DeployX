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

# -----------------------------------------------------------------------------
# ECR / Jenkins hand-off
# -----------------------------------------------------------------------------
output "ecr_repository_name" {
  description = "ECR repository name for the Readit (Django) image."
  value       = aws_ecr_repository.app.name
}

output "ecr_repository_url" {
  description = "Full ECR repository URL for the Readit (Django) image."
  value       = aws_ecr_repository.app.repository_url
}

output "ecr_registry" {
  description = "ECR registry host used by docker login."
  value       = split("/", aws_ecr_repository.app.repository_url)[0]
}

output "flask_task_manager_repository_name" {
  description = "ECR repository name for the DeployX Flask image."
  value       = aws_ecr_repository.flask_task_manager.name
}

output "flask_task_manager_repository_url" {
  description = "Full ECR repository URL used by Kaniko/crane to push the DeployX Flask image."
  value       = aws_ecr_repository.flask_task_manager.repository_url
}

output "deployx_namespace" {
  description = "Kubernetes namespace that hosts the Readit application."
  value       = "deployx"
}

output "deployx_deployment" {
  description = "Kubernetes Deployment updated by the Jenkins pipeline."
  value       = "readit"
}

output "jenkins_role_arn" {
  description = "IAM role attached to the Jenkins EC2 instance profile."
  value       = aws_iam_role.jenkins.arn
}

output "jenkins_agent_role_arn" {
  description = "IRSA role used by the Jenkins Kubernetes agent ServiceAccount."
  value       = aws_iam_role.jenkins_agent.arn
}

output "jenkins_agent_service_account_annotation" {
  description = "Command to bind the IRSA role to the jenkins ServiceAccount."
  value       = "kubectl -n jenkins annotate serviceaccount jenkins eks.amazonaws.com/role-arn=${aws_iam_role.jenkins_agent.arn} --overwrite"
}

output "jenkins_env" {
  description = "Values the Jenkins pipeline needs (read with: terraform output -json jenkins_env)."
  value = {
    AWS_REGION                 = var.aws_region
    AWS_ACCOUNT_ID             = data.aws_caller_identity.current.account_id
    ECR_REGISTRY               = split("/", aws_ecr_repository.app.repository_url)[0]
    ECR_REPOSITORY             = aws_ecr_repository.app.name
    ECR_REPOSITORY_URL         = aws_ecr_repository.app.repository_url
    DEPLOYX_ECR_REPOSITORY     = aws_ecr_repository.flask_task_manager.name
    DEPLOYX_ECR_REPOSITORY_URL = aws_ecr_repository.flask_task_manager.repository_url
    DEPLOYX_NAMESPACE          = "deployx"
    DEPLOYX_DEPLOYMENT         = "readit"
    DEPLOYX_CONTAINER          = "django"
    EKS_CLUSTER_NAME           = module.eks.cluster_name
    EKS_CLUSTER_ENDPOINT       = module.eks.cluster_endpoint
  }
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
  description = "Shell command to run inside an SSM session to read the initial Jenkins admin password."
  value       = "sudo cat /var/lib/jenkins/secrets/initialAdminPassword"
}
