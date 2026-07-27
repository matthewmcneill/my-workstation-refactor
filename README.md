# My Workstation v2 — Built for CE by CE :)

A modular, Argolis-compliant Infrastructure-as-Code (IaC) framework for deploying and managing Google Cloud Workstations. Supports multiple concurrent workstation instances, custom container images with automatic hardware discovery, and least-privilege security boundaries.

---

## Architecture

The framework is split into **4 phases**, each owned by a specific persona:

```
 ┌─────────────────────────────────────────────────────────────────────────┐
 │ Phase 1: Admin Bootstrap (Project Admin — run once)                     │
 │  • Enables GCP APIs                                                     │
 │  • Grants 10 fine-grained IAM roles to Tenant User                      │
 │  • Creates Service Accounts (workstation, Cloud Build, Scheduler)       │
 │  • Creates empty GitHub PAT Secret in Secret Manager                    │
 └────────────────────────────────┬────────────────────────────────────────┘
                                  │
                                  ▼
 ┌─────────────────────────────────────────────────────────────────────────┐
 │ Phase 2: User Foundation (Tenant User — run once)                       │
 │  • VPC + Subnet + Cloud Router + Cloud NAT                              │
 │  • Cloud Workstations Cluster                                           │
 │  • Artifact Registry repository (workstation-images)                    │
 └────────────────────────────────┬────────────────────────────────────────┘
                                  │
              ┌───────────────────┼───────────────────┐
              ▼                                       ▼
 ┌──────────────────────────┐          ┌──────────────────────────┐
 │ Phase 3: Workstations    │          │ Phase 4: Image Authoring │
 │ (Tenant User — repeat)   │          │ (Developer — independent)│
 │                          │◄─────────│                          │
 │  Spin up isolated WS     │  images  │  Build & push custom     │
 │  instances, each with    │          │  container images with   │
 │  own Terraform state     │          │  Docker LABEL metadata   │
 └──────────────────────────┘          └──────────────────────────┘
```

**Key design principle:** Tenant users never need `roles/owner` or `roles/editor`. A project admin pre-paves 10 fine-grained IAM roles once (see [`adr_iam_role_rationale.md`](docs/architecture/adr_iam_role_rationale.md)), and tenant users self-serve from there.

---

## Prerequisites

- **GCP Project** provisioned in Argolis (e.g. `<user>-workstations`)
- **Two personas** (or a single user acting as both for testing):
  - **Admin** — project-level permissions to enable APIs and grant IAM roles
  - **Tenant User** — the developer who will use the workstation
- **Local tools:** `gcloud`, `terraform`, `bash`
- **GitHub Classic PAT** — required only for CI/CD automation (optional for manual builds). Must have `repo` and `read:user` scopes.

> ⚠️ **Argolis note:** Cloud Build GitHub connections require a **classic** PAT, not a fine-grained token. Classic PATs are account-wide; see the [CI/CD setup script](scripts/user-configure-github-cicd.sh) for details.

---

## Terraform Provisioning Modes (Impersonation vs. Direct Auth)

This framework supports two authentication modes for Terraform execution across all phases:

### 1. Service Account Impersonation (*Enterprise Best Practice — Default*)
* **How it works:** Phase 1 (`admin-bootstrap`) creates a dedicated provisioner service account (`terraform-provisioner-sa@<project>.iam.gserviceaccount.com`) and grants `roles/iam.serviceAccountTokenCreator` to the tenant user. Subsequent Terraform runs generate short-lived access tokens by impersonating this service account.
* **Benefits:** Enforces least-privilege IAM, provides clear audit trails, and guarantees parity between local developer runs and automated CI/CD pipelines.
* **Usage:** Managed automatically by the scripts (`admin-install.sh`, `user-foundation-install.sh`, `user-create-workstation.sh`). You can also specify it explicitly in `terraform.tfvars`:
  ```hcl
  tf_sa = "terraform-provisioner-sa@my-project.iam.gserviceaccount.com"
  ```

