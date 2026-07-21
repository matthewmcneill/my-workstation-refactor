---
name: pr-ce-workstation-canonical-image-wo3
description: Handoff instructions for Work order 3 - Extract CI/CD Terraform
complexity: standard
---

You are an expert senior software engineer and execution-focused worker agent. You are NOT the Principal Architect. Do not make high-level architectural decisions, do not branch, and do not plan. Your task is strictly limited to executing the checklist below.

**Objective:** Extract the CI/CD terraform logic (Cloud Build triggers, scheduler jobs, and artifact registry configuration) from the legacy monolithic `terraform/user-workspace` (or `terraform/user-foundations` if already migrated there) and encapsulate it into `custom-images/ce-workstation/terraform/`. This new terraform directory will stand up the pipeline that builds and pushes the image.

**Strict Boundary Box:** 
- You may *create* files in `custom-images/ce-workstation/terraform/`.
- You may *delete or modify* files in `terraform/user-workspace/` (specifically `image-builder.tf` and related variables).
- Do not modify any other Workstation instance creation logic.

**Tooling Constraints:** Use standard filesystem tools. Do not run `terraform apply`—we only need the code written.

**Line-Item Instructions:**
- [ ] Create directory: `custom-images/ce-workstation/terraform/`
- [ ] Investigate `terraform/user-workspace/image-builder.tf` and move the relevant resources (e.g., `google_cloudbuildv2_connection`, `google_cloudbuildv2_repository`, `google_cloudbuild_trigger`, `google_cloud_scheduler_job`, `google_service_account` for cloudbuild) to a new `main.tf` file inside `custom-images/ce-workstation/terraform/`.
- [ ] Create `variables.tf` and `outputs.tf` inside `custom-images/ce-workstation/terraform/` to support the moved resources (e.g., github PAT, repository URLs, region, project_id).
- [ ] Ensure that `terraform/user-workspace/image-builder.tf` is fully deleted or completely stripped of these Image Build pipeline components (depending on what's left).
- [ ] Remove the unused GitHub-related variables from `terraform/user-workspace/variables.tf`.
- [ ] Note: The `google_artifact_registry_repository` itself has likely been moved to `admin-bootstrap` or `user-foundations` in a previous project phase. If you find it in `user-workspace`, do *not* move it to the `custom-images` terraform (Artifact Registry should be central); only move the Cloud Build pipeline that pushes *into* it.

**Verification Requirement:** Surface any findings. **CRITICAL:** Before distilling or committing, you MUST ask the user if they are happy. Only *after* explicit human approval should you invoke the `@distillery` skill to package the state, passing `.agents/skills/principal-architect-workspace/pr-ce-workstation-canonical-image/wo3-extract-cicd-terraform/` as the target directory. Finally, append a status update to this WORKORDER.md file and terminate your session.

## Status Update
- **State**: Completed
- **Date**: 2026-07-21
- **Summary**: Extracted CI/CD Terraform logic from the deleted `user-workspace/image-builder.tf` via Git history (`0c885ff`) into `custom-images/ce-workstation/terraform/main.tf` alongside corresponding `variables.tf` and `outputs.tf`. Cleaned up `user-workspace` terraform variables and successfully validated the new infrastructure.
