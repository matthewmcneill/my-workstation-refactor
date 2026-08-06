variable "project_id" {
  description = "The Google Cloud project ID for your Cloud Workstation."
  type        = string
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

variable "artifact_registry_name" {
  description = "The name of the Artifact Registry repository."
  type        = string
  default     = "workstation-images"
}

variable "workstation_sa_name" {
  description = "The name of the service account used by the workstation."
  type        = string
  default     = "my-workstation-sa"
}

variable "workstation_name" {
  description = "The name of the workstation to create."
  type        = string
}

variable "workstation_display_name" {
  description = "The human-readable display name of the workstation."
  type        = string
  default     = "My Workstation"
}

variable "machine_type" {
  description = "The machine type for the Cloud Workstation."
  type        = string
  default     = "t2d-standard-4"
}

variable "workstation_disk_size" {
  description = "The size of the persistent disk attached to the workstation."
  type        = number
  default     = 100
}

variable "idle_timeout" {
  description = "The idle timeout in seconds after which the workstation will automatically stop."
  type        = number
  default     = 21600
}

variable "running_timeout" {
  description = "Maximum time in seconds a workstation can run continuously before auto-stop. Prevents cost blowout from workstations that never idle."
  type        = number
  default     = 43200 # 12 hours
}


variable "workstation_image" {
  description = "The container image to use for the workstation."
  type        = string
  default     = "us-central1-docker.pkg.dev/cloud-workstations-images/predefined/code-oss:latest"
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

