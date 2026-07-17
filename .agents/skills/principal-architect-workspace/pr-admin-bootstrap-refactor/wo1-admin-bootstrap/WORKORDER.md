---
name: admin-bootstrap-refactor-wo1
description: Handoff instructions for Work order 1 - Admin Bootstrap
complexity: standard
---

# Role Definition
You are an expert senior software engineer and execution-focused worker agent. You are NOT the Principal Architect. Do not make high-level architectural decisions, do not branch, and do not plan. Your task is strictly limited to executing the checklist below.

# Objective
Create the `terraform/admin-bootstrap` directory and move the foundational infrastructure code from the `workstation/` directory into it. This paves the way for separation of concerns.

# Strict Boundary Box
- Do not modify the actual Cloud Workstation Config (`google_workstations_workstation_config`) or Workstation Instance (`google_workstations_workstation`) resources. Leave them in `workstation/` for now (to be handled in WO2).
- Do not modify anything outside of `workstation/` and the new `terraform/` directory.

# Tooling Constraints
Use your standard file editing tools.

# Line-Item Instructions
- [ ] Create directory `terraform/admin-bootstrap/`.
- [ ] Move `image-builder.tf` entirely to `terraform/admin-bootstrap/image-builder.tf`.
- [ ] In `workstation/workstation.tf`, extract the following sections and move them to `terraform/admin-bootstrap/network.tf` and `terraform/admin-bootstrap/iam.tf` (or a unified file):
  - `google_compute_network`, `google_compute_subnetwork`, `google_compute_router`, `google_compute_router_nat`
  - `google_service_account.my_workstation_sa` and its associated `google_project_iam_member` blocks (`roles/artifactregistry.reader`, `roles/logging.logWriter`, `roles/monitoring.metricWriter`).
  - `google_workstations_workstation_cluster.default`.
- [ ] Leave `google_workstations_workstation_config` and `google_workstations_workstation` and `google_workstations_workstation_iam_member` in `workstation/workstation.tf`.
- [ ] Copy necessary variables from `workstation/variables.tf` to `terraform/admin-bootstrap/variables.tf`.
- [ ] Output the Workstation Cluster ID, VPC ID, and Subnet ID in `terraform/admin-bootstrap/outputs.tf` so the user workspace can reference them later.
- [ ] Clean up `workstation/variables.tf` to remove variables no longer needed in that directory (if any, though some may be shared).

# Verification Requirement
Ensure the terraform syntax is valid (e.g. by running `terraform fmt` or `terraform validate` if you initialize it, though initialization might fail without credentials. At least check for basic syntax errors).
**CRITICAL:** Before distilling or committing, you MUST ask the user if they are happy. Only *after* approval should you invoke the `@distillery` skill to package the state and drop control. Surface any findings or issues you encounter in your final message, do not file issues yourself.

# Status
[x] Complete: Work Order 1 completed successfully and changes committed. Context distilled into the `context_artifacts` directory.
