output "cloudbuild_sa_email" {
  value       = google_service_account.my_workstation_builder_sa.email
  description = "The email address of the Cloud Build service account"
}

output "scheduler_sa_email" {
  value       = google_service_account.scheduler.email
  description = "The email address of the Cloud Scheduler service account"
}
