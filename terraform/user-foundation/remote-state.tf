# Cross-stage variable propagation: admin-bootstrap → user-foundation
# Reads computed outputs (tf_sa, access_policy_name) from admin-bootstrap's
# remote state in GCS. User inputs (project_id, region, enable_vpc_sc) are
# entered directly — they don't need propagation.
#
# Pattern: terraform_remote_state (works cross-machine, no file transfer needed)
#
# NOTE on tf_sa: Provider config can't depend on data sources (circular).
# var.tf_sa is used directly in provider.tf for SA impersonation (if set).
# local.tf_sa from remote state is used ONLY in outputs (to propagate to
# the workstation stage via its own terraform_remote_state).

data "terraform_remote_state" "admin" {
  backend = "gcs"
  config = {
    bucket = "${var.project_id}-tfstate"
    prefix = "admin-bootstrap"
  }
}

locals {
  # Computed values from admin-bootstrap.
  # local.tf_sa: for OUTPUT only (propagation to workstation stage)
  # local.access_policy_name: used in vpc-sc.tf (safe — not provider config)
  tf_sa              = try(data.terraform_remote_state.admin.outputs.terraform_sa_email, var.tf_sa)
  access_policy_name = try(data.terraform_remote_state.admin.outputs.access_policy_name, var.access_policy_name)
}
