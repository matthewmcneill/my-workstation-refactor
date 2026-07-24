# Workstation Architecture Specification (4-Phase Architecture)

To align with the Principle of Least Privilege, strict separation of concerns, and Argolis Cloud Environments policies, the installation and lifecycle of workstation environments are structured into **four distinct phases**.

---

## 4-Phase Architecture Overview

```
 ┌─────────────────────────────────────────────────────────────────────────────┐
 │ Phase 1: Admin Bootstrap (Project Admin)                                    │
 │  • Enables GCP APIs                                                         │
 │  • Grants 10 fine-grained IAM roles to Tenant User                          │
 │  • Creates runtime Service Account (`my-workstation-sa`)                    │
 │  • Creates GitHub PAT Secret (`github-pat-secret`)                          │
 └──────────────────────────────────────┬──────────────────────────────────────┘
                                        │ (IAM & Secrets Established)
                                        ▼
 ┌─────────────────────────────────────────────────────────────────────────────┐
 │ Phase 2: User Foundation (Tenant User)                                      │
 │  • Provisions VPC (`workstation-vpc`), Subnet, Cloud Router & NAT           │
 │  • Provisions Cloud Workstation Cluster (`workstation-cluster`)             │
 │  • Provisions Artifact Registry Repo (`workstation-images`) (NO CI/CD)      │
 └───────────────────┬─────────────────────────────────────┬───────────────────┘
                     │                                     │
                     │ (Network & Cluster Discovered)      │ (Registry Target)
                     ▼                                     ▼
 ┌──────────────────────────────────────┐  ┌───────────────────────────────────┐
 │ Phase 3: Workstation Provisioning   │  │ Phase 4: Image Authoring          │
 │  • Generic module `terraform/workstation`│  │  • Self-contained packages        │
 │  • `active-workstations/<name>/`     │  │  • `custom-images/<name>/`        │
 │  • Data source discovery             │  │  • Out-of-band CI/CD (GHA/Build)  │
 │  • Docker label metadata extraction  │  │  • Pushes to Artifact Registry    │
 └──────────────────────────────────────┘  └───────────────────────────────────┘
```

---

## Phase Breakdown

### Phase 1 — Admin Bootstrap (`terraform/admin-bootstrap`)
* **Persona:** Project Administrator / Owner
* **State Bucket:** `${project_id}-tfstate`
* **Automation Script:** `scripts/admin-install.sh` / `scripts/admin-uninstall.sh`
* **Scope:** Enables core GCP APIs (including AI Platform for Antigravity 2.0), provisions project-level IAM bindings (granting 10 fine-grained roles to the tenant user), creates the runtime service account (`my-workstation-sa`), and creates Secret Manager secret (`github-pat-secret`) for fine-grained GitHub access tokens.

### Phase 2 — User Foundation (`terraform/user-foundation`)
* **Persona:** Tenant User
* **State Bucket:** `${project_id}-foundation-tfstate`
* **Automation Script:** `scripts/user-foundation-install.sh` / `scripts/user-foundation-uninstall.sh`
* **Scope:** Provisions shared project infrastructure required to host workstations. Runs **once** per project environment.
  * Dedicated VPC (`workstation-vpc`), subnet, Cloud Router, and Cloud NAT.
  * Central Cloud Workstation Cluster (`workstation-cluster`).
  * Central Artifact Registry Docker repository (`workstation-images`) for custom images.
  * **Note:** CI/CD triggers are decoupled from foundation to ensure foundation remains lean and non-opinionated.

### Phase 3 — Workstation Provisioning (`terraform/workstation` & `terraform/active-workstations/<name>/`)
* **Persona:** Tenant User
* **State Bucket:** `${project_id}-ws-${workstation_name}-tfstate`
* **Automation Script:** `scripts/user-create-workstation.sh` / `scripts/user-destroy-workstation.sh`
* **Scope:** Deploys individual, isolated Workstation configurations and instances into the established cluster.
  * Uses a generic module (`terraform/workstation`).
  * Provisions instances under `terraform/active-workstations/<workstation_name>/`.
  * Dynamically discovers Phase 1 & 2 infrastructure via GCP Terraform Data Sources (`google_workstations_workstation_cluster`, `google_service_account`, `google_compute_network`).
  * Automatically extracts Docker metadata `LABEL` values from chosen custom images (port, machine type, idle timeout, disk size).

### Phase 4 — Image Authoring (`custom-images/<name>/` or `image/`)
* **Persona:** Developer / Image Author
* **State Bucket:** Independent per image build pipeline
* **Scope:** Completely disjoint, out-of-band container image packaging.
  * Self-contained image definitions under `custom-images/<name>/image/` + optional build IAC under `custom-images/<name>/terraform/` (or global `image/`).
  * Images are built and pushed independently via GitHub Actions or standalone Cloud Build pipelines directly into the Phase 2 Artifact Registry (`workstation-images`).
  * Pushed images embed standardized Docker `LABEL` taxonomy so Phase 3 workstation creation scripts can automatically extract hardware and runtime configuration requirements.

---

## Interface Contract (Naming Conventions)

Inter-phase state sharing is achieved via GCP data source discovery relying on predictable resource naming contracts:

| Resource Type | Standard Resource Name | Provisioned In Phase | Discovered / Consumed By |
| --- | --- | --- | --- |
| VPC Network | `workstation-vpc` | Phase 2 — User Foundation | Phase 2 (Cluster), Phase 3 (Workstations) |
| Subnet | `workstation-subnet` | Phase 2 — User Foundation | Phase 2 (Cluster) |
| Workstation Cluster | `workstation-cluster` | Phase 2 — User Foundation | Phase 3 — Workstation Provisioning |
| Artifact Registry Repo | `workstation-images` | Phase 2 — User Foundation | Phase 4 (Image Builds), Phase 3 (Image Selection) |
| Workstation Runtime SA | `my-workstation-sa` | Phase 1 — Admin Bootstrap | Phase 3 — Workstation Attached SA |
| Builder SA | `my-workstation-cloudbuild-sa` | Phase 1 — Admin Bootstrap | Phase 4 — Image Authoring CI/CD |
| GitHub PAT Secret | `github-pat-secret` | Phase 1 — Admin Bootstrap | Phase 4 — Image Authoring CI/CD |

---

## State Bucket Naming Conventions

Each phase and each workstation instance uses isolated Cloud Storage backends to ensure zero state collisions and clean independent lifecycle management:

| Phase | State Bucket Naming Pattern | Provisioned & Initialized By |
| --- | --- | --- |
| Admin Bootstrap | `${project_id}-tfstate` | `scripts/admin-install.sh` |
| User Foundation | `${project_id}-foundation-tfstate` | `scripts/user-foundation-install.sh` |
| Workstation Instance | `${project_id}-ws-${workstation_name}-tfstate` | `scripts/user-create-workstation.sh` |
