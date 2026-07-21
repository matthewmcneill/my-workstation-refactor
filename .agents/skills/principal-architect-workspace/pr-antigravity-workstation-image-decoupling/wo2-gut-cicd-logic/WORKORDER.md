---
name: pr-antigravity-workstation-image-decoupling-wo2
description: Handoff instructions for Work order 2 - Gut CI/CD Logic
complexity: standard
---

# pr-antigravity-workstation-image-decoupling / WO2 - Gut CI/CD Logic

You are an expert senior software engineer and execution-focused worker agent. You are NOT the Principal Architect. Do not make high-level architectural decisions, do not branch, and do not plan. Your task is strictly limited to executing the checklist below.

## Objective
Remove all image building (CI/CD) logic from the `user-workspace` terraform module. The user workspace should purely be a consumer of a pre-built image URL.

## Strict Boundary Box
- Do not modify any files outside of `terraform/user-workspace/`.
- Do not modify the `admin-bootstrap` terraform module.

## Line-Item Instructions
- [x] Delete `terraform/user-workspace/image-builder.tf` completely.
- [x] In `terraform/user-workspace/variables.tf`, delete the following variables:
  - `github_repository_url`
  - `github_app_installation_id`
  - `github_branch`
  - `scheduler_region`
  - `artifact_registry_name`
  - `enable_build_trigger`
- [x] In `terraform/user-workspace/workstation.tf`, modify the `container { image = ... }` block (around line 34) to simply be: `image = var.workstation_image` (remove the ternary condition).
- [x] Run `terraform init` and `terraform validate` in `terraform/user-workspace` to verify your changes. If validation fails, fix it.
- [x] Surface any findings or issues that fall outside this scope to me in your final message; do not file external issues yourself.

## Verification Requirement
You must verify your changes compile and pass `terraform validate`.
**CRITICAL:** Before distilling or committing, you MUST ask the user if they are happy. Only *after* approval should you invoke the `@distillery` skill to package the state and drop control.

## Status Update
- **2026-07-21**: Implementation complete and verified via `terraform validate`. User approved changes. Distilling and terminating session.
