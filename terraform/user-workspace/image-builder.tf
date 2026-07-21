
#### Artifact Registry ####

resource "google_artifact_registry_repository" "repository" {
  location      = var.region
  repository_id = var.artifact_registry_name
  format        = "DOCKER"
  
  cleanup_policies {
    id     = "keep-minimum-versions"
    action = "KEEP"
    most_recent_versions {
      keep_count            = 10
    }
  }
  depends_on = [ google_project_service.service ]
}



#### GitHub Connection for Cloud Build ####
resource "google_cloudbuildv2_connection" "github_connection" {
  count    = var.enable_build_trigger ? 1 : 0
  location = var.region
  name     = "my-workstation-github-conn"

  github_config {
    app_installation_id = var.github_app_installation_id
    authorizer_credential {
      oauth_token_secret_version = "projects/${var.project_id}/secrets/github-pat-secret/versions/latest"
    }
  }
}

resource "google_cloudbuildv2_repository" "my_repository" {
  count             = var.enable_build_trigger ? 1 : 0
  name              = "my-workstation-repo"
  parent_connection = google_cloudbuildv2_connection.github_connection[0].id
  remote_uri        = var.github_repository_url
}

#### Cloud Build Trigger ####

resource "google_cloudbuild_trigger" "build_trigger" {
  count    = var.enable_build_trigger ? 1 : 0
  name     = "weekly-container-build"
  location = var.region

  repository_event_config {
      repository = google_cloudbuildv2_repository.my_repository[0].id
      push {
        branch = "^${var.github_branch}$"
      }
  }

  filename = "image/cloudbuild.yaml"
  service_account = "projects/${var.project_id}/serviceAccounts/my-workstation-cloudbuild-sa@${var.project_id}.iam.gserviceaccount.com"

  substitutions = {
    _IMAGE_NAME = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.repository.repository_id}/my-workstation"
  }
}



resource "google_cloud_scheduler_job" "weekly_build" {
  count            = var.enable_build_trigger ? 1 : 0
  name             = "weekly-workstation-container-build"
  description      = "Trigger weekly build of my Cloud Workstation container image"
  schedule         = "0 0 * * 0" # Every Sunday at midnight
  time_zone        = "Etc/UTC"
  attempt_deadline = "320s"
  region           = var.scheduler_region
  http_target {
    http_method = "POST"
    uri         = "https://cloudbuild.googleapis.com/v1/projects/${var.project_id}/locations/${var.region}/triggers/${google_cloudbuild_trigger.build_trigger[0].trigger_id}:run"
    body        = base64encode("{\"source\": {\"branchName\": \"${var.github_branch}\"}}")
    headers     = {
      "Content-Type" = "application/json"
    }

    oauth_token {
      service_account_email = "my-workstation-scheduler-sa@${var.project_id}.iam.gserviceaccount.com"
    }
  }
}