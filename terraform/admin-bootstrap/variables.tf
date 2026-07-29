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

variable "tf_sa" {
  description = "Optional service account email to impersonate for Terraform provisioning. If empty, uses active caller credentials."
  type        = string
  default     = ""
}

