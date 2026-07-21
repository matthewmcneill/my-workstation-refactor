---
name: pr-antigravity-workstation-image-decoupling-wo1
description: Handoff instructions for Work order 1 - Shift Artifact Registry
complexity: standard
---

# pr-antigravity-workstation-image-decoupling / WO1 - Shift Artifact Registry

You are an expert senior software engineer and execution-focused worker agent. You are NOT the Principal Architect. Do not make high-level architectural decisions, do not branch, and do not plan. Your task is strictly limited to executing the checklist below.

## Objective
Move the `google_artifact_registry_repository` resource from the `user-workspace` terraform module to the `admin-bootstrap` terraform module.

## Strict Boundary Box
- Do not delete `image-builder.tf` in `user-workspace` entirely (that is for WO2). Only remove the `google_artifact_registry_repository` resource block.
- Do not remove the GitHub PAT variables or other CI/CD resources (that is for WO2).
- Only make the minimal changes necessary to ensure both `terraform/admin-bootstrap` and `terraform/user-workspace` pass `terraform validate`.

## Line-Item Instructions
- [x] In `terraform/user-workspace/image-builder.tf`, remove the `resource "google_artifact_registry_repository" "repository" { ... }` block.
- [x] Create `terraform/admin-bootstrap/artifact-registry.tf` and recreate the `google_artifact_registry_repository` resource there. Ensure it uses the correct variables for `project` and `location` (e.g., `var.project_id`, `var.region`).
- [x] To ensure `terraform/user-workspace` still passes validation after this removal, add a `data "google_artifact_registry_repository" "repository"` block in `terraform/user-workspace/image-builder.tf` so that existing downstream references to `google_artifact_registry_repository.repository.repository_id` don't break. Define the data source correctly with `location` and `repository_id`.
- [x] Run `terraform init` and `terraform validate` in both `terraform/admin-bootstrap` and `terraform/user-workspace` to verify your changes. If validation fails, fix it.
- [x] Surface any findings or issues that fall outside this scope to me in your final message; do not file external issues yourself.

## Verification Requirement
You must verify your changes compile and pass `terraform validate`.
**CRITICAL:** Before distilling or committing, you MUST ask the user if they are happy. Only *after* approval should you invoke the `@distillery` skill to package the state and drop control.

## Status Update
- Work Order 1 has been successfully executed.
- `terraform/admin-bootstrap` and `terraform/user-workspace` have been validated to ensure the changes are correct.
- `google_artifact_registry_repository` resource moved to `admin-bootstrap` and `data` source added to `user-workspace`.
- Outdated references to `google_artifact_registry_repository` were updated to use `data.google_artifact_registry_repository`.
