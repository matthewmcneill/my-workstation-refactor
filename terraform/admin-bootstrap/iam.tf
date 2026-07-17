#### Service account for the workstation ####

resource "google_service_account" "my_workstation_sa" {
  account_id   = "my-workstation-sa"
  display_name = "My Workstation Service Account"
}

# required to allow pulling of the custom image
resource "google_project_iam_member" "my_workstation_sa_artifactregistry_reader" {
  project = var.project_id
  role    = "roles/artifactregistry.reader"
  member  = "serviceAccount:${google_service_account.my_workstation_sa.email}"
}

resource "google_project_iam_member" "my_workstation_sa_logging_writer" {
  project = var.project_id
  role    = "roles/logging.logWriter"
  member  = "serviceAccount:${google_service_account.my_workstation_sa.email}"
}

resource "google_project_iam_member" "my_workstation_sa_metric_writer" {
  project = var.project_id
  role    = "roles/monitoring.metricWriter"
  member  = "serviceAccount:${google_service_account.my_workstation_sa.email}"
}

# required to allow the user to SSH access
resource "google_service_account_iam_member" "my_workstation_sa_service_account_user" {
  service_account_id = google_service_account.my_workstation_sa.name
  role               = "roles/iam.serviceAccountUser"
  member             = "user:${var.workstation_user}"
}
