# Terraform-native variable propagation: admin-bootstrap → user-foundation
# Generates terraform.auto.tfvars in the downstream stage directory.
# Pattern: Cloud Foundation Fabric FAST (templatefile + local_file)

resource "local_file" "user_foundation_tfvars" {
  filename        = "${path.module}/../user-foundation/terraform.auto.tfvars"
  file_permission = "0644"
  content = templatefile("${path.module}/templates/user-foundation.auto.tfvars.tpl", {
    project_id         = var.project_id
    region             = var.region
    tf_sa              = google_service_account.terraform_sa.email
    enable_vpc_sc      = var.enable_vpc_sc
    access_policy_name = var.enable_vpc_sc ? google_access_context_manager_access_policy.policy[0].name : ""
  })
}
