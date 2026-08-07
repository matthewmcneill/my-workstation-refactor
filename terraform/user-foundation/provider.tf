provider "google" {
  alias = "impersonation"
}

data "google_service_account_access_token" "default" {
  count                  = local.tf_sa != "" ? 1 : 0
  provider               = google.impersonation
  target_service_account = local.tf_sa
  scopes                 = ["cloud-platform"]
  lifetime               = "3600s"
}

provider "google" {
  project         = var.project_id
  region          = var.region
  access_token    = local.tf_sa != "" ? data.google_service_account_access_token.default[0].access_token : null
  request_timeout = "60s"
}

provider "google-beta" {
  project         = var.project_id
  region          = var.region
  access_token    = local.tf_sa != "" ? data.google_service_account_access_token.default[0].access_token : null
  request_timeout = "60s"
}