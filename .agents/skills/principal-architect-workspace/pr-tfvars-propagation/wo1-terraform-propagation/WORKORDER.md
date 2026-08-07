---
name: tfvars-propagation-wo1
description: Handoff instructions for Work Order 1 — Terraform-native propagation infrastructure
complexity: standard
---

# Role Definition

You are an expert senior software engineer and execution-focused worker agent. You are NOT the Principal Architect. Do not make high-level architectural decisions, do not branch, and do not plan. Your task is strictly limited to executing the checklist below.

# Objective

Add Terraform-native variable propagation from `admin-bootstrap` to `user-foundation` using the `templatefile()` + `local_file` pattern (Cloud Foundation Fabric FAST). After `terraform apply` in admin-bootstrap, a `terraform.auto.tfvars` file is automatically generated inside `terraform/user-foundation/`.

# Strict Boundary Box

- ✅ You MAY create new files in `terraform/admin-bootstrap/`
- ✅ You MAY modify `terraform/admin-bootstrap/outputs.tf`
- ❌ Do NOT modify any shell scripts (that's WO2)
- ❌ Do NOT modify `terraform/user-foundation/` files (user-foundation already declares all the variables it needs)
- ❌ Do NOT modify `.gitignore` (it already excludes `*.tfvars`)
- ❌ Do NOT touch any files outside `terraform/admin-bootstrap/`

# Context

## Current admin-bootstrap outputs (`terraform/admin-bootstrap/outputs.tf`, 10 lines):
```hcl
output "terraform_sa_email" {
  description = "Email of the Terraform provisioning service account for impersonation"
  value       = google_service_account.terraform_sa.email
}

output "access_policy_name" {
  description = "Access Policy name for VPC-SC (empty if VPC-SC disabled)"
  value       = var.enable_vpc_sc ? google_access_context_manager_access_policy.policy[0].name : ""
}
```

## Variables that user-foundation expects (from `terraform/user-foundation/variables.tf`):
- `project_id` (string, required)
- `region` (string, default: "europe-west2")
- `tf_sa` (string, default: "")
- `enable_vpc_sc` (bool, default: false)
- `access_policy_name` (string, default: "")
- `perimeter_name` (string, default: "vertex_ai_perimeter") — NOT propagated, it's a user-foundation-local default
- `artifact_registry_name` (string, default: "workstation-images") — NOT propagated, it's a user-foundation-local default
- `workstation_cluster_name` (string, default: "my-workstation-cluster") — NOT propagated, it's a user-foundation-local default

## What gets propagated (only the variables that flow from admin-bootstrap):
1. `project_id` — from `var.project_id`
2. `region` — from `var.region`
3. `tf_sa` — from `google_service_account.terraform_sa.email`
4. `enable_vpc_sc` — from `var.enable_vpc_sc`
5. `access_policy_name` — from the access policy resource (empty string if VPC-SC disabled)

## Existing resource references:
- `google_service_account.terraform_sa.email` — the provisioner SA email
- `google_access_context_manager_access_policy.policy[0].name` — the access policy name (only exists when `var.enable_vpc_sc = true`)

# Line-Item Instructions

- [x] **1. Create template file** `terraform/admin-bootstrap/templates/user-foundation.auto.tfvars.tpl`
- [x] **2. Create propagation resource file** `terraform/admin-bootstrap/tfvars-propagation.tf`
- [x] **3. Validate Terraform configuration:**
  ```bash
  cd terraform/admin-bootstrap && terraform validate
  ```
  This must return `Success! The configuration is valid.`

# Verification Requirement

After completing the checklist:
1. Run `terraform validate` in `terraform/admin-bootstrap/` — must succeed.
2. Verify the template file exists and has correct HCL template syntax.
3. Verify the `local_file` resource references the correct template path and passes the right variables.
4. **STOP and send a message back to the Principal Architect** reporting success/failure and any issues found. Do not wrap up or distill until the PA explicitly approves.

# Status Update

- **Status**: COMPLETED & APPROVED
- **Date**: 2026-08-06
- **Summary**: Implemented `templates/user-foundation.auto.tfvars.tpl` and `tfvars-propagation.tf` in `terraform/admin-bootstrap/`. Validated with `terraform validate` (`Success! The configuration is valid.`). PA approval received. Output distilled to `.agents/skills/principal-architect-workspace/pr-tfvars-propagation/wo1-terraform-propagation/`.

