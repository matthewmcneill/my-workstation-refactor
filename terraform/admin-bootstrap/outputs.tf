output "terraform_sa_email" {
  description = "Email of the Terraform provisioning service account for impersonation"
  value       = google_service_account.terraform_sa.email
}

