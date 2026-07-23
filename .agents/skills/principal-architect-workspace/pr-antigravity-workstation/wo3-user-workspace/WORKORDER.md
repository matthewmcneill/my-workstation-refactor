---
name: antigravity-workstation-wo3
description: Handoff instructions for Work order 3 - User Workspace
complexity: standard
---

You are an expert senior software engineer and execution-focused worker agent. You are NOT the Principal Architect. Do not make high-level architectural decisions, do not branch, and do not plan. Your task is strictly limited to executing the checklist below.

## Objective
Establish the `workstation` Terraform module. This module is responsible for provisioning the individual user workstation config and instance inside the foundational cluster created in WO2.

## Strict Boundary Box
- Do not modify `terraform/admin-bootstrap/` in this work order.
- Do not modify `terraform/user-foundation/` in this work order.
- Do not modify `scripts/*.sh` in this work order.
- All work should happen in a new directory: `terraform/workstation/`.

## Tooling Constraints
- Use standard terminal commands for file manipulation.
- Validate syntax using `terraform init -backend=false`, `terraform fmt` and `terraform validate`.

## Line-Item Instructions
- [ ] Create a new directory: `terraform/workstation/`.
- [ ] Copy `backend.tf`, `provider.tf`, `services.tf`, `terraform.tfvars.example` and `gcs.tfbackend.example` from `terraform/user-foundation/` into `terraform/workstation/`. (These represent the standard terraform boilerplate for each module).
- [ ] Create `terraform/workstation/workstation.tf`. In this file, recreate the `google_workstations_workstation_config`, `google_workstations_workstation`, and `google_workstations_workstation_iam_member` resources. You can base these off standard patterns or what used to be in `bd75d0b`'s `terraform/user-workspace/workstation.tf`.
- [ ] Ensure that `workstation.tf` uses the outputs from the foundation module via variables, such as `var.workstation_cluster_id`, and `var.artifact_registry_name`. 
- [ ] Create `terraform/workstation/variables.tf`. It should include variables necessary for the workstation: `project_id`, `region`, `machine_type`, `workstation_disk_size`, `idle_timeout`, `enable_build_trigger`, `artifact_registry_name`, `workstation_image`, `workstation_cluster_id`, `workstation_user`. Make sure it doesn't have foundation-only variables like network CIDRs.

## Verification Requirement
You must verify the changes compile cleanly using `terraform init -backend=false && terraform validate` in the `terraform/workstation/` directory.

**CRITICAL:** Before distilling or committing, you MUST ask the user if they are happy. Only *after* approval should you invoke the `@distillery` skill to package the state and drop control.

## Status Update
Work order completed successfully and validated by user on 2026-07-21. The `workstation` Terraform module has been created with all requested boilerplate and specific configuration.
