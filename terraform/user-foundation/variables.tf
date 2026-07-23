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

variable "region" {
  description = "The Google Cloud region to deploy resources in."
  type        = string
  default     = "europe-west2"
}

variable "enable_build_trigger" {
  description = "Enable Cloud Build trigger and Scheduler job for image building"
  type        = bool
  default     = false
}
