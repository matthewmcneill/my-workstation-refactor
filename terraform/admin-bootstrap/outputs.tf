output "terraform_sa_email" {
  description = "Email of the Terraform provisioning service account for impersonation"
  value       = google_service_account.terraform_sa.email
}

output "access_policy_name" {
  description = "Access Policy name for VPC-SC (empty if VPC-SC disabled)"
  value       = var.enable_vpc_sc ? google_access_context_manager_access_policy.policy[0].name : ""
}
