# ADR: Documentation Architecture & Teardown Design Decisions

* **Status:** Accepted
* **Date:** 2026-07-23

---

## 1. 4-Phase Architecture Mapping in Core Documentation
* **Decision:** `docs/architecture/workstation_scripts_architecture.md` was rewritten to establish a formal 4-phase model:
  1. Admin Bootstrap (IAM/APIs/SA/Secrets)
  2. User Foundation (VPC/NAT/Cluster/Registry - NO CI/CD)
  3. Workstation Provisioning (Generic module, `active-workstations/` pattern, data source discovery)
  4. Image Authoring (Disjoint out-of-band build pipelines)
* **Rationale:** Decoupling Phase 2 (Foundation) from Phase 4 (Image Authoring) ensures the core infrastructure remains non-opinionated and lightweight while image pipelines scale independently.

## 2. Docker LABEL Taxonomy Standardization
* **Decision:** Standardized on `com.google.cloud.workstations.port`, `com.google.cloud.workstations.machine_type`, `com.google.cloud.workstations.idle_timeout`, and `com.google.cloud.workstations.disk_size`.
* **Rationale:** Annotating image metadata directly inside Dockerfiles enables Phase 3 provisioning scripts (`user-create-workstation.sh`) to automatically configure compute resources without manual user input while providing safe fallbacks (`80`, `e2-standard-4`, `21600`, `100`).

## 3. Granular IAM Rationale ADR
* **Decision:** Documented each of the 9 IAM roles granted by `admin-bootstrap` in a dedicated ADR (`docs/architecture/adr_iam_role_rationale.md`).
* **Rationale:** Provides security auditors and team leads clear justification for `roles/secretmanager.admin` (required for 30-day PAT rotation) and `roles/iam.serviceAccountAdmin` (required for builder/workstation SAs) under Argolis governance policies.

## 4. Phased Reversible Teardown (`scripts/nuke-all.sh`)
* **Decision:** Implemented `nuke-all.sh` to execute teardown in reverse dependency order: `active-workstations` → `user-foundation` → `admin-bootstrap`.
* **Rationale:** Ensures clean deletion of compute instances prior to cluster/network deletion, avoiding orphan resource dependencies during teardown. Supported interactive confirmation (`NUKE`) as well as non-interactive CI automation (`-y` / `--auto-approve`).
