#### Grant Tenant User ability to manage Network ####
resource "google_project_iam_member" "tenant_network_admin" {
  project = var.project_id
  role    = "roles/compute.networkAdmin"
  member  = "user:${var.workstation_user}"
}
