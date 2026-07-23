---
name: workstation-v2-wo0
description: Handoff instructions for Work Order 0 - Git Repository Cleanup
complexity: mechanical
---

You are an expert senior software engineer and execution-focused worker agent. You are NOT the Principal Architect. Do not make high-level architectural decisions, do not branch, and do not plan. Your task is strictly limited to executing the checklist below.

## Objective
Clean up the git repository by archiving superseded branches, verifying the `main` branch is the correct base, and establishing a clean working state for the new PA project.

## Strict Boundary Box
- Do not modify any source code (Terraform, scripts, docs).
- Only perform git operations (branch rename/delete, checkout).
- Do not push to remote — only local operations. The user will push when ready.

## Tooling Constraints
- Use standard `git` commands.
- Use `git branch -m` for local renames and `git branch -D` for local deletes.

## Line-Item Instructions
- [ ] Checkout `main` branch: `git checkout main`
- [ ] Verify `main` is up to date: `git pull origin main`
- [ ] Archive the superseded `admin-bootstrap-refactor/*` local branches (if any exist locally) by renaming them with `archive/` prefix:
  - `admin-bootstrap-refactor/wo1-terraform-refactor` → `archive/admin-bootstrap-refactor/wo1-terraform-refactor`
  - `admin-bootstrap-refactor/wo2-helper-scripts` → `archive/admin-bootstrap-refactor/wo2-helper-scripts`
  - `admin-bootstrap-refactor/wo3-automation-scripts` → `archive/admin-bootstrap-refactor/wo3-automation-scripts`
  - `admin-bootstrap-refactor/wo4-tenant-shift` → `archive/admin-bootstrap-refactor/wo4-tenant-shift`
  - `admin-bootstrap-refactor/wo2-user-workspace` → `archive/admin-bootstrap-refactor/wo2-user-workspace`
  - `admin-bootstrap-refactor/wo1-admin-bootstrap` → `archive/admin-bootstrap-refactor/wo1-admin-bootstrap`
- [ ] Delete any purely local branches that don't have useful uncommitted work (list them first with `git branch` and confirm with user before deleting).
- [ ] Verify `main` is clean: `git status` should show a clean working tree (untracked files are OK).
- [ ] Report the final branch list: `git branch -a`

## Verification Requirement
Run `git status` and `git branch` to confirm the workspace is on `main` with a clean state. Report the full list of remaining local and remote branches to the PA.

**CRITICAL:** Before distilling or committing, you MUST ask the user if they are happy. Only *after* approval should you invoke the `@distillery` skill to package the state and drop control.
- [x] Checkout main branch: git checkout main
- [x] Verify main is up to date: git pull origin main
- [x] Archive the superseded admin-bootstrap-refactor/* local branches:
  - Archived: admin-bootstrap-refactor/wo2-user-workspace -> archive/admin-bootstrap-refactor/wo2-user-workspace
- [x] Delete any purely local branches: None other than archived.
- [x] Verify main is clean: git status clean.
- [x] Report the final branch list: Reported to PA.

## Status Update (2026-07-23)
- Task completed successfully.
- Repository archived and main branch verified.
- Distillation artifacts created.
