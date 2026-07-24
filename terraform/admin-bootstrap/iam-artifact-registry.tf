#### Grant Tenant User ability to manage Artifact Registry ####
resource "google_project_iam_member" "tenant_artifact_registry_admin" {
  project = var.project_id
  role    = "roles/artifactregistry.admin"
  member  = "user:${var.workstation_user}"
}
