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
# verifies the SA exists AND that the caller can impersonate it before
# returning it. If either check fails, it returns empty — causing the calling
# script to fall back to user ADC credentials.
#
# All tf_sa resolution logic is concentrated in this single file to avoid
# spreading the workaround across multiple scripts.
# ─────────────────────────────────────────────────────────────────────────────

# SA account ID — must match terraform/admin-bootstrap/iam.tf
readonly _TF_SA_ACCOUNT_ID="terraform-provisioner-sa"

# resolve_tf_sa <project_id>
#
# Resolves the Terraform provisioning SA email for the given project.
# Performs a cascading check:
#   1. Does the SA exist?              → No → return 1 (fall back to user ADC)
#   2. Can the caller impersonate it?  → No → return 1 (fall back to user ADC)
#   3. Both pass                       → return SA email on stdout
#
# This ensures that all calling scripts gracefully degrade to user credentials
# when SA impersonation is not available (e.g., missing TokenCreator role,
# admin-bootstrap not yet run, or running from a machine without impersonation
# permissions).
resolve_tf_sa() {
    local project_id="${1:?resolve_tf_sa: project_id required}"
    local sa_email="${_TF_SA_ACCOUNT_ID}@${project_id}.iam.gserviceaccount.com"

    # Step 1: Check the SA exists
    if ! gcloud iam service-accounts describe "$sa_email" \
        --project="$project_id" &>/dev/null; then
        # SA doesn't exist (admin-bootstrap not yet run, or different naming)
        return 1
    fi

    # Step 2: Verify the caller can actually impersonate it
    if ! gcloud auth print-access-token \
        --impersonate-service-account="$sa_email" &>/dev/null; then
        echo "[resolve-tf-sa] WARNING: SA exists but impersonation failed — falling back to user credentials" >&2
        return 1
    fi

    echo "$sa_email"
    return 0
}
