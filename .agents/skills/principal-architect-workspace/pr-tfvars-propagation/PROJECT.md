# Project: tfvars-propagation — Terraform-Native Variable Propagation

## Overview

Replace brittle shell-based tfvars propagation (`grep`/`sed`/`cut`/`terraform output`) between Terraform stages with the Terraform-native `templatefile()` + `local_file` pattern (Cloud Foundation Fabric FAST). This is a direct response to [danistrebel's PR #14 review feedback](https://github.com/cloud-gtm/emea-apps-gke-yyy/blob/main/infra/0-project/templates/terraform.auto.tfvars.tpl).

**Scope:** admin-bootstrap → user-foundation propagation only (Phase A from the [analysis](file:///Users/mattmcneill/.gemini/antigravity/brain/f56cf390-33d6-45d6-885c-f738200f35c3/tfvars_propagation_analysis.md)). user-foundation → workstation propagation deferred (requires separate per-instance generation refactor).

**Base branch:** `emea-port/pr5-docs-fixes` (stacks on existing emea-port PR #19)

## Bugs Fixed

1. **Orphaned `project_number` grep** — `user-foundation-install.sh` L54 greps for `project_number` from admin-bootstrap/terraform.tfvars, but it's never written there. Dead code.
2. **Orphaned `tf_sa` grep** — `user-foundation-install.sh` L52 greps for `tf_sa` from admin-bootstrap/terraform.tfvars, but it's never written there. Always falls back to `terraform output`.
3. **Silent error suppression** — `terraform output -raw ... 2>/dev/null || echo ""` masks real failures.

## Status Log

- **2026-08-06 16:34:** Project created. Decomposition pending user approval.
- **2026-08-06 16:39:** User approved 2-WO decomposition + test plan. Spawning WO1.

---

## Work Order Ledger

### Phase A: Terraform-Side Propagation Infrastructure
- **[ ] [wo1-terraform-propagation](wo1-terraform-propagation/WORKORDER.md):** Add `templatefile()` + `local_file` to admin-bootstrap, generating `terraform/user-foundation/terraform.auto.tfvars` on apply.

### Phase B: Shell Script Simplification
- **[ ] [wo2-script-simplification](wo2-script-simplification/WORKORDER.md):** Remove all grep/sed/terraform-output parsing from `user-foundation-install.sh`. Script trusts the auto-generated tfvars and only handles user-specific inputs + terraform init/apply.

---

## Dependency Graph

```
emea-port/pr5-docs-fixes (PR #19 — base)
       │
       ▼
wo1-terraform-propagation ─── (Terraform template + local_file in admin-bootstrap)
       │
       ▼
wo2-script-simplification ─── (depends on wo1: script can only drop grep logic after auto-tfvars exists)
```

**Concurrency analysis:** These MUST be serialized. WO2 removes the shell parsing that WO1's Terraform-native approach replaces. They touch different file types (`.tf` vs `.sh`) but WO2's correctness depends on WO1's template being in place.

## Key Design Decisions

1. **Template renders on `terraform apply`** — admin-bootstrap's `local_file` writes `user-foundation/terraform.auto.tfvars` as a side-effect of apply. This is the FAST pattern.
2. **`terraform.auto.tfvars` is gitignored** — the existing `.gitignore` already excludes `*.tfvars`. The auto-generated file is a build artifact, not source.
3. **`project_number` stays as a data source** — `user-foundation/vpc-sc.tf` already uses `data.google_project.current.number`. No variable needed. The orphaned script grep is simply deleted.
4. **Script still handles user-specific inputs** — `user-foundation-install.sh` still prompts for `project_id` and `region` (or accepts CLI flags). These are user inputs, not propagated values. But `tf_sa`, `enable_vpc_sc`, and `access_policy_name` come from the auto-generated tfvars.
5. **Script reads auto-tfvars for gcloud commands** — the script needs `project_id` and `region` for `gcloud services enable` and state bucket creation. After WO1, it can read these from `terraform.auto.tfvars` (which is already on disk after admin-bootstrap apply), falling back to CLI flags/prompts.
