# Architectural Decision Record - Admin Bootstrap Parameterisation

## Context
Work Order 5 required making `scripts/admin-install.sh` support targeting an existing GCP project or creating a new one, with smart defaults derived from the authenticated user's identity.

## Key Decisions
1. **User Identity & Default Project**:
   - `current_user=$(gcloud config get-value account 2>/dev/null | cut -d@ -f1)`
   - `default_project="${current_user}-workstations"`
2. **Interactive Prompt with Smart Default**:
   - Uses `read -rp "Enter target project ID [${default_project}]: " project_id`
   - Falls back to existing `terraform.tfvars` project ID if present, otherwise `${default_project}`.
3. **Project Existence & Auto-Creation**:
   - Checks GCP project existence via `gcloud projects describe "$project_id"`.
   - Offers optional creation prompt (`gcloud projects create "$project_id"`).
4. **Terraform Integration**:
   - Updates `terraform.tfvars` with the chosen `project_id`.
   - Passes project ID to `gcloud` configuration, API enablement, state bucket creation (`${project_id}-tfstate`), and Terraform initialization.
