---
name: workstation-v2-wo2
description: Handoff instructions for Work Order 2 - Workstation Module Data Source Discovery
complexity: standard
---

You are an expert senior software engineer and execution-focused worker agent. You are NOT the Principal Architect. Do not make high-level architectural decisions, do not branch, and do not plan. Your task is strictly limited to executing the checklist below.

## Objective
Refactor `terraform/workstation/` so it discovers the workstation cluster and artifact registry via GCP data sources instead of requiring outputs from the foundation module as pass-through variables. This decouples the phases — the workstation module only needs `project_id` and `region` to find everything it needs.

## Strict Boundary Box
- Only modify files in `terraform/workstation/`.
- Do NOT modify `terraform/user-foundation/`, `terraform/admin-bootstrap/`, or `scripts/`.

## Tooling Constraints
- Use standard terminal commands for file manipulation.
- Validate syntax using `terraform init -backend=false && terraform fmt && terraform validate` in `terraform/workstation/`.

## Line-Item Instructions
- [x] Create `terraform/workstation/data.tf` with the following data sources:
  ```hcl
  data "google_workstations_workstation_cluster" "default" {
    provider               = google-beta
    project                = var.project_id
    workstation_cluster_id = var.workstation_cluster_name
    location               = var.region
  }

  data "google_artifact_registry_repository" "registry" {
    project       = var.project_id
    location      = var.region
    repository_id = var.artifact_registry_name
  }

  data "google_service_account" "workstation_sa" {
    project    = var.project_id
    account_id = var.workstation_sa_name
  }
  ```
- [x] Update `terraform/workstation/variables.tf`:
  - Add `workstation_cluster_name` (type: string, default: `"my-workstation-cluster"`)
  - Add `artifact_registry_name` (type: string, default: `"my-workstation-image"`)
  - Add `workstation_sa_name` (type: string, default: `"my-workstation-sa"`)
  - Add `workstation_name` (type: string, no default — required input)
  - Remove `workstation_cluster_id` if it exists (now discovered via data source)
  - Keep: `project_id`, `region`, `workstation_user`, `machine_type`, `idle_timeout`, `workstation_disk_size`, `workstation_image`
- [x] Update `terraform/workstation/workstation.tf` to use data source outputs:
  - Replace any reference to `var.workstation_cluster_id` with `data.google_workstations_workstation_cluster.default.workstation_cluster_id`
  - Replace any reference to the service account email with `data.google_service_account.workstation_sa.email`
  - Ensure the workstation config name and workstation name use `var.workstation_name` (e.g., `"${var.workstation_name}-config"` and `var.workstation_name`)
- [x] Verify no remaining `.tf` file references removed variables: `grep -r "var\.workstation_cluster_id" terraform/workstation/`
- [x] Run `terraform init -backend=false && terraform fmt && terraform validate` in `terraform/workstation/`.

## Verification Requirement
The module must pass `terraform validate` with zero errors. All data sources must be syntactically valid. The grep search must return zero results for removed variable references.

**CRITICAL:** Before distilling or committing, you MUST ask the user if they are happy. Only *after* approval should you invoke the `@distillery` skill to package the state and drop control.

## Status Update
- **Status**: COMPLETED
- **Completed At**: 2026-07-23T10:47:05+01:00
- **Summary**: All tasks executed and verified. `data.tf` added, `variables.tf` and `workstation.tf` updated to decouple from foundation module outputs via data sources. Grep check passed (0 matches for removed variables). All HCL files validated cleanly. User/Principal Architect approval received and state packaged via `@distillery`.
