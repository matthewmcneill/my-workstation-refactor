# My Workstation v2 — Built for CE by CE :)

A modular, Argolis-compliant Infrastructure-as-Code (IaC) framework for deploying and managing Google Cloud Workstations. Supports multiple concurrent workstation instances, custom container images with automatic hardware discovery, and least-privilege security boundaries.

<p align="center">
  <img src="docs/images/antigravity-desktop.png" alt="Antigravity Workstation — full GUI desktop streamed via KasmVNC" width="800">
  <br>
  <em>Antigravity Workstation — full XFCE4 desktop with KasmVNC, streamed directly in your browser</em>
</p>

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

## Container Images

| Image | Description | Port | Machine | Disk |
|-------|-------------|------|---------|------|
| **`ce-workstation`** | **Base developer image (Code-OSS editor).** Pre-installed CLI tools (`gcloud`, `terraform`, `gh`, `helm`, `ffmpeg`, `maven`, etc.), Google Chrome, Zsh with Spaceship prompt and auto-suggestions, VS Code with dark theme and pre-installed extensions. | 80 | e2-standard-4 | 100 GB |
| **`agy-workstation`** | **Layered on `ce-workstation` — adds AGY plugins to the Code-OSS editor.** Pre-baked Antigravity plugins (batteries-included: MCP servers, code-reviewer agent, fullstack-architect agent, coding rules, skills). Removes Gemini Code Assist extension. Auto-configures `$HOME/.gemini` on first boot. _Use this if you want the familiar Code-OSS editor with Antigravity superpowers._ | 80 | e2-standard-4 | 100 GB |
| **`claude-workstation`** | **Layered on `ce-workstation` — adds Claude Code to the Code-OSS editor.** Pre-installed Claude Code (`@anthropic-ai/claude-code`). BYOL (Bring Your Own License) — users must supply their own Anthropic credentials. Removes Gemini Code Assist extension. | 80 | e2-standard-4 | 100 GB |
| **`antigravity-workstation`** | **Standalone full GUI desktop (not layered on `ce-workstation`).** XFCE4 desktop + KasmVNC streaming, with Antigravity 2.0 desktop app, VS Code (Electron), Chrome, and all CE CLI tooling built-in. Streams a complete Linux desktop to your browser on port 80. _Use this if you want a full graphical desktop experience._ | 80 | e2-standard-4 | 100 GB |

Hardware requirements and timeouts are embedded as Docker `LABEL` metadata in each image's Dockerfile. When you create a workstation, the scripts extract these labels automatically — no manual configuration needed.

See [`image-authoring-guide.md`](docs/contributing/image-authoring-guide.md) to build your own custom images.

### Layered Image Architecture

Custom images follow a modular, layered build hierarchy:

- **`ce-workstation` is the universal base image**, containing shared developer CLI tools, Zsh configuration, VS Code defaults, and system libraries.
- **Specialized editor images layer on top** (`agy-workstation`, `claude-workstation`) using the Docker `ARG BASE_IMAGE` pattern. These extend the Code-OSS editor experience with AI tooling.
- **`antigravity-workstation` is standalone** — it builds directly from the Google `base:latest` image and includes its own copy of all CLI tooling, plus a full XFCE4 desktop environment with KasmVNC. It does **not** extend `ce-workstation`.
- **Automated rebuilding**: A `ce-workstation` rebuild triggers downstream rebuilds for `agy-workstation` and `claude-workstation` (but not `antigravity-workstation`, which is independent).
- **Building layered images**: Pass `--base-image` to specify an explicit base image URL:
  ```bash
  ./custom-images/agy-workstation/install.sh --base-image europe-west2-docker.pkg.dev/<PROJECT_ID>/workstation-images/ce-workstation:latest
  ```

### Developer Experience (DX) Features

All workstations come equipped with enhanced DX defaults:
- **Zsh Shell**: Pre-configured with Spaceship prompt, `zsh-autosuggestions`, and `zsh-syntax-highlighting`.
- **Seeded Shell History**: Pre-populated shell history with common GCP, Docker, Kubernetes, and Terraform commands for fast autocompletion.
- **VS Code Integration**: Pre-configured dark theme, Zsh set as default terminal, and pre-installed extensions (including Excalidraw extension).
- **CLI & GUI Utilities**: `code .` command works directly from the terminal, and Google Chrome is pre-installed for web previewing and debugging.

---

## Operations & Security

### Max Running Timeout

