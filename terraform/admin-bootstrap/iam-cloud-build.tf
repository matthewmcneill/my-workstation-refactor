#### Grant Tenant User ability to manage Cloud Build/Scheduler/Secret Manager ####
resource "google_project_iam_member" "tenant_cloudbuild_connection_admin" {
  project = var.project_id
  role    = "roles/cloudbuild.connectionAdmin"
  member  = "user:${var.workstation_user}"
}

resource "google_project_iam_member" "tenant_cloudbuild_editor" {
  project = var.project_id
  role    = "roles/cloudbuild.builds.editor"
  member  = "user:${var.workstation_user}"
}

resource "google_project_iam_member" "tenant_cloudscheduler_admin" {
  project = var.project_id
  role    = "roles/cloudscheduler.admin"
  member  = "user:${var.workstation_user}"
}

resource "google_project_iam_member" "tenant_secretmanager_admin" {
  project = var.project_id
  role    = "roles/secretmanager.admin"
  member  = "user:${var.workstation_user}"
}

resource "google_project_iam_member" "tenant_service_account_admin" {
  project = var.project_id
  role    = "roles/iam.serviceAccountAdmin"
  member  = "user:${var.workstation_user}"
}

resource "google_project_iam_member" "tenant_service_account_user" {
  project = var.project_id
  role    = "roles/iam.serviceAccountUser"
  member  = "user:${var.workstation_user}"
}
