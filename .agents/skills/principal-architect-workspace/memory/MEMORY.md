# Principal Architect Memory Index

> **Last updated:** 2026-08-06  
> **Current branch:** `main`  
> **Repository:** `matthewmcneill/my-workstation-refactor` (origin) ← fork of `cloud-gtm/my-workstation` (upstream)

---

## Repository Architecture

This repo implements a **4-phase, decoupled, multi-workstation platform** for Google Cloud Argolis environments:

| Phase | Terraform Module | Persona |
|-------|-----------------|---------|
| 1 — Admin Bootstrap | `terraform/admin-bootstrap/` | Admin (Project Owner) |
| 2 — User Foundation | `terraform/user-foundation/` | User (least privilege) |
| 3 — User Workspace | `terraform/workstation/` | User (per-workstation) |
| 4 — Image CI/CD | `custom-images/<name>/terraform/` | Disjoint pipeline |

**Custom images directory:** `custom-images/` (ce-workstation, agy-workstation, claude-workstation)

---

## Active Projects

### 1. emea-port
- **Directory:** [pr-emea-port/PROJECT.md](pr-emea-port/PROJECT.md)
- **Status:** ✅ COMPLETE (2026-08-06)
- **Description:** Port 18 EMEA Apps Workstation advantages into the v2 architecture — layered images, DX polish, batteries-included plugin, VPC Service Controls, running timeout.
- **Base branch:** `main`
- **Branches (all merged to main):**
  - `emea-port/wo1-dx-polish` → Zsh theming, Chrome, VS Code defaults, shell history
  - `emea-port/wo2-layered-images` → agy-workstation and claude-workstation layered images
  - `emea-port/wo3-batteries-plugin` → MCP servers, agents, rules, skills in agy-workstation
  - `emea-port/wo4-running-timeout` → Max running timeout in Terraform
  - `emea-port/wo5-vpc-sc` → Optional VPC Service Controls for Vertex AI
  - `emea-port/wo6-documentation` → README, image authoring guide, architecture docs
- **Key commits on main:** `e616da4`→`527a77d` (2026-08-06)
- **Post-project fixes (also on main, 2026-08-06):** VPC-SC org ID normalization, interactive org selector (`4a3a285`→`67ec6ff`)

