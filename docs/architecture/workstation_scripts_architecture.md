# Workstation Architecture Specification (4-Phase Architecture)

To align with the Principle of Least Privilege, strict separation of concerns, and Argolis Cloud Environments policies, the installation and lifecycle of workstation environments are structured into **four distinct phases**.

---

## 4-Phase Architecture Overview

```
 ┌─────────────────────────────────────────────────────────────────────────────┐
 │ Phase 1: Admin Bootstrap (Project Admin)                                    │
 │  • Enables GCP APIs (including accesscontextmanager.googleapis.com)         │
 │  • Grants fine-grained IAM roles to Tenant User & policyAdmin for VPC-SC    │
 │  • Creates runtime Service Account (`my-workstation-sa`)                    │
 │  • Creates GitHub PAT Secret (`github-pat-secret`)                          │
 │  • Optional: Provisions VPC-SC Access Policy (if enable_vpc_sc=true)        │
 └──────────────────────────────────────┬──────────────────────────────────────┘
                                        │ (IAM, Secrets & Access Policy Established)
                                        ▼
 ┌─────────────────────────────────────────────────────────────────────────────┐
 │ Phase 2: User Foundation (Tenant User)                                      │
 │  • Provisions VPC (`workstation-vpc`), Subnet, Cloud Router & NAT           │
 │  • Provisions Cloud Workstation Cluster (`workstation-cluster`)             │
 │  • Provisions Artifact Registry Repo (`workstation-images`) (NO CI/CD)      │
 │  • Optional: Provisions VPC-SC Service Perimeter (if enable_vpc_sc=true)    │
 └───────────────────┬─────────────────────────────────────┬───────────────────┘
                     │                                     │
                     │ (Network & Cluster Discovered)      │ (Registry Target)
                     ▼                                     ▼
 ┌──────────────────────────────────────┐  ┌───────────────────────────────────┐
 │ Phase 3: Workstation Provisioning   │  │ Phase 4: Image Authoring          │
 │  • Generic module `terraform/workstation`│  │  • Layered image architecture     │
 │  • `active-workstations/<name>/`     │  │  • `ce-workstation` base          │
 │  • Data source discovery             │  │  • `agy-workstation` & `claude`   │
 │  • Docker label metadata extraction  │  │  • Pushes to Artifact Registry    │
 └──────────────────────────────────────┘  └───────────────────────────────────┘
```

---

## Image Build Dependency Chain

Layered container images extend the universal base image (`ce-workstation`) using Docker `ARG BASE_IMAGE` inheritance:

```
ce-workstation (base)
├── agy-workstation (layered)
│   └── batteries-included plugin
└── claude-workstation (layered)
```

- Rebuilding `ce-workstation` triggers downstream rebuilds of both `agy-workstation` and `claude-workstation`.
- `agy-workstation` embeds the `batteries-included` plugin package (MCP servers, specialized agents, rules, and skills).
- `claude-workstation` integrates `@anthropic-ai/claude-code` for BYOL Claude CLI execution.

---

## Phase Breakdown

### Phase 1 — Admin Bootstrap (`terraform/admin-bootstrap`)
* **Persona:** Project Administrator / Owner
* **State Bucket:** `${project_id}-tfstate`
* **Automation Script:** `scripts/admin-install.sh` / `scripts/admin-uninstall.sh`
* **Scope:** Enables core GCP APIs (including `accesscontextmanager.googleapis.com` and AI Platform for Antigravity 2.0), provisions project-level IAM bindings (granting fine-grained roles to tenant user), creates runtime service account (`my-workstation-sa`), and creates Secret Manager secret (`github-pat-secret`).
* **VPC Service Controls (Optional)**:
  * When `enable_vpc_sc = true`, provisions an Access Policy.
  * **New Variables**: `enable_vpc_sc` (default: `false`), `organization_id`, `project_number`.
  * **IAM Role**: Requires `roles/accesscontextmanager.policyAdmin` for Access Policy administration.

### Phase 2 — User Foundation (`terraform/user-foundation`)
* **Persona:** Tenant User
* **State Bucket:** `${project_id}-foundation-tfstate`
* **Automation Script:** `scripts/user-foundation-install.sh` / `scripts/user-foundation-uninstall.sh`
* **Scope:** Provisions shared project infrastructure required to host workstations. Runs **once** per project environment.
  * Dedicated VPC (`workstation-vpc`), subnet, Cloud Router, and Cloud NAT.
  * Central Cloud Workstation Cluster (`workstation-cluster`).
  * Central Artifact Registry Docker repository (`workstation-images`) for custom images.
  * **VPC Service Controls (Optional)**: When `enable_vpc_sc = true`, provisions a Service Perimeter securing `aiplatform.googleapis.com` behind network boundaries.
  * **New Variables**: `enable_vpc_sc`, `access_policy_name`, `project_number`, `perimeter_name`.
  * **Note:** CI/CD triggers are decoupled from foundation to ensure foundation remains lean and non-opinionated.

