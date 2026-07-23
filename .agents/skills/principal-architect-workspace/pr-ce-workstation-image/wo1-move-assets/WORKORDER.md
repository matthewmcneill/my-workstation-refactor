---
name: ce-workstation-image-wo1
description: Handoff instructions for Work Order 1 — Move image assets to canonical location
complexity: mechanical
---

# WO1: Move Image Assets

**Role Definition:** You are an expert senior software engineer and execution-focused worker agent. You are NOT the Principal Architect. Do not make high-level architectural decisions, do not branch, and do not plan. Your task is strictly limited to executing the checklist below.

**Objective:** Relocate the `image/` directory to `custom-images/ce-workstation/image/` and add Docker LABEL annotations to the Dockerfile for auto-discovery by the workstation provisioning scripts.

**Parent Project:** `ce-workstation-image` (PR: CE Workstation Image — Canonical Example). Human approval of decomposition recorded in `.agents/skills/principal-architect-workspace/pr-ce-workstation-image/PROJECT.md`.

## Strict Boundary Box

- **ONLY** touch files inside `image/`, `custom-images/ce-workstation/image/`, and `docs/contributing/image-authoring-guide.md`.
- Do **NOT** modify any Terraform files, scripts in `scripts/`, the main `README.md`, or any `.agents/` files.
- Do **NOT** create any branches or make architectural decisions.

## Tooling Constraints

- Use standard file operations (copy, move, delete) — no special tooling required.
- Verify with shell commands as specified below.

## Line-Item Instructions

- [ ] Create directory `custom-images/ce-workstation/image/scripts/`
- [ ] Copy `image/Dockerfile` → `custom-images/ce-workstation/image/Dockerfile`
- [ ] In `custom-images/ce-workstation/image/Dockerfile`, add the following 4 LABEL lines immediately after the `FROM` line (line 1), before the `RUN` block:
  ```dockerfile
  LABEL com.google.cloud.workstations.port="80"
  LABEL com.google.cloud.workstations.machine_type="e2-standard-4"
  LABEL com.google.cloud.workstations.idle_timeout="21600"
  LABEL com.google.cloud.workstations.disk_size="100"
  ```
- [ ] Copy `image/cloudbuild.yaml` → `custom-images/ce-workstation/image/cloudbuild.yaml`
- [ ] In `custom-images/ce-workstation/image/cloudbuild.yaml`, update the `dir:` field from `'image'` to `'custom-images/ce-workstation/image'`
- [ ] Copy `image/scripts/120-install-extensions.sh` → `custom-images/ce-workstation/image/scripts/120-install-extensions.sh` (no modifications)
- [ ] Delete the entire old `image/` directory: `rm -rf image/`
- [ ] In `docs/contributing/image-authoring-guide.md`, update the reference implementation path. Change:
  - `image/Dockerfile` → `custom-images/ce-workstation/image/Dockerfile` (line 59, the link text and path)
  - `../../image/Dockerfile` → `../../custom-images/ce-workstation/image/Dockerfile` (the actual link target)
- [ ] Commit all changes with message: `feat: move image assets to custom-images/ce-workstation/ canonical structure`

## Verification Requirement

Run these commands to verify your work:

```bash
# 1. Verify new files exist
ls -la custom-images/ce-workstation/image/
ls -la custom-images/ce-workstation/image/scripts/

# 2. Verify labels are present
grep "LABEL com.google.cloud.workstations" custom-images/ce-workstation/image/Dockerfile

# 3. Verify cloudbuild.yaml dir path updated
grep "dir:" custom-images/ce-workstation/image/cloudbuild.yaml

# 4. Verify old directory is gone
test ! -d image/ && echo "✅ old image/ removed" || echo "❌ old image/ still exists"

# 5. Verify authoring guide updated
grep "ce-workstation" docs/contributing/image-authoring-guide.md
```

**CRITICAL:** Before distilling or committing, you MUST ask the user if they are happy. Only *after* their approval should you invoke the `@distillery` skill to package the state and drop control.