### 7. gemini-enterprise
- **Directory:** [pr-gemini-enterprise/PROJECT.md](pr-gemini-enterprise/PROJECT.md)
- **Status:** ✅ COMPLETE (2026-08-07)
- **Description:** Enable Gemini Enterprise licensing prerequisites — APIs, IAM roles, deprecated gemini-cli cleanup, STATUS.md documentation.
- **Base branch:** `tfvars-propagation/wo4-workstation-propagation` (stacks on PR #20)
- **Branches:**
  - `gemini-enterprise/wo1-terraform-prereqs` → 3 APIs + 3 IAM bindings (`dd3ef4f`)
  - `gemini-enterprise/wo2-image-cleanup-docs` → Remove gemini-cli, update STATUS.md (`597af29`)
- **Key decisions:** serviceUsageAdmin not needed (admin phase handles APIs); aiplatform.user added to workstation SA for headless AG; console-only steps documented not automated.

### 2. tfvars-propagation
- **Directory:** [pr-tfvars-propagation/PROJECT.md](pr-tfvars-propagation/PROJECT.md)
- **Status:** 🟡 IN PROGRESS (2026-08-06)
- **Description:** Replace shell-based tfvars propagation (grep/sed/terraform output) with Terraform-native `templatefile()` + `local_file` pattern (Cloud Foundation Fabric FAST). Addresses danistrebel's PR #14 review feedback.
- **Base branch:** `emea-port/pr5-docs-fixes` (stacks on existing emea-port PR #19)
- **Branches:**
  - `tfvars-propagation/wo1-terraform-propagation` — template + local_file in admin-bootstrap
  - `tfvars-propagation/wo2-script-simplification` — simplify user-foundation-install.sh

---

## Completed Projects (Merged to Main)

### 2. workstation-v2
- **Directory:** [pr-workstation-v2/PROJECT.md](pr-workstation-v2/PROJECT.md)
- **Status:** ✅ COMPLETE (2026-07-23)
- **Description:** Core architecture refactor — monolith → 4-phase decoupled multi-workstation platform with Principle of Least Privilege.
- **Base branch:** `main`
- **Branches (all merged to main):**
  - `pr-workstation-v2/wo0-git-cleanup` — archive superseded branches
  - `pr-workstation-v2/wo1-clean-user-foundation` — strip CI/CD from user-foundation
  - `pr-workstation-v2/wo2-workstation-data-sources` — GCP data sources for inter-phase state
  - `pr-workstation-v2/wo3-multi-workstation` — `active-workstations/` dynamic pattern
  - `pr-workstation-v2/wo4-argolis-fixes` — Argolis blockers (PAT, project refs)
  - `pr-workstation-v2/wo5-admin-bootstrap-param` — parameterised admin-bootstrap
  - `pr-workstation-v2/wo6-foundation-script` — simplified user-foundation.sh
  - `pr-workstation-v2/wo7-documentation` — full architecture docs, ADRs, README
- **Key design decisions:** CI/CD disjoint from user-foundation; admin provisions all IAM upfront; target project parameterised; inter-phase state via GCP data sources (Option D hybrid).

### 3. ce-workstation-image
- **Directory:** [pr-ce-workstation-image/PROJECT.md](pr-ce-workstation-image/PROJECT.md)
- **Status:** ✅ COMPLETE (2026-07-23)
- **Description:** Port `image/` into canonical `custom-images/ce-workstation/` structure with `gcloud`-based CI/CD install script.
- **Base branch:** `pr-workstation-v2/wo7-documentation` (stacked on workstation-v2)
- **Branches (all merged to main):**
  - `ce-workstation-image/wo1-move-assets` — move image/, add Docker LABELs
  - `ce-workstation-image/wo2-install-script` — gcloud-based CI/CD install script
  - `ce-workstation-image/wo3-documentation` — CE image README + main README update

---

## Upstream Contribution Stack (Merged to upstream `cloud-gtm/my-workstation`)

These PRs were submitted to the **upstream** repo and merged on **2026-07-29** by Alex Moore. They represent the v2 architecture ported back to the canonical upstream:

| PR # | Branch | Description | Commit | Status |
|------|--------|-------------|--------|--------|
| #7 | `upstream-contrib/pr1-terraform-foundation` | Split monolithic workstation/ into 3-phase IaC | `e12079a` | ✅ Merged |
| #8 | `upstream-contrib/pr2-ce-image` | Move CE image to custom-images/ with LABEL taxonomy | `8e03987` | ✅ Merged |
| #9 | `upstream-contrib/pr3-lifecycle-scripts` | Install/uninstall lifecycle automation for all phases | `ef6e66b` | ✅ Merged |
| #10 | `upstream-contrib/pr4-multi-ws-cicd` | Multi-workstation provisioning and GitHub CI/CD | `3981887` | ✅ Merged |
| #11 | `upstream-contrib/pr5-documentation` | Architecture docs, ADRs, image authoring guide | `0c4e9f1` | ✅ Merged |
| #12 | `upstream-contrib/pr6-antigravity-image` | Antigravity GUI desktop workstation image (experimental) | `c4cf587` | ✅ Merged |
| #13 | `upstream-contrib/pr7-cloud-shell-hardening` | Cloud Shell hardening, AI Platform auth, CI/CD-first | `51fb33d` | ✅ Merged |

**Note:** `upstream-contrib/pr7-cloud-shell-hardening` is also tracked on `upstream/upstream-contrib/pr6-antigravity-image` remote branch.

---

## Archived Projects (Superseded)

### 4. admin-bootstrap-refactor
- **Directory:** [pr-admin-bootstrap-refactor/PROJECT.md](pr-admin-bootstrap-refactor/PROJECT.md)
- **Status:** 🔴 SUPERSEDED by `workstation-v2` (2026-07-17 → 2026-07-21)
- **Description:** Original attempt to split monolith into Admin Bootstrap + User Provisioning. Was the precursor to the full 4-phase v2 architecture.
- **Branches (remote only, not on main):**
  - `origin/admin-bootstrap-refactor/wo1-admin-bootstrap`
  - `origin/admin-bootstrap-refactor/wo1-terraform-refactor`
  - `origin/admin-bootstrap-refactor/wo2-helper-scripts` (→ also `origin/upstream-pr1-admin-bootstrap`)
  - `origin/admin-bootstrap-refactor/wo2-user-workspace`
  - `origin/admin-bootstrap-refactor/wo3-automation-scripts`
  - `origin/admin-bootstrap-refactor/wo4-tenant-shift` (incomplete)
  - `archive/admin-bootstrap-refactor/wo2-user-workspace` (local archive)
- **Work Orders:** wo1–wo3 complete, wo4 incomplete.
- **Historical PRs on origin:** PR #1 (`wo1-terraform-refactor`), PR #2 (`wo2-helper-scripts`)
- **Note:** `origin/HEAD` still points to `origin/admin-bootstrap-refactor/wo2-user-workspace` — this is a stale remote default.

### 5. antigravity-workstation
- **Directory:** [pr-antigravity-workstation/PROJECT.md](pr-antigravity-workstation/PROJECT.md)
- **Status:** 🔴 SUPERSEDED by `workstation-v2` (completed before v2 took over)
- **Description:** Early architecture refactor to split into Admin Bootstrap, User Foundation, User Workspace + disjoint Image CI/CD. Concepts were absorbed into workstation-v2.
- **Branches (remote only):**
  - `origin/pr-antigravity-workstation/wo1-admin-bootstrap`
  - `origin/pr-antigravity-workstation/wo1-configurable-port`
  - `origin/pr-antigravity-workstation/wo2-argolis-docs`
  - `origin/pr-antigravity-workstation/wo2-user-foundation`
  - `origin/pr-antigravity-workstation/wo3-user-workspace`
  - `origin/pr-antigravity-workstation/wo4-script-refactor`
  - `origin/pr-antigravity-workstation/wo5-documentation`
  - `origin/pr-antigravity-workstation/image-decoupling`
- **Work Orders:** wo1–wo5 all marked complete in PROJECT.md.

### 6. antigravity-workstation-image-decoupling (no PROJECT.md)
- **Status:** 🔴 SUPERSEDED — absorbed into upstream-contrib and emea-port
- **Description:** Attempt to decouple the Antigravity workstation image into its own build pipeline. Replaced by the layered image approach in emea-port.
- **Branches (remote only):**
  - `origin/pr-antigravity-workstation-image-decoupling/wo1-shift-artifact-registry`
  - `origin/pr-antigravity-workstation-image-decoupling/wo2-gut-cicd-logic`
  - `origin/pr-antigravity-workstation-image-decoupling/wo3-dynamic-installer` (→ also `origin/upstream-pr2-image-decoupling`)

---

## Other Notable Branches

| Branch | Description | Status |
|--------|-------------|--------|
| `development` | Tracking `upstream/development` — contains all upstream merged PRs | Synced to upstream |
| `origin/docs-reorganization` | One-off docs reorganisation branch | Remote only, stale |
| `origin/upstream-pr1-admin-bootstrap` | Alias for `admin-bootstrap-refactor/wo2-helper-scripts` | Superseded |
| `origin/upstream-pr2-image-decoupling` | Alias for image-decoupling `wo3-dynamic-installer` | Superseded |
| `origin/upstream-pr3-canonical-image` | Canonical image documentation + CI/CD extraction | Remote only |
| `antigravity-workstation/wo1-image-scaffold` | Local branch, merged to main | Historical |

---

## Chronological Timeline

| Date | Event |
|------|-------|
| 2026-07-17 | `admin-bootstrap-refactor` project started — wo1 through wo3 completed |
| 2026-07-20–21 | `upstream-pr` branches created; `docs-reorganization`; image decoupling work |
| 2026-07-21 | Origin PRs #1, #2 merged on `matthewmcneill/my-workstation-refactor` |
| 2026-07-23 | `workstation-v2` project created and fully completed (8 WOs in ~19 min) |
| 2026-07-23 | `ce-workstation-image` project completed (3 WOs), stacked on workstation-v2 |
| 2026-07-24 | Extensive hotfix session — Cloud Shell hardening, KasmVNC fixes, Antigravity auth, teardown scripts |
| 2026-07-24 | Antigravity GUI desktop image added (`c4cf587`) |
| 2026-07-27 | Service account impersonation restored; provisioning modes documentation |
| 2026-07-29 | Upstream PRs #7–#13 merged into `cloud-gtm/my-workstation` by Alex Moore |
| 2026-08-06 | `upstream/development` synced into `main`; antigravity image separated then reverted |
| 2026-08-06 | `emea-port` project created and fully completed (6 WOs) — DX polish, layered images, VPC-SC |
| 2026-08-06 | Post-project VPC-SC fixes committed directly to main |

---

## Quick Navigation

| What you need | Where to look |
|---------------|---------------|
| Full v2 architecture decisions | [pr-workstation-v2/PROJECT.md](pr-workstation-v2/PROJECT.md) |
| CE image canonical structure | [pr-ce-workstation-image/PROJECT.md](pr-ce-workstation-image/PROJECT.md) |
| EMEA feature porting details | [pr-emea-port/PROJECT.md](pr-emea-port/PROJECT.md) |
| Original admin-bootstrap attempt | [pr-admin-bootstrap-refactor/PROJECT.md](pr-admin-bootstrap-refactor/PROJECT.md) |
| Early antigravity architecture | [pr-antigravity-workstation/PROJECT.md](pr-antigravity-workstation/PROJECT.md) |
| Any WO's execution artifacts | `pr-<project>/wo<N>-<topic>/context_bridge.md` |
| Worker session logs | `pr-<project>/wo<N>-<topic>/sessions.md` |
