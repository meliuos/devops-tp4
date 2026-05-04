output "namespace" {
  description = "Kubernetes namespace"
  value       = kubernetes_namespace.app.metadata[0].name
}

output "service_name" {
  description = "Kubernetes service name"
  value       = kubernetes_service.app.metadata[0].name
}

output "node_port" {
  description = "NodePort exposed"
  value       = kubernetes_service.app.spec[0].port[0].node_port
}

output "deployment_name" {
  description = "Kubernetes deployment name"
  value       = kubernetes_deployment.app.metadata[0].name
}

output "app_url" {
  description = "Application URL (NodePort)"
  value       = "http://<NODE_IP>:30080"
}
