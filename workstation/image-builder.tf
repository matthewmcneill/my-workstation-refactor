
### Artifact Registry ###

resource "google_artifact_registry_repository" "repository" {
  location      = var.region
  repository_id = var.artifact_registry_name
  format        = "DOCKER"
  
  cleanup_policies {
    id     = "keep-minimum-versions"
    action = "KEEP"
    most_recent_versions {
      package_name_prefixes = ["my-workstation"]
      keep_count            = 5
    }
  }
}

### Service Account for Cloud Build ###

resource "google_service_account" "my_workstation_builder_sa" {
  account_id   = "my-workstation-cloudbuild-sa"
  display_name = "My Workstation Builder Service Account"
}

resource "google_project_iam_member" "my_workstation_builder_sa_artifactregistry_writer" {
  project = var.project_id
  role    = "roles/artifactregistry.writer"
  member  = "serviceAccount:${google_service_account.my_workstation_builder_sa.email}"
}

resource "google_project_iam_member" "my_workstation_builder_sa_cloudlogging_writer" {
  project = var.project_id
  role    = "roles/logging.logWriter"
  member  = "serviceAccount:${google_service_account.my_workstation_builder_sa.email}"
}

### Cloud Build Trigger ###

resource "google_cloudbuild_trigger" "build_trigger" {
  name     = "weekly-container-build"
  location = var.region

  repository_event_config {
      repository = var.gitlab_repository
      push {
        branch = "main"
      }
  }

  filename = "image/cloudbuild.yaml"
  #service_account = "projects/${var.project_id}/serviceAccounts/${google_service_account.my_workstation_builder_sa.email}"

  substitutions = {
    _IMAGE_NAME = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.repository.repository_id}/my-workstation"
  }

  depends_on = [
    google_project_iam_member.my_workstation_builder_sa_artifactregistry_writer,
  ]
}

### Cloud Scheduler ###

resource "google_service_account" "scheduler" {
  account_id   = "my-workstation-scheduler-sa"
  display_name = "My Workstation Builder Service Account for Cloud Scheduler to invoke Cloud Build"
}

resource "google_project_iam_member" "scheduler_cloud_build_invoker" {
  project = var.project_id
  role    = "roles/cloudbuild.builds.editor"
  member  = "serviceAccount:${google_service_account.scheduler.email}"
}

resource "google_cloud_scheduler_job" "weekly_build" {
  name             = "weekly-workstation-container-build"
  description      = "Trigger weekly build of my Cloud Workstation container image"
  schedule         = "0 0 * * 0" # Every Sunday at midnight
  time_zone        = "Etc/UTC"
  attempt_deadline = "320s"
  region           = var.region
  http_target {
    http_method = "POST"
    uri         = "https://cloudbuild.googleapis.com/v1/projects/${var.project_id}/locations/${var.region}/triggers/${google_cloudbuild_trigger.build_trigger.trigger_id}:run"

    oauth_token {
      service_account_email = google_service_account.scheduler.email
    }
  }

  depends_on = [
    google_project_iam_member.scheduler_cloud_build_invoker,
  ]
}