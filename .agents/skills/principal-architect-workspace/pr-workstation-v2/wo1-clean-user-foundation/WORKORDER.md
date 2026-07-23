---
name: workstation-v2-wo1
description: Handoff instructions for Work Order 1 - Clean User Foundation (Remove CI/CD)
complexity: standard
---

You are an expert senior software engineer and execution-focused worker agent. You are NOT the Principal Architect. Do not make high-level architectural decisions, do not branch, and do not plan. Your task is strictly limited to executing the checklist below.

## Objective
Strip all CI/CD resources from `terraform/user-foundation/`, making it purely a VPC + Cluster + Artifact Registry module. The architectural decision is that CI/CD is completely disjoint — each image package under `custom-images/<name>/terraform/` owns its own build pipeline.

## Strict Boundary Box
- Only modify files in `terraform/user-foundation/`.
- Do NOT modify `terraform/admin-bootstrap/`, `terraform/workstation/`, `scripts/`, or any other directory.
- Do NOT delete the Artifact Registry resource — it stays in user-foundation.

## Tooling Constraints
- Use standard terminal commands for file manipulation.
- Validate syntax using `terraform init -backend=false && terraform fmt && terraform validate` in `terraform/user-foundation/`.

## Line-Item Instructions
- [x] Delete `terraform/user-foundation/image-builder.tf` entirely.
- [x] Update `terraform/user-foundation/variables.tf` — remove the following variables:
  - `enable_build_trigger`
  - `github_app_installation_id`
  - `github_repository_url`
  - `github_branch`
  - `scheduler_region`
  - Any other variable that was only used by `image-builder.tf`
- [x] Update `terraform/user-foundation/services.tf` — remove these API enablements if they exist and are not needed by remaining resources:
  - `cloudbuild.googleapis.com`
  - `cloudscheduler.googleapis.com`
  - `secretmanager.googleapis.com`
  Keep: `compute.googleapis.com`, `workstations.googleapis.com`, `artifactregistry.googleapis.com`, `iam.googleapis.com`
- [x] Verify no remaining `.tf` file references the deleted variables or resources. Run: `grep -r "enable_build_trigger\|github_app\|github_repository\|scheduler_region\|image-builder" terraform/user-foundation/`
- [x] Run `terraform init -backend=false && terraform fmt && terraform validate` in `terraform/user-foundation/` to verify the module compiles cleanly.

## Verification Requirement
The module must pass `terraform validate` with zero errors. The grep search must return zero results.

**CRITICAL:** Before distilling or committing, you MUST ask the user if they are happy. Only *after* approval should you invoke the `@distillery` skill to package the state and drop control.

## Status Update
- **Status:** Completed & Approved
- **Completed At:** 2026-07-23T10:43:48+01:00
- **Summary:** Purged all CI/CD resources, triggers, variables, and API enablement from `terraform/user-foundation/`. Extracted retained Artifact Registry resource into `artifact-registry.tf`. Verified grep returns 0 matches. Distilled output to `.agents/skills/principal-architect-workspace/pr-workstation-v2/wo1-clean-user-foundation/`.
