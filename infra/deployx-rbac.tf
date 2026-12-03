# Namespace dedicated to the DeployX application.
resource "kubernetes_namespace_v1" "deployx" {
  metadata {
    name = "deployx"

    labels = {
      "app.kubernetes.io/part-of" = "deployx"
      "managed-by"                = "terraform"
    }
  }
}

# Least-privilege permissions for Jenkins to deploy DeployX.
resource "kubernetes_role_v1" "deployx_deployer" {
  metadata {
    name      = "deployx-deployer"
    namespace = kubernetes_namespace_v1.deployx.metadata[0].name
  }

  rule {
    api_groups = ["apps"]
    resources  = ["deployments"]
    verbs      = ["get", "list", "watch", "patch", "update"]
  }

  rule {
    api_groups = ["apps"]
    resources  = ["replicasets"]
    verbs      = ["get", "list", "watch"]
  }

  rule {
    api_groups = [""]
    resources  = ["pods", "events"]
    verbs      = ["get", "list", "watch"]
  }

  rule {
    api_groups = [""]
    resources  = ["services"]
    verbs      = ["get", "list"]
  }
}

resource "kubernetes_role_binding_v1" "deployx_deployer" {
  metadata {
    name      = "deployx-deployer"
    namespace = kubernetes_namespace_v1.deployx.metadata[0].name
  }

  subject {
    kind      = "ServiceAccount"
    name      = "jenkins"
    namespace = "jenkins"
  }

  role_ref {
    api_group = "rbac.authorization.k8s.io"
    kind      = "Role"
    name      = kubernetes_role_v1.deployx_deployer.metadata[0].name
  }
}
