# Cross-stage variable propagation: admin-bootstrap → user-foundation
# Reads computed outputs (tf_sa, access_policy_name) from admin-bootstrap's
# remote state in GCS. User inputs (project_id, region, enable_vpc_sc) are
# entered directly — they don't need propagation.
#
# Pattern: terraform_remote_state (works cross-machine, no file transfer needed)

data "terraform_remote_state" "admin" {
  backend = "gcs"
  config = {
    bucket = "${var.project_id}-admin-tfstate"
  }
}

locals {
  # Computed values from admin-bootstrap (SA email, access policy name).
  # Falls back to variable defaults if admin state is unavailable.
  tf_sa              = try(data.terraform_remote_state.admin.outputs.terraform_sa_email, var.tf_sa)
  access_policy_name = try(data.terraform_remote_state.admin.outputs.access_policy_name, var.access_policy_name)
}