### 2. Direct User Credentials (*Sandbox / Quick-Start*)
* **How it works:** If `tf_sa` is set to an empty string (`""`) or omitted, Terraform falls back to using the active `gcloud` user context / Application Default Credentials (ADC).
* **Benefits:** Simplifies single-user sandbox setups without requiring a pre-existing service account.
* **Usage:** Omit `tf_sa` or set `tf_sa = ""` in `terraform.tfvars`.

---


## Quick Start

### Step 1: Admin Bootstrap (Run as Project Admin)

Enable APIs, create service accounts, and grant IAM roles to the tenant user:

```bash
./scripts/admin-install.sh
```

The script will prompt for project ID, region, and tenant user email. It creates an empty Secret Manager secret (`github-pat-secret`) — the PAT is stored later during CI/CD setup (Step 4).

### Step 2: User Foundation (Run as Tenant User)

Deploy the shared infrastructure — VPC, NAT, workstation cluster, and Artifact Registry:

```bash
./scripts/user-foundation-install.sh
```

This runs once per project. All workstation instances share this foundation.

### Step 3: Build a Custom Image (Run as Tenant User)

Build the CE Workstation image and push it to Artifact Registry:

```bash
./custom-images/ce-workstation/install.sh --skip-cicd
```

Pass `--skip-cicd` for a one-off manual build, or omit it to also configure automated CI/CD (build triggers + weekly scheduler — requires Step 4 first).

### Step 4: CI/CD Setup (Optional — Run as Tenant User)

If you want automated image rebuilds via Cloud Build triggers and a weekly scheduler:

```bash
./scripts/user-configure-github-cicd.sh
```

This stores your GitHub PAT in Secret Manager and creates a Cloud Build GitHub connection. Then re-run the image install script without `--skip-cicd`:

```bash
./custom-images/ce-workstation/install.sh
```

### Step 5: Create a Cloud Workstation (Run as Tenant User)

Spin up an isolated workstation instance:

```bash
./scripts/user-create-workstation.sh
```

The script will:
1. Prompt for a workstation display name (e.g. "CE Dev")
2. List all available images from Artifact Registry
3. Extract Docker `LABEL` metadata from the selected image to auto-configure machine type, disk size, idle timeout, and port
4. Create isolated Terraform state under `terraform/active-workstations/<name>/`

You can create multiple workstations — each is fully independent.

---

## Available Images

| Image | Description | Port | Machine | Disk |
|-------|-------------|------|---------|------|
| **`ce-workstation`** | Browser-based Code OSS with CE developer tooling (terraform, gcloud, gh, etc.) | 80 | e2-standard-4 | 100 GB |
| **`antigravity-workstation`** | Full GUI desktop (XFCE4 + KasmVNC) with Antigravity 2.0, VS Code, Chrome, and all CE tooling | 80 | e2-standard-4 | 100 GB |

Hardware requirements are embedded as Docker `LABEL` metadata in each image's Dockerfile. When you create a workstation, the scripts extract these labels automatically — no manual configuration needed.

See [`image-authoring-guide.md`](docs/contributing/image-authoring-guide.md) to build your own custom images.

---

## Repository Structure

