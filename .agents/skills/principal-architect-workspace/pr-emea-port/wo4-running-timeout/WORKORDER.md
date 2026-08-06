---
name: emea-port-wo4
description: Handoff instructions for Work Order 4 — Max Running Timeout
complexity: standard
---

# WO4: Max Running Timeout

You are an expert senior software engineer and execution-focused worker agent. You are NOT the Principal Architect. Do not make high-level architectural decisions, do not branch, and do not plan. Your task is strictly limited to executing the checklist below.

## Objective

Add a `running_timeout` (max running duration) variable and configuration to the workstation Terraform module and the workstation creation script. This prevents cost blowout from workstations that are actively used but never stopped.

## Parent Project

`emea-port` — porting advantages from `cloud-gtm/emea-apps-workstation`. Human approval recorded in `.agents/skills/principal-architect-workspace/pr-emea-port/PROJECT.md`.

## Strict Boundary Box

- **ONLY** modify files in `terraform/workstation/` and `scripts/user-create-workstation.sh`
- Do NOT touch admin-bootstrap or user-foundation Terraform
- Do NOT touch Dockerfiles or custom-images
- Do NOT modify README.md or docs

## Line-Item Instructions

### 1. Add Terraform Variable

- [x] **Modify `terraform/workstation/variables.tf`** — Add a new variable after the existing `idle_timeout` variable:
  ```hcl
  variable "running_timeout" {
    description = "Maximum time in seconds a workstation can run continuously before auto-stop. Prevents cost blowout from workstations that never idle."
    type        = number
    default     = 43200  # 12 hours
  }
  ```

### 2. Add Terraform Configuration

- [x] **Modify `terraform/workstation/workstation.tf`** — Add `running_timeout` to the `google_workstations_workstation_config` resource, immediately after the existing `idle_timeout` line (currently line 31):
  ```hcl
  running_timeout = "${var.running_timeout}s"
  ```
  The result should look like:
  ```hcl
  idle_timeout    = "${var.idle_timeout}s"
  running_timeout = "${var.running_timeout}s"
  ```

### 3. Update Workstation Creation Script

- [x] **Modify `scripts/user-create-workstation.sh`** — Read the script first to understand the existing pattern for reading container LABEL metadata (it already reads `machine_type`, `disk_size`, `idle_timeout`, `port` from Docker image LABELs). Add `running_timeout` to the same pattern:
  - Extract `running_timeout` LABEL from the container image metadata (same mechanism as existing `idle_timeout`)
  - Pass it through to Terraform as `-var running_timeout=<value>`
  - Use `43200` as the default fallback if the LABEL is not present

### 4. Update Example tfvars

- [x] **Check if `terraform/workstation/terraform.tfvars.example` exists**. If it does, add `running_timeout = 43200` to it as an example.

## Verification

- [x] Run `cd terraform/workstation && terraform validate` — confirm configuration is valid
- [x] Verify the `running_timeout` line appears correctly in `workstation.tf` with the `"${var.running_timeout}s"` format (matching `idle_timeout` pattern)
- [x] Verify `user-create-workstation.sh` correctly reads and passes the `running_timeout` variable
- [x] **STOP and ask the user if they are happy before distilling**

## Status Update

- **Status:** COMPLETED
- **Created At:** 2026-08-06T11:35:49+01:00
- **Completed At:** 2026-08-06T11:36:50+01:00
- **Commit:** `dd99e84` (`feat(workstation): add max running timeout to prevent cost blowout`)
- **Summary:** Added `running_timeout` variable (default 43200s), wired `running_timeout = "${var.running_timeout}s"` in workstation config, updated `scripts/user-create-workstation.sh` label parsing and tfvars generation, updated example tfvars, validated terraform configuration, and distilled context into `.agents/skills/principal-architect-workspace/pr-emea-port/wo4-running-timeout/`.
