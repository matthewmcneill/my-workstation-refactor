# My Workstation v2 — Built for CE by CE :)

A modular, Argolis-compliant, 4-phase Infrastructure-as-Code (IaC) architecture for deploying and managing Google Cloud Workstations with custom developer tooling and least-privilege security boundaries.

---

## 4-Phase Architecture Overview

1. **Phase 1 — Admin Bootstrap (`terraform/admin-bootstrap`)**
   * **Persona:** Project Administrator / Owner
   * Enables core GCP APIs, grants 9 fine-grained IAM roles to the tenant user, creates the workstation runtime Service Account (`my-workstation-sa`), and initializes the GitHub PAT secret (`github-pat-secret`).
2. **Phase 2 — User Foundation (`terraform/user-foundation`)**
   * **Persona:** Tenant User
   * Provisions shared project infrastructure: dedicated VPC (`workstation-vpc`), Cloud NAT, Cloud Workstation Cluster (`workstation-cluster`), and central Artifact Registry (`workstation-images`). Runs **once**.
3. **Phase 3 — Workstation Provisioning (`terraform/workstation` & `terraform/active-workstations/<name>/`)**
   * **Persona:** Tenant User
   * Uses a generic module (`terraform/workstation`) to spin up isolated, self-contained workstation instances into `terraform/active-workstations/<name>/`. Automatically discovers Phase 1 & 2 infrastructure and extracts Docker `LABEL` metadata for machine size, port, timeout, and disk settings.
4. Phase 4 — Image Authoring (`custom-images/<name>/`)
    * **Persona:** Developer / Image Author
    * Out-of-band container image packaging built via GitHub Actions or Cloud Build. Pushes custom images to Artifact Registry, annotated with Docker `LABEL` taxonomy for automatic hardware discovery.
    * Available images:
      * `custom-images/ce-workstation/` — Browser-based Code OSS developer image (canonical reference implementation)
      * `custom-images/antigravity-workstation/` — GUI desktop image (XFCE4 + KasmVNC) with Antigravity 2.0, VS Code, and full CE tooling superset

---

## Repository Directory Structure

```
.
├── scripts/                          # Operational automation & lifecycle scripts
│   ├── admin-install.sh              # Deploys Phase 1 Admin Bootstrap
│   ├── admin-uninstall.sh            # Destroys Phase 1 Admin Bootstrap
│   ├── user-foundation-install.sh            # Deploys Phase 2 User Foundation
│   ├── user-foundation-uninstall.sh  # Destroys Phase 2 User Foundation
│   ├── user-create-workstation.sh    # Creates Phase 3 Workstation instance
│   ├── user-destroy-workstation.sh   # Destroys Phase 3 Workstation instance
│   └── nuke-all.sh                   # Complete teardown helper script
├── terraform/
│   ├── admin-bootstrap/              # Phase 1 IaC (IAM, APIs, Service Accounts, Secrets)
│   ├── user-foundation/              # Phase 2 IaC (VPC, NAT, Workstation Cluster, Registry)
│   ├── workstation/                  # Phase 3 generic reusable workstation Terraform module
│   └── active-workstations/          # Phase 3 active instance state directories (created dynamically)
├── docs/                             # Architecture specs, test plans, and ADRs
│   ├── admin_bootstrap_test_plan.md  # 4-phase test & verification plan
│   ├── architecture/
│   │   ├── workstation_scripts_architecture.md # Core 4-phase architecture specification
│   │   └── adr_iam_role_rationale.md            # IAM role justification & security review
│   └── contributing/
│       └── image-authoring-guide.md  # Custom image authoring & Docker LABEL taxonomy guide
├── custom-images/                    # Phase 4: Custom workstation image definitions
│   ├── ce-workstation/              # Browser-based Code OSS developer image (reference impl)
│   │   ├── install.sh               # Builds CE image & sets up CI/CD automation
│   │   ├── image/                   # Dockerfile, cloudbuild.yaml, startup scripts
│   │   └── README.md               # Image documentation
│   └── antigravity-workstation/     # GUI desktop image (XFCE4 + KasmVNC + Antigravity 2.0)
│       ├── install.sh               # Builds Antigravity image & sets up CI/CD automation
│       ├── image/                   # Dockerfile, cloudbuild.yaml, startup scripts
│       └── README.md               # Image documentation
└── image/                            # Reference CE workstation Docker image definition
```

---

## Quick-Start Workflow

### Step 1: Admin Bootstrap (Run as Project Admin)
Run the admin setup script to enable APIs and grant project-level IAM roles:
```bash
./scripts/admin-install.sh
```

Add your fine-grained GitHub Personal Access Token (PAT) to Secret Manager:
```bash
printf "<YOUR_GITHUB_PAT>" | gcloud secrets versions add github-pat-secret --data-file=- --project="<PROJECT_ID>"
```
> ⚠️ **Argolis Requirement:** PATs must be fine-grained tokens with max 30-day expiration.

### Step 2: User Foundation (Run as Tenant User)
Deploy the foundational network and cluster (run once per project):
```bash
./scripts/user-foundation-install.sh
```

### Step 3: Create Cloud Workstation (Run as Tenant User)
Spin up an isolated workstation instance:
```bash
./scripts/user-create-workstation.sh
```
Follow the interactive prompt to name your workstation and select a base image (predefined Code OSS / IDEs, or custom images from `workstation-images`).

---

## Lifecycle & Teardown Guidance

### Workstation Idle Timeout & Cost Management
Workstation configurations enforce auto-shutdown idle timeouts (default 6 hours / 21600 seconds) to prevent unnecessary cloud compute costs when not in use.

### Destroying a Specific Workstation
To destroy a specific workstation instance without affecting other workstations or foundation infrastructure:
```bash
./scripts/user-destroy-workstation.sh <workstation_name>
```

### Phased Infrastructure Teardown
If you need to tear down infrastructure level-by-level:
1. Destroy all active workstations: `./scripts/user-destroy-workstation.sh <name>`
2. Destroy User Foundation: `./scripts/user-foundation-uninstall.sh`
3. Destroy Admin Bootstrap: `./scripts/admin-uninstall.sh`

### Complete Teardown (`nuke-all.sh`)
To interactively tear down all workstations, foundation, and admin bootstrap infrastructure in reverse order:
```bash
./scripts/nuke-all.sh
```
Pass `-y` or `--auto-approve` to bypass interactive confirmation prompts in automated test runners.
