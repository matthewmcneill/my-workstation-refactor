# ADR: Documentation Structure & Synchronization for EMEA Port Features

## Context
Work Orders 1 through 5 added significant capabilities to `my-workstation-v2`:
- WO1: DX enhancements (Zsh + Spaceship prompt, autosuggestions, syntax highlighting, seeded shell history, Chrome, VS Code dark theme and terminal defaults, `code .` CLI link, Excalidraw extension, developer tools).
- WO2: Layered Image Architecture (`ce-workstation` base, `agy-workstation`, `claude-workstation` using `ARG BASE_IMAGE`).
- WO3: Batteries-included plugin (MCP servers, agents, rules, skills pre-baked in `agy-workstation`).
- WO4: Max running timeout (`running_timeout` variable, default 12h / 43200s).
- WO5: Optional VPC-SC protecting `aiplatform.googleapis.com` behind a service perimeter (`enable_vpc_sc` variable).

WO6 synchronized all project documentation with these 5 implementation phases.

## Decisions

1. **Central README Updates**:
   - Expanded image listings from simple table to a dedicated **Container Images** section detailing all 4 variants (`ce-workstation`, `agy-workstation`, `claude-workstation`, `antigravity-workstation`).
   - Added **Layered Image Architecture** subsection explaining base vs layered dependency, rebuild cascades, and `--base-image` overrides.
   - Added **Developer Experience (DX) Features** section detailing terminal, shell, and editor enhancements.
   - Added **Operations & Security** section covering **Max Running Timeout** and **VPC Service Controls (Optional)**.
   - Updated Repository Structure and Script Reference tables.

2. **Image Authoring Guide (`docs/contributing/image-authoring-guide.md`)**:
   - Added **Layered Images** section detailing `ARG BASE_IMAGE` Dockerfile pattern, Cloud Build `_BASE_IMAGE` substitution, startup script `/etc/workstation-startup.d/` 300-series (base) vs 302+ (layered) numbering convention, and `batteries-included` plugin sync structure.
   - Updated **Docker `LABEL` Metadata Taxonomy** table to document `com.google.cloud.workstations.running_timeout` (`43200`s / 12h default).

3. **Architecture Specification (`docs/architecture/workstation_scripts_architecture.md`)**:
   - Added **Image Build Dependency Chain** diagram.
   - Updated 4-phase overview and Phase 1/Phase 2 descriptions to detail optional VPC-SC Access Policy and Service Perimeter provisioning.
   - Updated Resource Inventory and Interface Contract table to list all newly supported resources (`accesscontextmanager.googleapis.com` API, Access Policy, Service Perimeter, layered container images).

## Trade-offs & Consequences
- **Maintainability**: Documentation remains strictly aligned with actual IaC code and Docker scripts across all 4 phases.
- **Portability**: All documentation uses repo-relative paths and standardized markdown links without local file path leaks.
