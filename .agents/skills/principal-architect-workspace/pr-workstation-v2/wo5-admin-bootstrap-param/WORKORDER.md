---
name: workstation-v2-wo5
description: Handoff instructions for Work Order 5 - Admin Bootstrap Project Parameterisation
complexity: standard
---

You are an expert senior software engineer and execution-focused worker agent. You are NOT the Principal Architect. Do not make high-level architectural decisions, do not branch, and do not plan. Your task is strictly limited to executing the checklist below.

## Objective
Make admin-bootstrap support targeting an existing project or creating a new one, with smart defaults derived from the authenticated user's identity. The admin-bootstrap should be a complete one-shot runway.

## Strict Boundary Box
- Only modify files in `terraform/admin-bootstrap/` and `scripts/admin-install.sh`.
- Do NOT modify `terraform/user-foundation/`, `terraform/workstation/`, or other scripts.

## Tooling Constraints
- Use standard terminal commands for file manipulation.
- Validate Terraform with `terraform init -backend=false && terraform fmt && terraform validate` in `terraform/admin-bootstrap/`.
- Validate shell with `bash -n scripts/admin-install.sh`.

## Line-Item Instructions

### Script Changes (`scripts/admin-install.sh`)
- [ ] Add project auto-detection at the top of the script:
  ```bash
  # Detect current user and derive default project name
  current_user=$(gcloud config get-value account 2>/dev/null | cut -d@ -f1)
  default_project="${current_user}-workstations"
  ```
- [ ] Add interactive prompt with smart default:
  ```bash
  read -rp "Enter target project ID [${default_project}]: " project_id
  project_id="${project_id:-$default_project}"
  ```
- [ ] Add project existence check and optional creation:
  ```bash
  if ! gcloud projects describe "$project_id" &>/dev/null; then
    read -rp "Project '$project_id' does not exist. Create it? [y/N]: " create_project
    if [[ "$create_project" =~ ^[Yy]$ ]]; then
      gcloud projects create "$project_id"
      # Link billing account if needed
    else
      echo "❌ Project does not exist. Exiting."
      exit 1
    fi
  fi
  ```
- [ ] Ensure `project_id` is propagated to all `terraform` commands via `-var "project_id=${project_id}"` or `terraform.tfvars`.

### Terraform Changes (`terraform/admin-bootstrap/`)
- [ ] Review `terraform/admin-bootstrap/variables.tf` — ensure `project_id` is the primary required variable.
- [ ] Ensure the workstation runtime SA (`my-workstation-sa`) is created in this module with its IAM bindings (Artifact Registry reader, Logging writer, Monitoring writer).
- [ ] Ensure the GitHub PAT secret (`github-pat-secret` in Secret Manager) is created here.
- [ ] Verify all 9 IAM role grants to the tenant user are present and correct.
- [ ] Run `terraform init -backend=false && terraform fmt && terraform validate`.

## Verification Requirement
- `terraform validate` must pass.
- `bash -n scripts/admin-install.sh` must pass.
- The script must correctly derive a default project name from the gcloud identity.

**CRITICAL:** Before distilling or committing, you MUST ask the user if they are happy. Only *after* approval should you invoke the `@distillery` skill to package the state and drop control.
