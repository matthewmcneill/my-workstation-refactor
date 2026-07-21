terraform {
  backend "gcs" {
    prefix = "user-workspace"
  }
}