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

variable "enable_vpc_sc" {
  description = "Enable VPC Service Controls perimeter for Vertex AI."
  type        = bool
  default     = false
}

variable "access_policy_name" {
  description = "Access Policy name from admin-bootstrap output. Required when enable_vpc_sc = true."
  type        = string
  default     = ""
}

variable "project_number" {
  description = "GCP Project Number (numeric). Required when enable_vpc_sc = true."
  type        = string
  default     = ""
}

variable "perimeter_name" {
  description = "Name of the VPC SC service perimeter."
  type        = string
  default     = "vertex-ai-perimeter"
}
