# VPC Service Controls — Access Policy (org-level resource)
# Only provisioned when enable_vpc_sc = true
resource "google_access_context_manager_access_policy" "policy" {
  count  = var.enable_vpc_sc ? 1 : 0
  parent = startswith(var.organization_id, "organizations/") ? var.organization_id : "organizations/${var.organization_id}"
  title  = "Workstation VPC-SC Policy"
  scopes = ["projects/${var.project_number}"]
}
