provider "google" {
  project         = var.project_id
  region          = var.region
  request_timeout = "60s"
}

provider "google-beta" {
  project         = var.project_id
  region          = var.region
  request_timeout = "60s"
}