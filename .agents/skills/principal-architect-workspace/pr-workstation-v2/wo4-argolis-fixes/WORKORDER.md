---
name: workstation-v2-wo4
description: Handoff instructions for Work Order 4 - Argolis Compliance Fixes
complexity: standard
---

You are an expert senior software engineer and execution-focused worker agent. You are NOT the Principal Architect. Do not make high-level architectural decisions, do not branch, and do not plan. Your task is strictly limited to executing the checklist below.

## Objective
Fix the two Argolis compliance blockers and one high-priority warning identified in the compliance review. These are script-level changes only.

## Strict Boundary Box
- Only modify files in `scripts/`.
- Do NOT modify any `terraform/` files.
- Do NOT modify documentation (that's WO7).

## Tooling Constraints
- Use standard terminal commands for file manipulation.
- Validate using `bash -n scripts/*.sh`.

## Line-Item Instructions

### BLOCKER 1: Fix GitHub PAT Instructions
- [x] In `scripts/admin-install.sh`, find the section that instructs users to create a GitHub PAT.
- [x] Update the instructions to explicitly state:
  - Use a **fine-grained Personal Access Token**, NOT a classic token.
  - Set expiration to **maximum 30 days**.
  - Required permissions: `Contents: Read-only` and `Metadata: Read-only` on the specific repository.
  - Add a note: *"⚠️ Argolis Policy: PATs must be fine-grained with max 30-day expiry. You will need to rotate this token before it expires."*

### BLOCKER 2: Remove Hardcoded Project References
- [x] Search ALL scripts for hardcoded references to personal projects:
  ```bash
  grep -rn "mattmcneill-collab-agy\|mattmcneill" scripts/
  ```
- [x] Remove or replace every occurrence:
  - If it's an image reference, replace with a placeholder comment indicating the user should select from their Artifact Registry.
  - If it's a project reference, replace with the dynamic `${project_id}` variable.
- [x] Verify no hardcoded personal references remain: `grep -rn "mattmcneill" scripts/` should return zero results.

### WARNING: Add Email Domain Validation
- [x] Create a reusable bash function (in a shared location or inline in each relevant script) for Argolis identity validation:
  ```bash
  validate_argolis_email() {
    local email="$1"
    if [[ ! "$email" =~ @gcp\.altostrat\.com$ ]] && [[ ! "$email" =~ @googlecloud\.corp-partner\.google\.com$ ]]; then
      echo "❌ Error: '$email' is not a valid Argolis identity."
      echo "   Allowed domains: @gcp.altostrat.com, @googlecloud.corp-partner.google.com"
      exit 1
    fi
  }
  ```
- [x] Add this validation wherever `workstation_user` email is collected (in `user-create-workstation.sh` from WO3, and any other script that prompts for user email).
- [x] Validate using `bash -n` on all modified scripts.

## Verification Requirement
- `bash -n scripts/*.sh` must pass for all scripts.
- `grep -rn "mattmcneill" scripts/` must return zero results.
- The PAT instructions must explicitly mention "fine-grained" and "30-day".

**CRITICAL:** Before distilling or committing, you MUST ask the user if they are happy. Only *after* approval should you invoke the `@distillery` skill to package the state and drop control.

## Status Update
- **Status:** Completed & Approved
- **Completed At:** 2026-07-23T10:56:10+01:00
- **Summary:** Fixed PAT instructions, removed hardcoded personal project image references, and implemented Argolis email validation across all script files. Validated using `bash -n` and `grep`. Distilled artifact hierarchy saved to `.agents/skills/principal-architect-workspace/pr-workstation-v2/wo4-argolis-fixes/`.

