# -----------------------------------------------------------------------------
# Jenkins server
# -----------------------------------------------------------------------------
data "aws_iam_policy_document" "jenkins_assume" {
  statement {
    effect  = "Allow"
    actions = ["sts:AssumeRole"]

    principals {
      type        = "Service"
      identifiers = ["ec2.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "jenkins" {
  name               = "${var.project_name}-jenkins"
  assume_role_policy = data.aws_iam_policy_document.jenkins_assume.json
}

# Lets you open a shell through AWS Systems Manager (no SSH port needed).
resource "aws_iam_role_policy_attachment" "jenkins_ssm" {
  role       = aws_iam_role.jenkins.name
  policy_arn = "arn:${data.aws_partition.current.partition}:iam::aws:policy/AmazonSSMManagedInstanceCore"
}

# Push/pull images from Amazon ECR.
resource "aws_iam_role_policy_attachment" "jenkins_ecr" {
  role       = aws_iam_role.jenkins.name
  policy_arn = "arn:${data.aws_partition.current.partition}:iam::aws:policy/AmazonEC2ContainerRegistryPowerUser"
}

data "aws_iam_policy_document" "jenkins_eks" {
  statement {
    sid    = "EKSClusterAccess"
    effect = "Allow"

    actions = [
      "eks:DescribeCluster",
      "eks:ListClusters",
      "eks:AccessKubernetesApi",
    ]

    resources = ["*"]
  }
}

resource "aws_iam_role_policy" "jenkins_eks" {
  name   = "${var.project_name}-jenkins-eks"
  role   = aws_iam_role.jenkins.id
  policy = data.aws_iam_policy_document.jenkins_eks.json
}

resource "aws_iam_instance_profile" "jenkins" {
  name = "${var.project_name}-jenkins"
  role = aws_iam_role.jenkins.name
}

resource "aws_security_group" "jenkins" {
  name_prefix = "${var.project_name}-jenkins-"
  description = "Jenkins and SonarQube access"
  vpc_id      = module.vpc.vpc_id

  ingress {
    description = "Jenkins web UI"
    from_port   = 8080
    to_port     = 8080
    protocol    = "tcp"
    cidr_blocks = concat([var.admin_cidr], var.additional_admin_cidrs)
  }

  ingress {
    description = "Jenkins agents from EKS pods (JNLP over web)"
    from_port   = 8080
    to_port     = 8080
    protocol    = "tcp"
    cidr_blocks = [module.vpc.vpc_cidr_block]
  }

  ingress {
    description = "SonarQube"
    from_port   = 9000
    to_port     = 9000
    protocol    = "tcp"
    cidr_blocks = concat([var.admin_cidr], var.additional_admin_cidrs)
  }

  ingress {
    description = "SonarQube from EKS build agents"
    from_port   = 9000
    to_port     = 9000
    protocol    = "tcp"
    cidr_blocks = [module.vpc.vpc_cidr_block]
  }

  egress {
    description = "All outbound"
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = {
    Name = "${var.project_name}-jenkins-sg"
  }

  lifecycle {
    create_before_destroy = true
  }
}

resource "aws_instance" "jenkins" {
  ami                    = data.aws_ami.ubuntu.id
  instance_type          = var.jenkins_instance_type
  subnet_id              = module.vpc.public_subnets[0]
  vpc_security_group_ids = [aws_security_group.jenkins.id]
  iam_instance_profile   = aws_iam_instance_profile.jenkins.name

  user_data_replace_on_change = true
  user_data = templatefile("${path.module}/templates/jenkins-user-data.sh.tftpl", {
    aws_region   = var.aws_region
    cluster_name = var.cluster_name
    project_name = var.project_name
  })

  root_block_device {
    volume_size = var.jenkins_volume_size
    volume_type = "gp3"
    encrypted   = true
  }

  metadata_options {
    http_endpoint               = "enabled"
    http_tokens                 = "required"
    http_put_response_hop_limit = 2
  }

  tags = {
    Name = "${var.project_name}-jenkins"
  }

  # Pin the deployed AMI: data.aws_ami.ubuntu is most_recent, so a newly
  # published Canonical image would otherwise force a destroy/recreate of
  # Jenkins (wiping jobs and build history). Bump the AMI deliberately.
  lifecycle {
    ignore_changes = [ami]
  }
}

resource "aws_eip" "jenkins" {
  domain = "vpc"

  tags = {
    Name = "${var.project_name}-jenkins-eip"
  }
}

resource "aws_eip_association" "jenkins" {
  instance_id   = aws_instance.jenkins.id
  allocation_id = aws_eip.jenkins.id
}
