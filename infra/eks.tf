module "eks" {
  source  = "terraform-aws-modules/eks/aws"
  version = "21.30.2"

  name               = var.cluster_name
  kubernetes_version = var.kubernetes_version

  vpc_id     = module.vpc.vpc_id
  subnet_ids = module.vpc.private_subnets

  endpoint_private_access      = true
  endpoint_public_access       = true
  endpoint_public_access_cidrs = var.cluster_public_access_cidrs

  enable_irsa                              = true
  enable_cluster_creator_admin_permissions = true

  # Core networking addons. The EBS CSI driver is installed separately in
  # addons.tf because it needs an IAM role created from the cluster OIDC provider.
  addons = {
    vpc-cni = {
      before_compute = true
    }
    kube-proxy = {}
    coredns    = {}
  }

  eks_managed_node_groups = {
    general = {
      name           = "${var.project_name}-ng"
      capacity_type  = "ON_DEMAND"
      ami_type       = "AL2023_x86_64_STANDARD"
      instance_types = var.node_instance_types
      disk_size      = 20

      min_size     = var.node_min_size
      desired_size = var.node_desired_size
      max_size     = var.node_max_size

      labels = {
        role = "general"
      }

      tags = {
        "k8s.io/cluster-autoscaler/enabled"             = "true"
        "k8s.io/cluster-autoscaler/${var.cluster_name}" = "owned"
      }
    }
  }

  # Give the Jenkins EC2 role cluster-admin access so the pipeline can talk to
  # the cluster with kubectl/argocd (EKS access entries, not aws-auth ConfigMap).
  access_entries = {
    jenkins = {
      principal_arn = aws_iam_role.jenkins.arn
      type          = "STANDARD"

      policy_associations = {
        cluster_admin = {
          policy_arn = "arn:${data.aws_partition.current.partition}:eks::aws:cluster-access-policy/AmazonEKSClusterAdminPolicy"
          access_scope = {
            type = "cluster"
          }
        }
      }
    }
  }

  tags = local.tags
}

# The EKS API hostname resolves to the private endpoint from inside the VPC.
# Allow the Jenkins instance (which lives in a public subnet) to reach it.
resource "aws_vpc_security_group_ingress_rule" "jenkins_to_eks" {
  security_group_id            = module.eks.cluster_security_group_id
  description                  = "Jenkins to EKS API (private endpoint)"
  ip_protocol                  = "tcp"
  from_port                    = 443
  to_port                      = 443
  referenced_security_group_id = aws_security_group.jenkins.id
}
