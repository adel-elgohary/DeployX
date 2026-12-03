# -----------------------------------------------------------------------------
# IRSA for the Jenkins Kubernetes agent
#
# The Jenkins controller runs on EC2 and uses the devops27-jenkins instance
# profile. Kaniko / Trivy / kubectl, however, run inside an agent Pod on EKS,
# so the Pod does NOT inherit the EC2 instance profile. This role is assumed
# by the `jenkins` ServiceAccount in the `jenkins` namespace through IRSA.
#
# Scope: push/pull only to the project's ECR repositories
# (devops27/reddit-clone and devops27/flask-task-manager).
# -----------------------------------------------------------------------------
data "aws_iam_policy_document" "jenkins_agent_assume" {
  statement {
    sid     = "AllowJenkinsAgentServiceAccount"
    effect  = "Allow"
    actions = ["sts:AssumeRoleWithWebIdentity"]

    principals {
      type        = "Federated"
      identifiers = [module.eks.oidc_provider_arn]
    }

    condition {
      test     = "StringEquals"
      variable = "${replace(module.eks.cluster_oidc_issuer_url, "https://", "")}:aud"
      values   = ["sts.amazonaws.com"]
    }

    condition {
      test     = "StringEquals"
      variable = "${replace(module.eks.cluster_oidc_issuer_url, "https://", "")}:sub"
      values   = ["system:serviceaccount:jenkins:jenkins"]
    }
  }
}

resource "aws_iam_role" "jenkins_agent" {
  name               = "${var.project_name}-jenkins-agent"
  description        = "IRSA role for the Jenkins Kubernetes agent (Kaniko push to ECR)."
  assume_role_policy = data.aws_iam_policy_document.jenkins_agent_assume.json
}

data "aws_iam_policy_document" "jenkins_agent_ecr_push" {
  # GetAuthorizationToken does not support resource-level permissions.
  # It only returns a registry token; repo access is still enforced below.
  statement {
    sid       = "EcrGetAuthorizationToken"
    effect    = "Allow"
    actions   = ["ecr:GetAuthorizationToken"]
    resources = ["*"]
  }

  statement {
    sid    = "EcrRepositoryPushPull"
    effect = "Allow"

    actions = [
      "ecr:BatchCheckLayerAvailability",
      "ecr:InitiateLayerUpload",
      "ecr:UploadLayerPart",
      "ecr:CompleteLayerUpload",
      "ecr:PutImage",
      "ecr:BatchGetImage",
      "ecr:GetDownloadUrlForLayer",
      "ecr:DescribeImages",
      "ecr:DescribeRepositories",
      "ecr:ListImages",
    ]

    resources = [
      aws_ecr_repository.app.arn,
      aws_ecr_repository.flask_task_manager.arn,
    ]
  }
}

resource "aws_iam_policy" "jenkins_agent_ecr_push" {
  name        = "${var.project_name}-jenkins-agent-ecr-push"
  description = "Push/pull access to the ${aws_ecr_repository.app.name} and ${aws_ecr_repository.flask_task_manager.name} ECR repositories only."
  policy      = data.aws_iam_policy_document.jenkins_agent_ecr_push.json
}

resource "aws_iam_role_policy_attachment" "jenkins_agent_ecr_push" {
  role       = aws_iam_role.jenkins_agent.name
  policy_arn = aws_iam_policy.jenkins_agent_ecr_push.arn
}
