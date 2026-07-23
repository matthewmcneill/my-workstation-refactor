---
name: workstation-v2-wo6
description: Handoff instructions for Work Order 6 - Foundation Script Simplification
complexity: standard
---

You are an expert senior software engineer and execution-focused worker agent. You are NOT the Principal Architect. Do not make high-level architectural decisions, do not branch, and do not plan. Your task is strictly limited to executing the checklist below.

## Objective
Align `user-foundation.sh` with the cleaned `user-foundation` Terraform module (which no longer has CI/CD). Remove all GitHub-related prompts, the `--enable-ci` flag, and simplify the `terraform.tfvars` generation. Also update the corresponding uninstall script.

## Strict Boundary Box
- Only modify `scripts/user-foundation.sh` and `scripts/user-foundation-uninstall.sh`.
- Do NOT modify any `terraform/` files.
- Do NOT modify `admin-install.sh` or workstation scripts.

## Tooling Constraints
- Use standard terminal commands for file manipulation.
- Validate using `bash -n scripts/user-foundation.sh` and `bash -n scripts/user-foundation-uninstall.sh`.

## Line-Item Instructions

### `scripts/user-foundation.sh`
- [ ] Remove the `--enable-ci` flag and all references to it.
- [ ] Remove all prompts for GitHub-related variables:
  - `github_app_installation_id`
  - `github_repository_url`
  - `github_branch`
  - `scheduler_region`
  - `enable_build_trigger`
- [ ] Simplify the `terraform.tfvars` generation to only include:
  - `project_id`
  - `region`
  - Any other variables that `user-foundation` still requires (check `terraform/user-foundation/variables.tf` after WO1)
- [ ] Ensure state bucket naming follows convention: `${project_id}-foundation-tfstate`
- [ ] Ensure the script still handles:
  - State bucket creation (if it doesn't exist)
  - `terraform init` with GCS backend
  - `terraform apply` (with `--auto-approve` flag support)
- [ ] Remove the `--help` output entries for removed flags

### `scripts/user-foundation-uninstall.sh`
- [ ] Ensure it correctly destroys only the foundation resources.
- [ ] Verify it handles state bucket cleanup correctly.
- [ ] Remove any CI/CD related cleanup steps if present.

## Verification Requirement
- `bash -n scripts/user-foundation.sh` must pass.
- `bash -n scripts/user-foundation-uninstall.sh` must pass.
- `grep -n "enable_ci\|enable-ci\|github_app\|github_repository\|scheduler_region\|enable_build_trigger" scripts/user-foundation.sh` must return zero results.

**CRITICAL:** Before distilling or committing, you MUST ask the user if they are happy. Only *after* approval should you invoke the `@distillery` skill to package the state and drop control.

## Status Update
- **Status:** COMPLETED
- **Completed At:** 2026-07-23T10:50:36+01:00
- **Summary:**
  - Removed `--enable-ci` flag and all GitHub/CI prompts from `scripts/user-foundation.sh`.
  - Simplified `terraform.tfvars` generation to `project_id` and `region`.
  - Verified `scripts/user-foundation-uninstall.sh` cleanup flow.
  - Verified syntax with `bash -n` and confirmed zero remaining CI references.
  - Distilled context artifacts to `.agents/skills/principal-architect-workspace/pr-workstation-v2/wo6-foundation-script/`.
