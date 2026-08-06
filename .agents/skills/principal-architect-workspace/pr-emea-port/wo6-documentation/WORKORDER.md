---
name: emea-port-wo6
description: Handoff instructions for Work Order 6 — Documentation Updates
complexity: standard
---

# WO6: Documentation Updates

You are an expert senior software engineer and execution-focused worker agent. You are NOT the Principal Architect. Do not make high-level architectural decisions, do not branch, and do not plan. Your task is strictly limited to executing the checklist below.

## Objective

Update all project documentation to reflect the new features added in WO1-WO5: layered image architecture (agy-workstation, claude-workstation), batteries-included plugin, max running timeout, VPC Service Controls, and DX polish (Zsh theming, Chrome, extensions, shell history).

## Parent Project

`emea-port` — porting advantages from `cloud-gtm/emea-apps-workstation`. Human approval recorded in `.agents/skills/principal-architect-workspace/pr-emea-port/PROJECT.md`.

## Strict Boundary Box

- **ONLY** modify files: `README.md`, `docs/contributing/image-authoring-guide.md`, `docs/architecture/workstation_scripts_architecture.md`
- Do NOT touch Terraform files
- Do NOT touch Dockerfiles or scripts
- Do NOT create new documentation files

## Line-Item Instructions

### 1. Update README.md

- [x] **Read the current `README.md`** to understand its structure and style.

- [x] **Add a "Container Images" section** (or update the existing one) documenting all three image variants:
  - **`ce-workstation`** — Base developer image. Pre-installed CLI tools (gcloud, terraform, gh, helm, ffmpeg, maven, etc.), Google Chrome, Zsh with Spaceship prompt and auto-suggestions, VS Code with dark theme and pre-installed extensions.
  - **`agy-workstation`** — Layered on ce-workstation. Pre-baked Antigravity plugins (batteries-included: MCP servers, code-reviewer agent, fullstack-architect agent, coding rules, skills). Removes Gemini Code Assist extension. Auto-configures `$HOME/.gemini` on first boot.
  - **`claude-workstation`** — Layered on ce-workstation. Installs Claude Code (`@anthropic-ai/claude-code`). BYOL (Bring Your Own License) — users must supply their own Anthropic credentials. Removes Gemini Code Assist extension.

- [x] **Add a "Layered Image Architecture" subsection** explaining:
  - `ce-workstation` is the universal base
  - Specialized images layer on top using Docker `ARG BASE_IMAGE` pattern
  - A ce-workstation rebuild triggers downstream rebuilds
  - How to build layered images: `install.sh --base-image <URL>`

- [x] **Add/update "Max Running Timeout" documentation**:
  - Explain the `running_timeout` variable (default 12 hours / 43200s)
  - Prevents cost blowout from workstations that never idle
  - Can be set via Docker LABEL or Terraform variable

- [x] **Add a "VPC Service Controls (Optional)" section**:
  - Explain it protects `aiplatform.googleapis.com` behind a VPC-SC perimeter
  - Gated behind `enable_vpc_sc` variable (default `false`)
  - Requires org-level superadmin for Access Policy creation in admin-bootstrap
  - Perimeter created in user-foundation
  - How to enable: set `enable_vpc_sc = true` during admin-install.sh or in terraform.tfvars

- [x] **Update the DX features list** mentioning:
  - Zsh with Spaceship prompt, autosuggestions, syntax highlighting
  - VS Code dark theme and Zsh terminal defaults on first boot
  - Seeded shell history with common commands
  - `code .` command works from terminal
  - Google Chrome pre-installed
  - Excalidraw extension pre-installed

### 2. Update Image Authoring Guide

- [x] **Read `docs/contributing/image-authoring-guide.md`** to understand its current structure.

- [x] **Add a "Layered Images" section** explaining:
  - How to create a new layered image extending ce-workstation
  - The `ARG BASE_IMAGE` Dockerfile pattern
  - The `cloudbuild.yaml` pattern with `_BASE_IMAGE` substitution
  - How to add startup scripts to `/etc/workstation-startup.d/`
  - The numbering convention for startup scripts (300-series for base, 302+ for layers)
  - How the `batteries-included` plugin is structured and how to extend it

- [x] **Add a "Docker LABELs" section** documenting all supported labels:
  - `com.google.cloud.workstations.port` (default: 80)
  - `com.google.cloud.workstations.machine_type` (default: e2-standard-4)
  - `com.google.cloud.workstations.idle_timeout` (seconds, default: 21600)
  - `com.google.cloud.workstations.disk_size` (GB, default: 100)
  - `com.google.cloud.workstations.running_timeout` (seconds, default: 43200)

### 3. Update Architecture Document

- [x] **Read `docs/architecture/workstation_scripts_architecture.md`** to understand its current structure.

- [x] **Update the resource inventory** to include:
  - `agy-workstation` and `claude-workstation` container images
  - VPC Service Controls resources (Access Policy, Service Perimeter) — marked as optional
  - `accesscontextmanager.googleapis.com` API

- [x] **Add/update image dependency diagram** showing the layered build chain:
  ```
  ce-workstation (base)
  ├── agy-workstation (layered)
  │   └── batteries-included plugin
  └── claude-workstation (layered)
  ```

- [x] **Update the Phase 1 (Admin Bootstrap)** section to mention:
  - Optional VPC-SC Access Policy provisioning
  - New variables: `enable_vpc_sc`, `organization_id`, `project_number`
  - New IAM role: `roles/accesscontextmanager.policyAdmin` for terraform SA

- [x] **Update the Phase 2 (User Foundation)** section to mention:
  - Optional VPC-SC Service Perimeter
  - New variables: `enable_vpc_sc`, `access_policy_name`, `project_number`, `perimeter_name`

## Verification

- [x] Verify all markdown links are valid (no broken file references)
- [x] Verify all code blocks have correct syntax highlighting language tags
- [x] Verify no duplicate sections were created
- [x] Verify the documentation is consistent with the actual code changes from WO1-WO5
- [x] **STOP and ask the user if they are happy before distilling**

---

## Status Update

- **Status**: COMPLETED
- **Completed At**: 2026-08-06T11:42:10+01:00
- **Summary**:
  - `README.md`, `docs/contributing/image-authoring-guide.md`, and `docs/architecture/workstation_scripts_architecture.md` fully updated and synchronized with WO1-WO5 capabilities.
  - Verification checklist fully passed.
  - User/Principal Architect approval received.
  - Git commit created: `docs: update README, image authoring guide, and architecture docs for EMEA port features`.
  - Output distilled into `.agents/skills/principal-architect-workspace/pr-emea-port/wo6-documentation/` via `@distillery` format (`context_bridge.md`, `sessions.md`, `context_artifacts/`).

