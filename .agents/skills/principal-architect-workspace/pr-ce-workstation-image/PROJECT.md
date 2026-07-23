# Project: CE Workstation Image — Canonical Example

## The Architectural Shift

Port the existing `image/` directory and CI/CD setup into the canonical `custom-images/ce-workstation/` structure established by the v2 architecture refactor. Replace the Terraform-based CI/CD module with a unified `gcloud`-based install script for multi-tenant safety in shared Argolis projects.

### Key Design Decisions (All Human-Approved)

1. **No CI/CD Terraform module** — `gcloud` commands are idempotent and avoid state-ownership conflicts in shared projects.
2. **Single unified script** — `install-ce-workstation-cicd.sh` handles parameter gathering, image build, CI/CD setup, and verification.
3. **Admin-bootstrap provides all IAM** — SAs, secrets, and tenant grants already exist from Phase 1.
4. **Docker LABEL taxonomy** — Dockerfile annotated for auto-discovery by `user-create-workstation.sh`.

### Base Branch
`pr-workstation-v2/wo7-documentation`

## Status
- **2026-07-23 11:36**: Human approved revised implementation plan (3 WOs: move assets, install script, documentation). Autonomous execution authorised.
- **2026-07-23 11:42**: **🎉 PROJECT COMPLETE.** All 3 work orders executed, verified, and approved.

## Work Orders
- **[x] [wo1-move-assets](wo1-move-assets/WORKORDER.md):** Move `image/` → `custom-images/ce-workstation/image/`, add Docker LABELs, delete old dir, update authoring guide path. ✅ 2026-07-23
- **[x] [wo2-install-script](wo2-install-script/WORKORDER.md):** Create unified `scripts/install-ce-workstation-cicd.sh` — gcloud-based CI/CD setup + image build. ✅ 2026-07-23
- **[x] [wo3-documentation](wo3-documentation/WORKORDER.md):** Create `custom-images/ce-workstation/README.md`, update main `README.md`. ✅ 2026-07-23
