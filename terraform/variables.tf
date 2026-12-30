variable "kubeconfig_path" {
  description = "Path to kubeconfig file"
  type        = string
  default     = "~/.kube/config"
}

variable "kube_context" {
  description = "Kubernetes context to use"
  type        = string
  default     = "minikube"
}

variable "namespace" {
  description = "Kubernetes namespace for the app"
  type        = string
  default     = "devops-tp4"
}

variable "environment" {
  description = "Deployment environment"
  type        = string
  default     = "production"
}

variable "app_image" {
  description = "Docker image for the application (name:tag)"
  type        = string
}

variable "app_version" {
  description = "Application version / build number"
  type        = string
  default     = "latest"
}

variable "replica_count" {
  description = "Number of pod replicas"
  type        = number
  default     = 2
}

variable "app_hostname" {
  description = "Hostname for the Ingress rule"
  type        = string
  default     = "tp4.local"
}

variable "image_pull_policy" {
  description = "Image pull policy. CI uses IfNotPresent because the image is loaded into the cluster, not pulled"
  type        = string
  default     = "Always"
}
