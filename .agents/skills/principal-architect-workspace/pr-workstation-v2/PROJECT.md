# Project: Workstation V2 — Decoupled Multi-Workstation Architecture

## The Architectural Shift

We are completing the transformation of the `my-workstation` repository from a monolithic Terraform deployment into a **4-phase, decoupled, multi-workstation platform** that enforces the Principle of Least Privilege for Google Cloud Argolis environments.

### Key Design Decisions (All Human-Approved)

1. **CI/CD is completely disjoint** — removed from `user-foundation`, lives only in `custom-images/<name>/terraform/`.
2. **Admin provisions all IAM upfront** — one-shot runway, user never returns to admin.
3. **Target project is parameterised** — defaults to `<username>-workstations`, can target existing or create new.
4. **Naming conventions with optional overrides** — minimal friction defaults, power user overrides via `terraform.tfvars`.
5. **Multi-workstation (`active-workstations/`)** — in scope. Dynamic image discovery, Docker label extraction, per-WS state isolation.
6. **Inter-phase state sharing** — GCP data sources (Option D hybrid), not filesystem coupling or remote state.

### Base Branch
`main`

## Status
- **2026-07-23 10:27**: Human approved full architecture spec v2 + Argolis compliance review.
- **2026-07-23 10:39**: **Human approved work order decomposition (WO0–WO7).** Autonomous execution authorised. Execution order: WO0 → WO1 → WO2 → WO5 → WO6 → WO3 → WO4 → WO7.
- **2026-07-23 10:58**: **🎉 PROJECT COMPLETE.** All 8 work orders executed, verified, approved, and distilled. Total execution time: ~19 minutes.

## Work Orders
- **[x] [wo0-git-cleanup](wo0-git-cleanup/WORKORDER.md):** Git repository hygiene — archived superseded local branches, established clean `main` base. ✅ 2026-07-23
- **[x] [wo1-clean-user-foundation](wo1-clean-user-foundation/WORKORDER.md):** Stripped CI/CD from `terraform/user-foundation/` — deleted `image-builder.tf`, extracted AR to own file, cleaned variables/services. ✅ 2026-07-23
- **[x] [wo2-workstation-data-sources](wo2-workstation-data-sources/WORKORDER.md):** Refactored `terraform/workstation/` — added data sources for cluster/registry/SA, removed `enable_build_trigger` ternary, added `workstation_name` variable. ✅ 2026-07-23
- **[x] [wo3-multi-workstation](wo3-multi-workstation/WORKORDER.md):** Implemented `active-workstations/` pattern — dynamic image discovery, Docker label extraction, per-WS Terraform workspace with isolated GCS state. ✅ 2026-07-23
- **[x] [wo4-argolis-fixes](wo4-argolis-fixes/WORKORDER.md):** Fixed Argolis blockers — fine-grained PAT instructions, removed hardcoded project refs, added identity domain validation. ✅ 2026-07-23
- **[x] [wo5-admin-bootstrap-param](wo5-admin-bootstrap-param/WORKORDER.md):** Parameterised admin-bootstrap — project auto-detection from gcloud identity, create-or-use flow, smart defaults. ✅ 2026-07-23
- **[x] [wo6-foundation-script](wo6-foundation-script/WORKORDER.md):** Simplified `user-foundation.sh` — removed CI/CD prompts, stripped `--enable-ci` flag, tfvars now only project_id + region. ✅ 2026-07-23
- **[x] [wo7-documentation](wo7-documentation/WORKORDER.md):** Full architecture documentation — 4-phase spec, image-authoring guide, IAM rationale ADR, README rewrite, nuke-all.sh. ✅ 2026-07-23
