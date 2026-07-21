variable "project_id" {
  type        = string
  description = "The Google Cloud Project ID"
}

variable "region" {
  type        = string
  description = "The region to deploy resources in"
  default     = "us-central1"
}

variable "scheduler_region" {
  type        = string
  description = "The region to deploy Cloud Scheduler in"
  default     = "us-central1"
}

variable "artifact_registry_name" {
  type        = string
  description = "Name of the Artifact Registry repository"
}

variable "enable_build_trigger" {
  type        = bool
  description = "Enable the Cloud Build trigger for the workstation image"
  default     = true
}

variable "github_app_installation_id" {
  type        = string
  description = "GitHub App Installation ID for Cloud Build connection"
}

variable "github_repository_url" {
  type        = string
  description = "GitHub Repository URL for Cloud Build connection"
}

variable "github_branch" {
  type        = string
  description = "GitHub branch to trigger Cloud Build"
  default     = "main"
}
