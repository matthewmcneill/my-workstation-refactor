# VPC Service Controls — Access Policy (org-level resource)
# Only provisioned when enable_vpc_sc = true

data "google_project" "current" {
  project_id = var.project_id
}

resource "google_access_context_manager_access_policy" "policy" {
  count  = var.enable_vpc_sc ? 1 : 0
  parent = startswith(var.organization_id, "organizations/") ? var.organization_id : "organizations/${var.organization_id}"
  title  = "Workstation VPC-SC Policy"
  scopes = ["projects/${data.google_project.current.number}"]
}

# Grant tenant user org-level ACM permissions so user-foundation can create service perimeters
resource "google_organization_iam_member" "tenant_acm_admin" {
  count  = var.enable_vpc_sc ? 1 : 0
  org_id = trimprefix(var.organization_id, "organizations/")
  role   = "roles/accesscontextmanager.policyAdmin"
  member = "user:${var.workstation_user}"
}
