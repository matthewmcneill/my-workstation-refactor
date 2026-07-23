---
name: workstation-v2-wo3
description: Handoff instructions for Work Order 3 - Multi-Workstation Active-Workstations Pattern
complexity: architect
---

You are an expert senior software engineer and execution-focused worker agent. You are NOT the Principal Architect. Do not make high-level architectural decisions, do not branch, and do not plan. Your task is strictly limited to executing the checklist below.

## Objective
Implement the multi-workstation `active-workstations/` pattern. Create `user-create-workstation.sh` which dynamically discovers images from Artifact Registry, extracts Docker label metadata, creates per-workstation Terraform workspaces with isolated state, and deploys them. Create the corresponding `user-destroy-workstation.sh`.

## Strict Boundary Box
- Create new files in `scripts/` and `terraform/active-workstations/`.
- Do NOT modify `terraform/workstation/` (the generic module — it was finalised in WO2).
- Do NOT modify `terraform/user-foundation/` or `terraform/admin-bootstrap/`.
- You MAY read existing scripts (`admin-install.sh`, `user-foundation.sh`, `user-workstation.sh`) to match the coding style, flags, and UX conventions.

## Tooling Constraints
- Use standard terminal commands for file creation.
- Validate shell script syntax using `bash -n scripts/user-create-workstation.sh` and `bash -n scripts/user-destroy-workstation.sh`.

## Line-Item Instructions

### `scripts/user-create-workstation.sh`
- [ ] Create the script with standard bash header (`#!/bin/bash`, `set -euo pipefail`)
- [ ] Implement `--help` flag with usage documentation
- [ ] Implement `--auto-approve` flag to skip terraform confirmation prompts
- [ ] Prompt for **workstation name** (e.g., `my-python-ws`). Validate: alphanumeric + hyphens only, max 20 chars.
- [ ] Prompt for **project ID** — detect default from `gcloud config get-value project`.
- [ ] Prompt for **region** — default to `europe-west1`.
- [ ] **Image Discovery**: Build a dynamic image menu:
  1. Start with static list of Google predefined base images:
     - `us-central1-docker.pkg.dev/cloud-workstations-images/predefined/code-oss:latest`
     - `us-central1-docker.pkg.dev/cloud-workstations-images/predefined/base-editor:latest`
  2. Query user's Artifact Registry for custom images:
     ```bash
     gcloud artifacts docker images list \
       "${region}-docker.pkg.dev/${project_id}/${artifact_registry_name}" \
       --format="value(IMAGE)" 2>/dev/null
     ```
  3. Append custom images to the menu with numbering.
  4. User selects by number.
- [ ] **Docker Label Extraction** (for custom images only):
  1. Query the selected image's manifest for labels:
     ```bash
     gcloud artifacts docker images describe "${selected_image}:latest" \
       --format="json(image_summary.labels)" 2>/dev/null
     ```
  2. Parse `com.google.cloud.workstations.port` → `port` variable (default: `80`)
  3. Parse `com.google.cloud.workstations.machine_type` → `machine_type` variable (default: `e2-standard-4`)
  4. Parse `com.google.cloud.workstations.idle_timeout` → `idle_timeout` variable (default: `21600`)
  5. Parse `com.google.cloud.workstations.disk_size` → `disk_size` variable (default: `100`)
  6. If label extraction fails or image is predefined, use defaults.
- [ ] **Workspace Creation**:
  1. Create directory: `terraform/active-workstations/${workstation_name}/`
  2. Generate `main.tf`:
     ```hcl
     module "workstation" {
       source = "../../workstation"
       project_id          = var.project_id
       region              = var.region
       workstation_name    = var.workstation_name
       workstation_user    = var.workstation_user
       workstation_image   = var.workstation_image
       machine_type        = var.machine_type
       idle_timeout        = var.idle_timeout
       workstation_disk_size = var.workstation_disk_size
     }
     ```
  3. Generate `variables.tf` with all the above variables.
  4. Generate `provider.tf` (google + google-beta providers).
  5. Generate `backend.tf` with GCS backend.
  6. Generate `terraform.tfvars` with all discovered/derived values.
- [ ] **State Bucket**: Create GCS bucket `${project_id}-ws-${workstation_name}-tfstate` if it doesn't exist.
- [ ] **Deploy**: Run `terraform init && terraform apply` (with `-auto-approve` if flag set).
- [ ] **Summary**: Print the created workstation details (name, image, cluster, access URL).

### `scripts/user-destroy-workstation.sh`
- [ ] Create the script with standard bash header.
- [ ] Implement `--help` flag.
- [ ] Implement `--auto-approve` flag.
- [ ] Accept workstation name as argument or prompt by listing existing directories under `terraform/active-workstations/`.
- [ ] Run `terraform destroy` in the corresponding `terraform/active-workstations/<name>/` directory.
- [ ] Prompt to optionally delete the state bucket and local directory.

### `.gitignore` and Scaffolding
- [ ] Create `terraform/active-workstations/.gitignore` that ignores `*/` (all runtime-generated workstation directories).
- [ ] Create `terraform/active-workstations/README.md` explaining that this directory contains runtime-generated workstation state.

## Verification Requirement
- `bash -n scripts/user-create-workstation.sh` must pass.
- `bash -n scripts/user-destroy-workstation.sh` must pass.
- The generated `main.tf` template must reference the correct module source path.
- Do NOT run the scripts — they would deploy real infrastructure.

**CRITICAL:** Before distilling or committing, you MUST ask the user if they are happy. Only *after* approval should you invoke the `@distillery` skill to package the state and drop control.

## Status Update (2026-07-23)
- Work Order 3 completed successfully.
- `user-create-workstation.sh` and `user-destroy-workstation.sh` created and verified.
- Active workstations `.gitignore` and `README.md` added.
- Implementation approved by Principal Architect / User.
