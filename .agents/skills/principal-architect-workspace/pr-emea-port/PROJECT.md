# Project: emea-port — Port EMEA Apps Workstation Advantages

## Overview

Port all identified advantages from the [cloud-gtm/emea-apps-workstation](https://github.com/cloud-gtm/emea-apps-workstation) repository into `my-workstation-v2`, adapting each feature to fit our 4-phase persona-based architecture (which EMEA lacks). The EMEA repo was cloned to `/tmp/emea-apps-workstation` for reference.

**Source analysis:** See [comparison_analysis.md](file:///Users/mattmcneill/.gemini/antigravity/brain/a59eb6ab-93e8-4bc3-9651-bf8babaa5d85/comparison_analysis.md) for the full gap analysis.

**Base branch:** `main`

## Scope

18 features identified in the gap analysis. Decomposed into 6 sequential Work Orders that respect dependency ordering (base image changes must land before layered images can build).

## Status Log

- **2026-08-06:** Project created. Decomposition pending user approval.
- **2026-08-06 11:23:** User approved 6-WO decomposition. All open questions resolved. Producing WORKORDERs.

---

## Work Order Ledger

### Phase A: CE Workstation DX Polish (base image)
- **[ ] [wo1-dx-polish](wo1-dx-polish/WORKORDER.md):** Add Zsh theming (Spaceship + plugins), VS Code defaults startup script, seeded shell history, and pre-baked VS Code extensions (Open-VSX method) to the `ce-workstation` base image. Also add `helm`, `ffmpeg`, `maven`, `google-chrome-stable` to the Dockerfile if missing. Adds `code` command symlink.

### Phase B: Layered Image Architecture
- **[ ] [wo2-layered-images](wo2-layered-images/WORKORDER.md):** Refactor the ce-workstation Dockerfile to support `BASE_IMAGE` build arg pattern. Create a new `custom-images/agy-workstation/` layered image (Dockerfile + cloudbuild.yaml) that extends ce-workstation with pre-baked Antigravity plugins, MCP config, startup scripts (`302_init_agy.sh`), and removal of Gemini Code Assist extension. Create `custom-images/claude-workstation/` layered image with Claude Code install and tailored startup scripts. Update `install.sh` scripts to support layered builds with `--base-image` flag.

### Phase C: Batteries-Included Plugin
- **[ ] [wo3-batteries-plugin](wo3-batteries-plugin/WORKORDER.md):** Create the `batteries-included` Antigravity plugin bundle under `custom-images/agy-workstation/image/plugins/` containing: `plugin.json`, `mcp_config.json` (Cloud Logging, Cloud Monitoring, Developer Knowledge MCP servers), `agents/code-reviewer/agent.md`, `agents/fullstack-architect/agent.md`, `rules/git-conventions.md`, `rules/ui-design-system.md`, `skills/rest-api-designer/SKILL.md`, `skills/web-accessibility/SKILL.md`.

### Phase D: Terraform — Max Running Timeout
- **[ ] [wo4-running-timeout](wo4-running-timeout/WORKORDER.md):** Add `max_running_duration` variable and configuration to `terraform/workstation/workstation.tf` and `terraform/workstation/variables.tf`. Default 12 hours (43200s). Update the `user-create-workstation.sh` script to read a `running_timeout` LABEL from container metadata if present.

### Phase E: Terraform — VPC Service Controls (Optional)
- **[ ] [wo5-vpc-sc](wo5-vpc-sc/WORKORDER.md):** Add an optional VPC Service Controls module to `terraform/user-foundation/` protecting `aiplatform.googleapis.com`. Gate behind `enable_vpc_sc` variable (default `false`). Add required variables (`access_policy_id`, `organization_id`, `project_number`, `perimeter_name`). Enable `accesscontextmanager.googleapis.com` API in admin-bootstrap `services.tf`.

### Phase F: Documentation
- **[ ] [wo6-documentation](wo6-documentation/WORKORDER.md):** Update `README.md` with new image variants (agy-workstation, claude-workstation), layered build instructions, VPC-SC setup guide, and running timeout configuration. Update `docs/architecture/workstation_scripts_architecture.md` and the image authoring guide to cover layered image patterns and the batteries-included plugin.

---

## Dependency Graph

```
wo1-dx-polish ─── (base image improvements)
       │
       ▼
wo2-layered-images ─── (depends on wo1: layered images build on ce-workstation)
       │
       ├──▶ wo3-batteries-plugin ─── (depends on wo2: plugin lives in agy-workstation image)
       │
       ▼
wo4-running-timeout ─── (independent of images, but logically follows)
       │
       ▼
wo5-vpc-sc ─── (independent of images, but logically follows)
       │
       ▼
wo6-documentation ─── (depends on all prior WOs being complete)
```

**Concurrency analysis:** WO3 and WO4 *could* run in parallel (different files) but WO3 depends on the directory structure created by WO2. WO4 and WO5 touch different Terraform modules and could run in parallel. Recommended: serialize all for safety given the branching model.