```
.
├── scripts/
│   ├── admin-install.sh              # Phase 1: Deploy Admin Bootstrap
│   ├── admin-uninstall.sh            # Phase 1: Teardown
│   ├── user-foundation-install.sh    # Phase 2: Deploy User Foundation
│   ├── user-foundation-uninstall.sh  # Phase 2: Teardown
│   ├── user-create-workstation.sh    # Phase 3: Create workstation instance
│   ├── user-destroy-workstation.sh   # Phase 3: Destroy workstation instance
│   ├── user-configure-github-cicd.sh # CI/CD: GitHub PAT + Cloud Build connection
│   └── nuke-all.sh                   # Complete teardown (supports --skip-admin)
├── terraform/
│   ├── admin-bootstrap/              # Phase 1 IaC (IAM, APIs, Service Accounts)
│   ├── user-foundation/              # Phase 2 IaC (VPC, NAT, Cluster, Registry)
│   ├── workstation/                  # Phase 3 reusable workstation module
│   └── active-workstations/          # Phase 3 per-instance state (created dynamically)
├── custom-images/
│   ├── ce-workstation/               # CE developer image (Code OSS)
│   │   ├── install.sh               # Build + optional CI/CD setup
│   │   ├── image/                   # Dockerfile, cloudbuild.yaml, scripts
│   │   └── README.md
│   └── antigravity-workstation/      # GUI desktop image (XFCE4 + KasmVNC)
│       ├── install.sh               # Build + optional CI/CD setup
│       ├── image/                   # Dockerfile, cloudbuild.yaml, scripts
│       └── README.md
└── docs/
    ├── architecture/
    │   ├── workstation_scripts_architecture.md  # 4-phase architecture spec
    │   ├── adr_iam_role_rationale.md            # IAM role justification
    │   └── admin_bootstrap_test_plan.md         # End-to-end test plan
    └── contributing/
        └── image-authoring-guide.md             # Custom image authoring guide
```

---

## Lifecycle & Teardown

### Idle Timeout

Workstations auto-stop after the idle timeout configured in their Docker `LABEL` metadata (default: 6 hours). This prevents unnecessary compute costs.

### Destroy a Single Workstation

```bash
./scripts/user-destroy-workstation.sh <workstation_name>
```

This destroys only the named workstation and its state — other workstations and foundation infrastructure are unaffected.

### Tear Down User Space (Keep Admin Bootstrap)

Destroy all workstations and foundation, but keep IAM roles and service accounts for a clean re-deploy:

```bash
./scripts/nuke-all.sh --skip-admin
```

### Phased Manual Teardown

```bash
# 1. Destroy each workstation
./scripts/user-destroy-workstation.sh <name>

# 2. Destroy foundation (VPC, cluster, registry)
./scripts/user-foundation-uninstall.sh

# 3. Destroy admin bootstrap (IAM, service accounts, secrets)
./scripts/admin-uninstall.sh
```

### Complete Teardown

Destroy everything in reverse order — workstations, foundation, and admin bootstrap:

```bash
./scripts/nuke-all.sh
```

Pass `-y` or `--auto-approve` to skip interactive prompts. Add `--delete-state` to also remove GCS state buckets.

---

## Script Reference

All scripts support `--help`, `--auto-approve`, `--dry-run`, and `--project` / `--region` overrides.

| Script | Phase | Purpose |
|--------|-------|---------|
| `admin-install.sh` | 1 | Enable APIs, create SAs, grant IAM roles |
| `admin-uninstall.sh` | 1 | Reverse admin bootstrap |
| `user-foundation-install.sh` | 2 | Deploy VPC, NAT, cluster, Artifact Registry |
| `user-foundation-uninstall.sh` | 2 | Destroy foundation infrastructure |
| `user-create-workstation.sh` | 3 | Interactive workstation provisioning with image discovery |
| `user-destroy-workstation.sh` | 3 | Destroy a specific workstation instance |
| `user-configure-github-cicd.sh` | CI/CD | Store GitHub PAT + create Cloud Build connection |
| `nuke-all.sh` | All | Full teardown (`--skip-admin`, `--delete-state`) |
| `ce-workstation/install.sh` | 4 | Build CE image + optional CI/CD triggers |
| `antigravity-workstation/install.sh` | 4 | Build Antigravity image + optional CI/CD triggers |

---

## Documentation

- [**Architecture Specification**](docs/architecture/workstation_scripts_architecture.md) — detailed 4-phase architecture with resource inventory
- [**IAM Role Rationale (ADR)**](docs/architecture/adr_iam_role_rationale.md) — security justification for each of the 10 IAM role grants
- [**Image Authoring Guide**](docs/contributing/image-authoring-guide.md) — how to build custom images with Docker LABEL metadata
- [**End-to-End Test Plan**](docs/architecture/admin_bootstrap_test_plan.md) — verification checkpoints for all 4 phases
