---
name: admin-bootstrap-refactor-wo2
description: Handoff instructions for Work order 2 - User Workspace
complexity: standard
---

# Role Definition
You are an expert senior software engineer and execution-focused worker agent. You are NOT the Principal Architect. Do not make high-level architectural decisions, do not branch, and do not plan. Your task is strictly limited to executing the checklist below.

# Objective
Create the `terraform/user-workspace` directory and move the remaining workstation-specific resources into it. We will also update references to use `terraform_remote_state` (or variables) so the user-workspace can link up to the admin-bootstrap resources.

# Strict Boundary Box
- Do not modify files inside `terraform/admin-bootstrap/` unless absolutely necessary to expose an output that was missed in WO1.
- Your primary target is the `workstation/` directory (which you will rename/move) and establishing the new `terraform/user-workspace/` directory.

# Tooling Constraints
Use standard file editing tools. 

# Line-Item Instructions
- [ ] Rename the `workstation/` directory to `terraform/user-workspace/`. (It now only contains the `workstation.tf` with the config/instance, and `variables.tf`).
- [ ] In `terraform/user-workspace/workstation.tf`, you need to fix the dangling references that used to point to resources now in `admin-bootstrap`.
  - Introduce a `data "terraform_remote_state" "admin"` block or define standard variables for things like `workstation_cluster_id`.
  - Update `google_workstations_workstation_config.default` to use the cluster ID provided by the admin bootstrap.
  - Update `container.image` inside the config to use a variable for the image path (since the artifact registry is now in admin-bootstrap).
  - Update `service_account` inside the `gce_instance` block to use a variable for the service account email created by the admin bootstrap.
- [ ] Ensure `terraform/user-workspace/variables.tf` has all the variables needed for the workstation (e.g. `workstation_cluster_id`, `workstation_sa_email`, `workstation_image`, `project_id`, `region`, `machine_type`, `idle_timeout`, `workstation_disk_size`, `workstation_user`).
- [ ] Remove any files inside `terraform/user-workspace/` that are no longer needed (like `services.tf` if that was only used by admin resources).

# Verification Requirement
Ensure the terraform syntax is valid. 
**CRITICAL:** Before distilling or committing, you MUST ask the user if they are happy. Only *after* approval should you invoke the `@distillery` skill to package the state and drop control. Surface any findings or issues you encounter in your final message, do not file issues yourself.

# Status Update
- Work Order 2 fully executed.
- Variables parameterized to replace remote state block.
- Distillery packaging completed.
- Handing control back.
