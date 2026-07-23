data "google_workstations_workstation_cluster" "default" {
  provider               = google-beta
  project                = var.project_id
  workstation_cluster_id = var.workstation_cluster_name
  location               = var.region
}

data "google_artifact_registry_repository" "registry" {
  project       = var.project_id
  location      = var.region
  repository_id = var.artifact_registry_name
}

data "google_service_account" "workstation_sa" {
  project    = var.project_id
  account_id = var.workstation_sa_name
}