### Phase 3 — Workstation Provisioning (`terraform/workstation` & `terraform/active-workstations/<name>/`)
* **Persona:** Tenant User
* **State Bucket:** `${project_id}-ws-${workstation_name}-tfstate`
* **Automation Script:** `scripts/user-create-workstation.sh` / `scripts/user-destroy-workstation.sh`
* **Scope:** Deploys individual, isolated Workstation configurations and instances into the established cluster.
  * Uses a generic module (`terraform/workstation`).
  * Provisions instances under `terraform/active-workstations/<workstation_name>/`.
  * Dynamically discovers Phase 1 & 2 infrastructure via GCP Terraform Data Sources (`google_workstations_workstation_cluster`, `google_service_account`, `google_compute_network`).
  * Automatically extracts Docker metadata `LABEL` values from chosen custom images (port, machine type, idle timeout, disk size, running timeout).

### Phase 4 — Image Authoring (`custom-images/<name>/` or `image/`)
* **Persona:** Developer / Image Author
* **State Bucket:** Independent per image build pipeline
* **Scope:** Completely disjoint, out-of-band container image packaging.
  * Self-contained image definitions under `custom-images/<name>/image/` + optional build IAC under `custom-images/<name>/terraform/` (or global `image/`).
  * Supports layered images (`ce-workstation`, `agy-workstation`, `claude-workstation`).
  * Images are built and pushed independently via GitHub Actions or standalone Cloud Build pipelines directly into the Phase 2 Artifact Registry (`workstation-images`).
  * Pushed images embed standardized Docker `LABEL` taxonomy so Phase 3 workstation creation scripts can automatically extract hardware and runtime configuration requirements.

---

## Resource Inventory & Interface Contract (Naming Conventions)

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
| Access Context Manager API | `accesscontextmanager.googleapis.com` | Phase 1 — Admin Bootstrap | Phase 1 (Access Policy), Phase 2 (Perimeter) |
| Access Policy (Optional) | `access_policy_name` | Phase 1 — Admin Bootstrap | Phase 2 — User Foundation (Perimeter) |
| VPC-SC Service Perimeter (Optional) | `perimeter_name` | Phase 2 — User Foundation | Phase 3 — Workstations (`aiplatform.googleapis.com`) |
| Container Image: Base | `ce-workstation` | Phase 4 — Image Authoring | Phase 3 (Workstations), Phase 4 (Layered Images) |
| Container Image: AGY Layered | `agy-workstation` | Phase 4 — Image Authoring | Phase 3 (Workstations) |
| Container Image: Claude Layered | `claude-workstation` | Phase 4 — Image Authoring | Phase 3 (Workstations) |

---

## State Bucket Naming Conventions

Each phase and each workstation instance uses isolated Cloud Storage backends to ensure zero state collisions and clean independent lifecycle management:

| Phase | State Bucket Naming Pattern | Provisioned & Initialized By |
| --- | --- | --- |
| Admin Bootstrap | `${project_id}-tfstate` | `scripts/admin-install.sh` |
| User Foundation | `${project_id}-foundation-tfstate` | `scripts/user-foundation-install.sh` |
| Workstation Instance | `${project_id}-ws-${workstation_name}-tfstate` | `scripts/user-create-workstation.sh` |

## Per-Workstation State Isolation

Each workstation operates with fully independent Terraform state:

```
terraform/active-workstations/
├── ws-alpha/     ← own main.tf, backend.tf, terraform.tfvars
│                   own GCS bucket: ${project}-ws-ws-alpha-tfstate
├── ws-beta/      ← completely independent state
└── ws-gamma/     ← completely independent state
```

**Creating** a new workstation (`user-create-workstation.sh`) generates a fresh
directory with its own Terraform configuration and remote state bucket.

**Destroying** a workstation (`user-destroy-workstation.sh`) only affects that
workstation's directory and state bucket — no other workstations are impacted.

**Infrastructure defaults** (`project_id`, `region`, `tf_sa`, `cluster_name`,
`registry_name`) are read from a shared `workstation-defaults.auto.tfvars` file
generated by `user-foundation` terraform apply. This file is read-only from the
workstation scripts' perspective — they read values from it at creation time and
bake them into each workstation's own `terraform.tfvars`. Subsequent changes to
the defaults file do not retroactively affect existing workstations.

