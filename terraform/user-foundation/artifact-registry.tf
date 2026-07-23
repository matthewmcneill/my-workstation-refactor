#### Artifact Registry ####

resource "google_artifact_registry_repository" "repository" {
  location      = var.region
  repository_id = var.artifact_registry_name
  format        = "DOCKER"

  cleanup_policies {
    id     = "keep-minimum-versions"
    action = "KEEP"
    most_recent_versions {
      keep_count = 10
    }
  }
  depends_on = [google_project_service.service]
}