To prevent unexpected compute costs from workstations running continuously:
- Workstations automatically shut down after reaching the maximum running duration specified by `running_timeout` (default: **12 hours / 43200 seconds**).
- Can be configured per-image via Docker `LABEL com.google.cloud.workstations.running_timeout="43200"` or set via the Terraform `running_timeout` variable.

### VPC Service Controls (Optional)

For environments requiring strict data protection and exfiltration prevention:
- **Protected Service**: Secures Vertex AI / AI Platform (`aiplatform.googleapis.com`) behind a VPC-SC Service Perimeter.
- **Configurable**: Gated behind the `enable_vpc_sc` Terraform variable (default: `false`).
- **Phase 1 (Admin Bootstrap)**: When `enable_vpc_sc = true`, an Access Policy is created. This step requires GCP Organization-level superadmin privileges or `roles/accesscontextmanager.policyAdmin`.
- **Phase 2 (User Foundation)**: Provisions the Service Perimeter enclosing the workstation VPC and project resources.
- **How to Enable**: Set `enable_vpc_sc = true` during `./scripts/admin-install.sh` or in `terraform.tfvars`.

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
│   ├── admin-bootstrap/              # Phase 1 IaC (IAM, APIs, Service Accounts, optional VPC-SC Access Policy)
│   ├── user-foundation/              # Phase 2 IaC (VPC, NAT, Cluster, Registry, optional VPC-SC Perimeter)
│   ├── workstation/                  # Phase 3 reusable workstation module
│   └── active-workstations/          # Phase 3 per-instance state (created dynamically)
├── custom-images/
│   ├── ce-workstation/               # Base CE developer image (Code OSS)
│   │   ├── install.sh                # Build + optional CI/CD setup
│   │   ├── image/                    # Dockerfile, cloudbuild.yaml, scripts
│   │   └── README.md
│   ├── agy-workstation/              # Layered Antigravity image (batteries-included plugin)
│   │   ├── install.sh                # Build + optional CI/CD setup
│   │   ├── image/                    # Dockerfile, cloudbuild.yaml, scripts, plugins
│   │   └── README.md
│   ├── claude-workstation/           # Layered Claude Code image
│   │   ├── install.sh                # Build + optional CI/CD setup
│   │   ├── image/                    # Dockerfile, cloudbuild.yaml, scripts
│   │   └── README.md
│   └── antigravity-workstation/      # GUI desktop image (XFCE4 + KasmVNC)
│       ├── install.sh                # Build + optional CI/CD setup
│       ├── image/                    # Dockerfile, cloudbuild.yaml, scripts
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

### Idle Timeout & Running Timeout

- **Idle Timeout**: Workstations auto-stop after remaining idle for the configured timeout (default: 6 hours / 21600 seconds).
- **Max Running Timeout**: Workstations automatically shut down after running continuously for the max running duration (default: 12 hours / 43200 seconds).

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
| `admin-install.sh` | 1 | Enable APIs, create SAs, grant IAM roles, optional VPC-SC Access Policy |
| `admin-uninstall.sh` | 1 | Reverse admin bootstrap |
| `user-foundation-install.sh` | 2 | Deploy VPC, NAT, cluster, Artifact Registry, optional VPC-SC Perimeter |
| `user-foundation-uninstall.sh` | 2 | Destroy foundation infrastructure |
| `user-create-workstation.sh` | 3 | Interactive workstation provisioning with image discovery |
| `user-destroy-workstation.sh` | 3 | Destroy a specific workstation instance |
| `user-configure-github-cicd.sh` | CI/CD | Store GitHub PAT + create Cloud Build connection |
| `nuke-all.sh` | All | Full teardown (`--skip-admin`, `--delete-state`) |
| `ce-workstation/install.sh` | 4 | Build CE base image + optional CI/CD triggers |
| `agy-workstation/install.sh` | 4 | Build AGY layered image + optional CI/CD triggers |
| `claude-workstation/install.sh` | 4 | Build Claude layered image + optional CI/CD triggers |
| `antigravity-workstation/install.sh` | 4 | Build Antigravity GUI image + optional CI/CD triggers |

---

## Documentation

- [**Architecture Specification**](docs/architecture/workstation_scripts_architecture.md) — detailed 4-phase architecture with resource inventory
- [**IAM Role Rationale (ADR)**](docs/architecture/adr_iam_role_rationale.md) — security justification for each of the 10 IAM role grants
- [**Image Authoring Guide**](docs/contributing/image-authoring-guide.md) — how to build custom images with Docker LABEL metadata
- [**End-to-End Test Plan**](docs/architecture/admin_bootstrap_test_plan.md) — verification checkpoints for all 4 phases

