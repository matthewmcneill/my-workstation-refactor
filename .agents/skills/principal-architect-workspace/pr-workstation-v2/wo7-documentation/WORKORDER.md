---
name: workstation-v2-wo7
description: Handoff instructions for Work Order 7 - Architecture Documentation
complexity: standard
---

You are an expert senior software engineer and execution-focused worker agent. You are NOT the Principal Architect. Do not make high-level architectural decisions, do not branch, and do not plan. Your task is strictly limited to executing the checklist below.

## Objective
Update all documentation to reflect the finalised 4-phase architecture. Rewrite stale docs, create the image-authoring guide, add IAM rationale, and add lifecycle/teardown guidance.

## Strict Boundary Box
- Only modify files in `docs/`, `README.md`, and `.agents/skills/principal-architect-workspace/`.
- Do NOT modify `terraform/` or `scripts/`.

## Tooling Constraints
- Use standard terminal commands for file manipulation.
- No compilation or validation needed — documentation only.

## Line-Item Instructions

### Core Architecture Doc
- [x] Rewrite `docs/architecture/workstation_scripts_architecture.md` to accurately describe the 4-phase architecture:
  1. **Phase 1 — Admin Bootstrap**: IAM + APIs + runtime SA + PAT secret
  2. **Phase 2 — User Foundation**: VPC + Cluster + Artifact Registry (NO CI/CD)
  3. **Phase 3 — Workstation Provisioning**: Generic module, `active-workstations/` pattern, data source discovery, Docker label extraction
  4. **Phase 4 — Image Authoring**: Disjoint, self-contained packages under `custom-images/<name>/`
- [x] Include the interface contract (naming conventions table).
- [x] Include the state bucket naming conventions.

### Image Authoring Guide
- [x] Create `docs/contributing/image-authoring-guide.md`:
  - Document the Docker `LABEL` taxonomy: `com.google.cloud.workstations.port`, `com.google.cloud.workstations.machine_type`, `com.google.cloud.workstations.idle_timeout`, `com.google.cloud.workstations.disk_size`
  - Explain the canonical image package structure: `custom-images/<name>/image/` + `custom-images/<name>/terraform/`
  - Provide examples of out-of-band CI/CD (GitHub Actions, standalone Cloud Build)
  - Reference the CE workstation image as a working example

### Test Plan Update
- [x] Update `docs/admin_bootstrap_test_plan.md`:
  - Fix module name references: `terraform/workstation` (not `terraform/user-workspace`)
  - Add Phase 2.5 for `user-foundation`
  - Remove the manual IAM granting step (now automated in admin-bootstrap)
  - Update variable lists to match current code

### IAM Rationale ADR
- [x] Create `docs/architecture/adr_iam_role_rationale.md`:
  - Document why each of the 9 IAM roles is necessary
  - Explain the aggregate surface area has been reviewed against Principle of Least Privilege
  - Note the Argolis-specific constraints that informed the design
  - Flag `roles/secretmanager.admin` and `roles/iam.serviceAccountAdmin` as the broadest grants with justification

### README Update
- [x] Update `README.md` to describe the 4-phase architecture, the quick-start workflow, and the target directory structure.
- [x] Add lifecycle/teardown guidance: when to run uninstall scripts, workstation idle timeout, and a reference to `nuke-all.sh`.

### Lifecycle Script
- [x] Create `scripts/nuke-all.sh` — a convenience script that runs all uninstall scripts in reverse order (workstations → foundation → admin-bootstrap) with confirmation prompts.
- [x] Validate: `bash -n scripts/nuke-all.sh`

## Verification Requirement
- All markdown files must be well-formed (no broken links, no orphaned references).
- `bash -n scripts/nuke-all.sh` must pass.
- Grep for stale references: `grep -rn "user-workspace\|user-install\.sh" docs/ README.md` should return zero results.

---

## Status Update (Completed)
- **Status:** COMPLETED & APPROVED
- **Completed At:** 2026-07-23T10:58:35+01:00
- **Summary:** All documentation and teardown automation line items completed, validated against verification requirements, approved by caller, and distilled to `.agents/skills/principal-architect-workspace/pr-workstation-v2/wo7-documentation/`.

