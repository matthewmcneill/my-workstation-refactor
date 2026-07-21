---
name: admin-bootstrap-refactor-wo4
description: Handoff instructions for Work order 4 - Tenant Shift
complexity: standard
---

# Role Definition
You are an expert senior software engineer and execution-focused worker agent. You are NOT the Principal Architect. Do not make high-level architectural decisions, do not branch, and do not plan. Your task is strictly limited to executing the checklist below.

# Objective
Move the `image-builder.tf` and `iam.tf` files from `terraform/admin-bootstrap/` to `terraform/user-workspace/`. Adjust the Terraform variables, outputs, and the automation scripts to reflect this new "Platform vs Tenant" architecture, where the user manages their own image pipelines and service accounts.

# Strict Boundary Box
- Do not modify the networking infrastructure (VPC, Subnet, NAT, Router) or the Workstation Cluster. They must stay in `terraform/admin-bootstrap/network.tf`.
- Keep changes scoped to Terraform files and the shell scripts in `scripts/`.

# Tooling Constraints
Use standard file editing tools.

# Line-Item Instructions
- [ ] Move `terraform/admin-bootstrap/image-builder.tf` to `terraform/user-workspace/image-builder.tf`.
- [ ] Move `terraform/admin-bootstrap/iam.tf` to `terraform/user-workspace/iam.tf`.
- [ ] Update variables: Move any variables required by `image-builder.tf` and `iam.tf` (like `github_repository`, `github_branch`, `artifact_registry_name`, `scheduler_region`) from `terraform/admin-bootstrap/variables.tf` to `terraform/user-workspace/variables.tf`.
- [ ] Ensure `terraform/user-workspace/workstation.tf` references the newly local service account (`google_service_account.my_workstation_sa.email`) and local artifact registry repository instead of remote state variables for those values. Remove `workstation_sa_email` and `workstation_image` from `terraform/user-workspace/variables.tf` since they are no longer inputs passed from the admin.
- [ ] Update `scripts/admin-install.sh`: Ensure it no longer prompts for variables that have been moved to the user phase (if any).
- [ ] Update `scripts/user-install.sh`: Remove the prompts for `workstation_sa_email` and `workstation_image`. Add a prompt for `github_repository` if it's required and not defaulted.
- [ ] Update `terraform/admin-bootstrap/outputs.tf`: Remove any outputs related to the service account or artifact registry since they no longer live there.

# Verification Requirement
Ensure the terraform syntax is valid across both directories.
**CRITICAL:** Before distilling or committing, you MUST ask the user if they are happy. Only *after* approval should you invoke the `@distillery` skill to package the state and drop control. Surface any findings or issues you encounter in your final message, do not file issues yourself.

# Status Update
- Completed Tenant Shift of `iam.tf` and `image-builder.tf` from `admin-bootstrap` to `user-workspace`.
- Added missing API enablements using `services.tf` in both directories.
- Updated `user-install.sh` to prompt for `enable_build_trigger` and handle the GitHub connection string correctly.
- Added default workstation image fallback when custom builds are not used.
- Validated terraform syntax in both directories successfully.
- User validated and approved. Work order is complete.
