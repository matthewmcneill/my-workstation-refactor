data "google_project" "project" {}

data "google_artifact_registry_repository" "repository" {
  location      = var.region
  repository_id = var.artifact_registry_name
}

#### Service Account for Cloud Build ####

resource "google_service_account" "my_workstation_builder_sa" {
  account_id   = "my-workstation-cloudbuild-sa"
  display_name = "My Workstation Builder Service Account"
}

resource "google_project_iam_member" "my_workstation_builder_sa_builder_role" {
  project = var.project_id
  role    = "roles/cloudbuild.builds.builder"
  member  = "serviceAccount:${google_service_account.my_workstation_builder_sa.email}"
}

#### Cloud Scheduler Service Account ####

resource "google_service_account" "scheduler" {
  account_id   = "my-workstation-scheduler-sa"
  display_name = "My Workstation Builder Service Account for Cloud Scheduler to invoke Cloud Build"
}

resource "google_project_iam_member" "scheduler_cloud_build_invoker" {
  project = var.project_id
  role    = "roles/cloudbuild.builds.editor"
  member  = "serviceAccount:${google_service_account.scheduler.email}"
}

resource "google_service_account_iam_binding" "impersonate-build-sa" {
  service_account_id = google_service_account.my_workstation_builder_sa.name
  role               = "roles/iam.serviceAccountUser"
  members = [
    "serviceAccount:${google_service_account.scheduler.email}",
  ]
}

#### Secret Manager for GitHub PAT ####

resource "google_secret_manager_secret" "github_token_secret" {
  secret_id = "github-pat-secret"
  
  replication {
    auto {}
  }
}

resource "google_secret_manager_secret_iam_member" "secret_accessor" {
  secret_id = google_secret_manager_secret.github_token_secret.id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:service-${data.google_project.project.number}@gcp-sa-cloudbuild.iam.gserviceaccount.com"
}

#### GitHub Connection for Cloud Build ####

resource "google_cloudbuildv2_connection" "github_connection" {
  count    = var.enable_build_trigger ? 1 : 0
  location = var.region
  name     = "my-workstation-github-conn"

  github_config {
    app_installation_id = var.github_app_installation_id
    authorizer_credential {
      oauth_token_secret_version = "projects/${var.project_id}/secrets/${google_secret_manager_secret.github_token_secret.secret_id}/versions/latest"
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

  filename = "custom-images/ce-workstation/image/cloudbuild.yaml"
  service_account = "projects/${var.project_id}/serviceAccounts/${google_service_account.my_workstation_builder_sa.email}"

  substitutions = {
    _IMAGE_NAME = "${var.region}-docker.pkg.dev/${var.project_id}/${data.google_artifact_registry_repository.repository.repository_id}/my-workstation"
  }
  
  depends_on = [
    google_project_iam_member.my_workstation_builder_sa_builder_role,
  ]
}

#### Cloud Scheduler ####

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
      service_account_email = google_service_account.scheduler.email
    }
  }
  
  depends_on = [
    google_project_iam_member.scheduler_cloud_build_invoker,
  ]
}
