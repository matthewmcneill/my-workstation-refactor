---
name: emea-port-wo5
description: Handoff instructions for Work Order 5 — VPC Service Controls
complexity: architect
---

# WO5: VPC Service Controls (Optional)

You are an expert senior software engineer and execution-focused worker agent. You are NOT the Principal Architect. Do not make high-level architectural decisions, do not branch, and do not plan. Your task is strictly limited to executing the checklist below.

## Objective

Add optional VPC Service Controls protecting `aiplatform.googleapis.com`. This spans admin-bootstrap (Phase 1 — org-level Access Policy) and user-foundation (Phase 2 — project-level perimeter). All gated behind `enable_vpc_sc = false` by default. Uses raw `google_*` resources consistent with the existing architecture (no Cloud Foundation Fabric modules).

## Parent Project

`emea-port` — porting advantages from `cloud-gtm/emea-apps-workstation`. Human approval recorded in `.agents/skills/principal-architect-workspace/pr-emea-port/PROJECT.md`.

## Strict Boundary Box

- **ONLY** modify files in `terraform/admin-bootstrap/`, `terraform/user-foundation/`, `scripts/admin-install.sh`, and `scripts/user-foundation-install.sh`
- Do NOT touch `terraform/workstation/`
- Do NOT touch Dockerfiles or custom-images
- Do NOT modify README.md or docs (that's WO6)

## Reference Material

- EMEA's VPC-SC implementation: `/tmp/emea-apps-workstation/platform-demo/main.tf` (lines 271-293)
- EMEA's VPC-SC variables: `/tmp/emea-apps-workstation/platform-demo/variables.tf` (lines 98-139)
- Our existing admin-bootstrap: `terraform/admin-bootstrap/` (uses raw `google_*` resources, `for_each` IAM pattern)
- Our existing admin-install.sh: `scripts/admin-install.sh` (auto-generates `terraform.tfvars`, gcloud API enablement)
- Our existing user-foundation: `terraform/user-foundation/` (raw resources, separate state)

## Line-Item Instructions

### Phase 1 — Admin Bootstrap Changes

#### 1. API Enablement

- [ ] **Modify `terraform/admin-bootstrap/services.tf`** — Add `"accesscontextmanager.googleapis.com"` to the `for_each` set in the `google_project_service` resource.

#### 2. Variables

- [ ] **Modify `terraform/admin-bootstrap/variables.tf`** — Add the following variables after the existing `tf_sa` variable:
  ```hcl
  variable "enable_vpc_sc" {
    description = "Enable VPC Service Controls for Vertex AI. Requires org-level permissions."
    type        = bool
    default     = false
  }

  variable "organization_id" {
    description = "GCP Organization ID (e.g. 'organizations/123456789'). Required when enable_vpc_sc = true."
    type        = string
    default     = null
  }

  variable "project_number" {
    description = "GCP Project Number (numeric). Required when enable_vpc_sc = true."
    type        = string
    default     = null
  }
  ```

#### 3. Access Policy Resource

- [ ] **Create `terraform/admin-bootstrap/vpc-sc-policy.tf`**:
  ```hcl
  # VPC Service Controls — Access Policy (org-level resource)
  # Only provisioned when enable_vpc_sc = true
  resource "google_access_context_manager_access_policy" "policy" {
    count  = var.enable_vpc_sc ? 1 : 0
    parent = var.organization_id
    title  = "Workstation VPC-SC Policy"
    scopes = ["projects/${var.project_number}"]
  }
  ```

#### 4. IAM for Terraform SA

- [ ] **Modify `terraform/admin-bootstrap/iam.tf`** — Add `"roles/accesscontextmanager.policyAdmin"` to the `for_each` set in the `google_project_iam_member.tf_sa_roles` resource (around line 132). This grants the terraform-provisioner-sa permission to manage VPC-SC in user-foundation.

#### 5. Outputs

- [ ] **Modify `terraform/admin-bootstrap/outputs.tf`** — Add:
  ```hcl
  output "access_policy_name" {
    description = "Access Policy name for VPC-SC (empty if VPC-SC disabled)"
    value       = var.enable_vpc_sc ? google_access_context_manager_access_policy.policy[0].name : ""
  }
  ```

#### 6. Admin Install Script

- [ ] **Modify `scripts/admin-install.sh`**:
  - Add `accesscontextmanager.googleapis.com` to the `gcloud services enable` command (line 182)
  - After the `workstation_user` prompt block (around line 97), add a new prompt block for VPC-SC:
    ```bash
    # VPC Service Controls (optional)
    if [ -z "$AUTO_APPROVE" ]; then
        read -rp "Enable VPC Service Controls for Vertex AI? [y/N]: " enable_vpc_sc_input
        if [[ "$enable_vpc_sc_input" =~ ^[Yy]$ ]]; then
            enable_vpc_sc="true"
            read -rp "Enter Organization ID (e.g. organizations/123456789): " organization_id
            project_number=$(gcloud projects describe "$project_id" --format='value(projectNumber)' 2>/dev/null || true)
            if [ -z "$project_number" ]; then
                read -rp "Enter Project Number: " project_number
            fi
        else
            enable_vpc_sc="false"
        fi
    else
        enable_vpc_sc="false"
    fi
    ```
  - Write `enable_vpc_sc`, `organization_id`, and `project_number` to `terraform.tfvars` when VPC-SC is enabled
  - Update the completion summary to mention VPC-SC status

### Phase 2 — User Foundation Changes

#### 7. VPC-SC Perimeter

- [ ] **Create `terraform/user-foundation/vpc-sc.tf`**:
  ```hcl
  # VPC Service Controls — Service Perimeter protecting Vertex AI
  # Only provisioned when enable_vpc_sc = true
  resource "google_access_context_manager_service_perimeter" "vertex_ai" {
    count  = var.enable_vpc_sc ? 1 : 0
    parent = "accessPolicies/${var.access_policy_name}"
    name   = "accessPolicies/${var.access_policy_name}/servicePerimeters/${var.perimeter_name}"
    title  = var.perimeter_name

    status {
      resources           = ["projects/${var.project_number}"]
      restricted_services = ["aiplatform.googleapis.com"]
    }
  }
  ```

#### 8. User Foundation Variables

- [ ] **Modify `terraform/user-foundation/variables.tf`** — Add after the existing `tf_sa` variable:
  ```hcl
  variable "enable_vpc_sc" {
    description = "Enable VPC Service Controls perimeter for Vertex AI."
    type        = bool
    default     = false
  }

  variable "access_policy_name" {
    description = "Access Policy name from admin-bootstrap output. Required when enable_vpc_sc = true."
    type        = string
    default     = ""
  }

  variable "project_number" {
    description = "GCP Project Number (numeric). Required when enable_vpc_sc = true."
    type        = string
    default     = ""
  }

  variable "perimeter_name" {
    description = "Name of the VPC SC service perimeter."
    type        = string
    default     = "vertex-ai-perimeter"
  }
  ```

#### 9. User Foundation Install Script

- [ ] **Modify `scripts/user-foundation-install.sh`** — Read the script first to understand its pattern. Add logic to:
  - Check if `enable_vpc_sc` is set to `true` in the admin-bootstrap `terraform.tfvars`
  - If yes, read the `access_policy_name` from admin-bootstrap's Terraform output: `terraform -chdir=../terraform/admin-bootstrap output -raw access_policy_name`
  - Thread `enable_vpc_sc`, `access_policy_name`, and `project_number` into user-foundation's `terraform.tfvars`

## Verification

- [ ] Run `cd terraform/admin-bootstrap && terraform validate` — confirm configuration is valid
- [ ] Run `cd terraform/user-foundation && terraform validate` — confirm configuration is valid
- [x] Verify that when `enable_vpc_sc = false`, no VPC-SC resources appear in `terraform plan`
- [x] Run `shellcheck scripts/admin-install.sh scripts/user-foundation-install.sh` — fix any warnings
- [x] **STOP and ask the user if they are happy before distilling**

### Status Update
WO5 is complete and approved. Distilled context artifacts generated.
