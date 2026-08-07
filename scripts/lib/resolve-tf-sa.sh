#!/usr/bin/env bash
# resolve-tf-sa.sh — Resolve the Terraform provisioning service account email.
#
# Usage:
#   source "$(dirname "$0")/lib/resolve-tf-sa.sh"
#   tf_sa=$(resolve_tf_sa "$project_id")
#
# ─────────────────────────────────────────────────────────────────────────────
# WHY THIS EXISTS (Terraform circular dependency)
# ─────────────────────────────────────────────────────────────────────────────
#
# The admin-bootstrap stage creates a service account (terraform-provisioner-sa)
# and exports its email as a Terraform output. Downstream stages (user-foundation,
# workstation) can read this output via terraform_remote_state — and they do, in
# remote-state.tf → local.tf_sa.
#
# HOWEVER, Terraform has a fundamental execution constraint: provider
# configuration must be resolved BEFORE any data sources (including
# terraform_remote_state) are evaluated. Because SA impersonation is
# configured in provider.tf via access_token, and access_token depends on
# tf_sa, we hit a circular dependency:
#
#     provider.tf needs tf_sa → to configure the Google provider
#     terraform_remote_state provides tf_sa → but needs the Google provider to run
#
# This means local.tf_sa from remote state CANNOT be used in provider.tf.
# The provider must use var.tf_sa (a direct input variable).
#
# This helper bridges the gap: it resolves the SA email at the SHELL level
# (outside Terraform) and writes it to terraform.tfvars so that var.tf_sa
# is populated before Terraform runs. The SA email is deterministic
# (terraform-provisioner-sa@<project>.iam.gserviceaccount.com), so the script
# verifies the SA exists via gcloud before returning it.
#
# All tf_sa resolution logic is concentrated in this single file to avoid
# spreading the workaround across multiple scripts.
# ─────────────────────────────────────────────────────────────────────────────

# SA account ID — must match terraform/admin-bootstrap/iam.tf
readonly _TF_SA_ACCOUNT_ID="terraform-provisioner-sa"

# resolve_tf_sa <project_id>
#
# Resolves the Terraform provisioning SA email for the given project.
# Returns the SA email on stdout if it exists, empty string otherwise.
# Exit code is 0 if SA exists, 1 if not found.
resolve_tf_sa() {
    local project_id="${1:?resolve_tf_sa: project_id required}"
    local sa_email="${_TF_SA_ACCOUNT_ID}@${project_id}.iam.gserviceaccount.com"

    if gcloud iam service-accounts describe "$sa_email" \
        --project="$project_id" &>/dev/null; then
        echo "$sa_email"
        return 0
    fi

    # SA doesn't exist (admin-bootstrap not yet run, or different naming)
    return 1
}
