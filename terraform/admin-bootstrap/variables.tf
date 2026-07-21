variable "project_id" {
  description = "The Google Cloud project ID for your Cloud Workstation."
  type        = string
}

variable "region" {
  description = "The Google Cloud region to deploy resources in."
  type        = string
  default     = "europe-west2"
}

variable "workstation_user" {
  description = "The organisation user that will be granted access to the workstation."
  type        = string
}

variable "artifact_registry_name" {
  description = "The name of the Artifact Registry repository."
  type        = string
  default     = "my-workstation-image"
}
