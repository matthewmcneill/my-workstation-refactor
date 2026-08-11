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

# required for headless/daemon Antigravity processes
resource "google_project_iam_member" "my_workstation_sa_aiplatform_user" {
  project = var.project_id
  role    = "roles/aiplatform.user"
  member  = "serviceAccount:${google_service_account.my_workstation_sa.email}"
}

# required to allow the user to SSH access
resource "google_service_account_iam_member" "my_workstation_sa_service_account_user" {
  service_account_id = google_service_account.my_workstation_sa.name
  role               = "roles/iam.serviceAccountUser"
  member             = "user:${var.workstation_user}"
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

resource "google_project_service_identity" "cloudbuild_sa" {
  provider = google-beta
  project  = var.project_id
  service  = "cloudbuild.googleapis.com"
}

resource "google_secret_manager_secret" "github_token_secret" {
  secret_id = "github-pat-secret"

  replication {
    auto {}
  }
}

resource "google_secret_manager_secret_iam_member" "secret_accessor" {
  secret_id = google_secret_manager_secret.github_token_secret.id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_project_service_identity.cloudbuild_sa.email}"
}

#### Grant Tenant User ability to manage IAM on their Workstations ####
resource "google_project_iam_member" "tenant_policy_admin" {
  project = var.project_id
  role    = "roles/workstations.admin"
  member  = "user:${var.workstation_user}"
}

#### Grant Tenant User AI Platform access for Antigravity 2.0 ####
resource "google_project_iam_member" "tenant_aiplatform_user" {
  project = var.project_id
  role    = "roles/aiplatform.user"
  member  = "user:${var.workstation_user}"
}

resource "google_project_iam_member" "tenant_cloudaicompanion_user" {
  project = var.project_id
  role    = "roles/cloudaicompanion.user"
  member  = "user:${var.workstation_user}"
}

resource "google_project_iam_member" "tenant_cloudaicompanion_codetools" {
  project = var.project_id
  role    = "roles/cloudaicompanion.codeToolsUser"
  member  = "user:${var.workstation_user}"
}

#### Grant Tenant User Gemini Enterprise admin access ####
resource "google_project_iam_member" "tenant_discoveryengine_admin" {
  project = var.project_id
  role    = "roles/discoveryengine.admin"
  member  = "user:${var.workstation_user}"
}

#### Grant Tenant User MCP tool access for Agent Platform ####
resource "google_project_iam_member" "tenant_mcp_tool_user" {
  project = var.project_id
  role    = "roles/mcp.toolUser"
  member  = "user:${var.workstation_user}"
}

#### Terraform Provisioning Service Account ####

resource "google_service_account" "terraform_sa" {
  account_id   = "terraform-provisioner-sa"
  display_name = "Terraform Infrastructure Provisioner Service Account"
}

# Allow tenant user / admin to impersonate the provisioning SA
resource "google_service_account_iam_member" "user_impersonate_tf_sa" {
  service_account_id = google_service_account.terraform_sa.name
  role               = "roles/iam.serviceAccountTokenCreator"
  member             = "user:${var.workstation_user}"
}

# Grant the provisioning SA the permissions required across foundation and workstation phases
resource "google_project_iam_member" "tf_sa_roles" {
  for_each = toset([
    "roles/workstations.admin",
    "roles/compute.networkAdmin",
    "roles/artifactregistry.admin",
    "roles/iam.serviceAccountAdmin",
    "roles/iam.serviceAccountUser",
    "roles/resourcemanager.projectIamAdmin",
    "roles/aiplatform.user",
    "roles/secretmanager.admin",
    "roles/accesscontextmanager.policyAdmin"
  ])
  project = var.project_id
  role    = each.key
  member  = "serviceAccount:${google_service_account.terraform_sa.email}"
}
