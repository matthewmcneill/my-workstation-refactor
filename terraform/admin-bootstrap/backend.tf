terraform {
  backend "gcs" {
    prefix = "admin-bootstrap"
  }
}
