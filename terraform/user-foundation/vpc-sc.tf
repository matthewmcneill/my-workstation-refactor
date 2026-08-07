# VPC Service Controls — Service Perimeter protecting Vertex AI
# Only provisioned when enable_vpc_sc = true

data "google_project" "current" {
  project_id = var.project_id
}

resource "google_access_context_manager_service_perimeter" "vertex_ai" {
  count  = var.enable_vpc_sc ? 1 : 0
  parent = "accessPolicies/${local.access_policy_name}"
  name   = "accessPolicies/${local.access_policy_name}/servicePerimeters/${var.perimeter_name}"
  title  = var.perimeter_name

  status {
    resources           = ["projects/${data.google_project.current.number}"]
    restricted_services = ["aiplatform.googleapis.com"]
  }
}
