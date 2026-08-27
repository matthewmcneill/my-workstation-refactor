# Project: Textual TUI Installer

> **Created:** 2026-08-27
> **Status:** 🟡 IN PROGRESS — WO1/6
> **Base branch:** `main`
> **Human Approval:** ✅ Approved (implementation plan reviewed and approved with feedback incorporated)

## Objective

Build a Textual-based terminal UI installer (`installer/` directory) that replaces the interactive shell scripts with a unified, navigable, multi-flow experience. The TUI is fully independent — no delegation to existing `scripts/*.sh`. Four flows: Admin Bootstrap, User Foundation, Workstation Management, CI/CD Setup.

Design document: See conversation `7ce9d5e1-b32a-4267-9bc7-6f1d06864af7` implementation_plan.md.

## Key Design Decisions (from user review)

1. **TUI is fully independent** — does NOT shell out to existing `scripts/*.sh`
2. **Option C for TF execution** — generate config + offer "Deploy Now" with streaming + "Copy Commands"
3. **CI/CD is a first-class flow** — reimplemented natively in Python, not delegated
4. **Docker labels as intelligent defaults** — pre-populate when available, manual entry when not, with source tracking
5. **uv + pyproject.toml** for Python dependency management
6. **Scripts not deleted** — but TUI shares no code with them; they may be removed later

## Work Order Ledger

- **[/] [wo1-core-and-packaging](wo1-core-and-packaging/WORKORDER.md):** Core modules (`core/`), shared widgets, app skeleton, pyproject.toml, styles
- **[ ] [wo2-admin-flow](wo2-admin-flow/WORKORDER.md):** Admin Bootstrap screens (preflight, configure, review, deploy)
- **[ ] [wo3-foundation-flow](wo3-foundation-flow/WORKORDER.md):** User Foundation screens (preflight, configure, review, deploy)
- **[ ] [wo4-workstation-flow](wo4-workstation-flow/WORKORDER.md):** Workstation Management screens (dashboard, create wizard, destroy, nuke)
- **[ ] [wo5-cicd-flow](wo5-cicd-flow/WORKORDER.md):** CI/CD Setup screens (prerequisites, image triggers, status)
- **[ ] [wo6-home-screen-and-polish](wo6-home-screen-and-polish/WORKORDER.md):** Home screen with status detection, flow navigation, final integration, tests

## Modules & Components

| Module | Files | Description |
|---|---|---|
| `installer/core/` | config.py, gcloud.py, terraform.py, validation.py, docker_labels.py, cloudbuild.py | Reusable infrastructure logic |
| `installer/widgets/` | preflight_panel.py, tfvars_preview.py, terraform_log.py, step_progress.py, image_selector.py | Shared TUI widgets |
| `installer/screens/admin/` | preflight.py, configure.py, review.py, deploy.py | Admin Bootstrap flow |
| `installer/screens/foundation/` | preflight.py, configure.py, review.py, deploy.py | User Foundation flow |
| `installer/screens/workstation/` | dashboard.py, create.py, destroy.py, nuke.py | Workstation Management flow |
| `installer/screens/cicd/` | prerequisites.py, image_triggers.py, status.py | CI/CD Setup flow |
| `installer/screens/` | home.py | Home screen with status + navigation |

## Concurrency Analysis

All WOs are **strictly serial** — each builds on code from the previous WO. No parallelisation possible without merge conflicts.

## Session Log

### 2026-08-27 — Project Creation
- Full design review of 27 shell scripts completed
- Terraform infrastructure analysed (4-phase architecture)
- Textual TUI skill loaded and patterns documented
- Implementation plan created, reviewed by user, feedback incorporated
- Key feedback: TUI independent, CI/CD first-class, intelligent defaults pattern
- PA project decomposed into 6 sequential WOs
