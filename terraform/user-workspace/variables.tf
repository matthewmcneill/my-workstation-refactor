
variable "project_id" {
  description = "The Google Cloud project ID for your Cloud Workstation."
  type        = string
}

variable "github_repository_url" {
  description = "The URL of your GitHub repository (e.g. https://github.com/my-org/my-repo.git)"
  type        = string
}

variable "github_app_installation_id" {
  description = "The Installation ID of the Google Cloud Build GitHub App"
  type        = number
  default     = 0
}


variable "github_branch" {
  description = "The branch to use for the build trigger."
  type        = string
  default     = "main"
}

variable "scheduler_region" {
  description = "The Google Cloud region to run Cloud Scheduler from."
  type        = string
  default     = "europe-west2"
}

variable "artifact_registry_name" {
  description = "The name of the Artifact Registry repository."
  type        = string
  default     = "my-workstation-image"
}

variable "workstation_user" {
  description = "The organisation user that will be granted access to the workstation."
  type        = string
}
variable "region" {
  description = "The Google Cloud region to deploy resources in."
  type        = string
  default     = "europe-west2"
}


variable "machine_type" {
  description = "The machine type for the Cloud Workstation."
  type        = string
  default     = "t2d-standard-4"
}

variable "idle_timeout" {
  description = "The idle timeout in seconds after which the workstation will automatically stop."
  type        = number
  default     = 21600
}

variable "workstation_disk_size" {
  description = "The size of the persistent disk attached to the workstation."
  type        = number
  default     = 100
}

variable "workstation_cluster_id" {
  description = "The ID of the workstation cluster provided by admin bootstrap."
  type        = string
}

variable "enable_build_trigger" {
  description = "Enable Cloud Build trigger and Scheduler job for image building"
  type        = bool
  default     = false
}

variable "workstation_image" {
  description = "The fallback container image to use for the workstation if enable_build_trigger is false."
  type        = string
  default     = "europe-west2-docker.pkg.dev/cloud-workstations-images/predefined/code-oss:latest"
}
