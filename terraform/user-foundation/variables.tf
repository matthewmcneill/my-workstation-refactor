variable "project_id" {
  description = "The Google Cloud project ID for your Cloud Workstation."
  type        = string
}

variable "artifact_registry_name" {
  description = "The name of the Artifact Registry repository."
  type        = string
  default     = "workstation-images"
}

variable "region" {
  description = "The Google Cloud region to deploy resources in."
  type        = string
  default     = "europe-west2"
}

variable "workstation_cluster_name" {
  description = "The name of the workstation cluster."
  type        = string
  default     = "my-workstation-cluster"
}

variable "tf_sa" {
  description = "Optional service account email to impersonate for Terraform provisioning. If empty, uses active caller credentials."
  type        = string
  default     = ""
}

