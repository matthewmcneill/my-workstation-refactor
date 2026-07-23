# Architecture Decision Record: Foundation Script Simplification

## Context & Objectives
Work Order 6 required aligning `scripts/user-foundation.sh` and `scripts/user-foundation-uninstall.sh` with the refactored `user-foundation` Terraform module. The Terraform module previously had CI/CD Cloud Build resources removed.

## Key Changes Made
1. **`scripts/user-foundation.sh`**:
   - Removed `--enable-ci` CLI flag and logic.
   - Removed all prompts for GitHub variables (`github_app_installation_id`, `github_repository_url`, `enable_build_trigger`).
   - Simplified `terraform.tfvars` generation to include only `project_id` and `region`.
   - Updated help message and disabled unnecessary GCP service APIs (`cloudbuild.googleapis.com`, `cloudscheduler.googleapis.com`).
   - Retained state bucket creation (`${project_id}-foundation-tfstate`), `terraform init` with GCS backend, `terraform validate`, and `terraform apply`.

2. **`scripts/user-foundation-uninstall.sh`**:
   - Audited existing destroy flow; confirmed state bucket handling `${project_id}-foundation-tfstate` and verified no CI/CD cleanup steps were present.

## Rationale
Simplifying `user-foundation.sh` ensures users are not prompted for unneeded GitHub/CI configuration during foundation deployment. State isolation is preserved via separate state bucket naming convention (`${project_id}-foundation-tfstate`).
