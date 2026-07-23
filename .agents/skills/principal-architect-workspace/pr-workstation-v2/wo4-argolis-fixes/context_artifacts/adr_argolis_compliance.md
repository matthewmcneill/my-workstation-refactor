# Architecture Decision Record: Argolis Compliance Fixes (WO4)

## Context & Requirements
Argolis cloud environments enforce strict compliance rules regarding third-party identity validation, access management, and temporary Personal Access Tokens (PATs).
Work Order 4 required addressing three specific findings from the compliance review:
1. Blocker 1: GitHub PAT instructions in setup scripts referenced legacy classic tokens without explicit expiration guidelines.
2. Blocker 2: Scripts contained hardcoded personal project/image paths (`mattmcneill-collab-agy`).
3. Warning: Lack of Argolis identity email domain validation when prompting users for email inputs.

## Architectural & Scripting Decisions

### 1. Fine-Grained 30-Day PAT Instructions
- **Decision:** Updated `scripts/admin-install.sh` to explicitly direct users to generate **fine-grained Personal Access Tokens** rather than classic PATs.
- **Constraints Enforced:**
  - Token type: Fine-grained PAT
  - Lifespan: Maximum 30 days
  - Permissions: `Contents: Read-only` and `Metadata: Read-only` targeting the specific repository.
- **Rationale:** Aligns with Argolis policy preventing long-lived or overly privileged credentials from being stored in GCP Secret Manager (`github-pat-secret`).

### 2. Dynamic Image Path Discovery
- **Decision:** Removed hardcoded container image path `europe-west1-docker.pkg.dev/mattmcneill-collab-agy/workstation-images/antigravity-kasm:latest` from `scripts/user-workstation.sh`.
- **Implementation:** Replaced with dynamic path construct `${region}-docker.pkg.dev/${project_id}/workstation-images/antigravity-kasm:latest` pulling from the target project's Artifact Registry.
- **Rationale:** Ensures scripts are fully portable and free of individual user namespace references across all Argolis environments.

### 3. Centralized Email Domain Validation Function
- **Decision:** Created reusable `validate_argolis_email()` function across interactive deployment scripts (`scripts/admin-install.sh`, `scripts/user-workstation.sh`, `scripts/user-create-workstation.sh`).
- **Validation Rule:**
  ```bash
  validate_argolis_email() {
      local email="$1"
      if [[ ! "$email" =~ @gcp\.altostrat\.com$ ]] && [[ ! "$email" =~ @googlecloud\.corp-partner\.google\.com$ ]]; then
          echo "❌ Error: '$email' is not a valid Argolis identity."
          echo "   Allowed domains: @gcp.altostrat.com, @googlecloud.corp-partner.google.com"
          exit 1
      fi
  }
  ```
- **Rationale:** Prevents illegal identity assignments prior to Terraform execution, enforcing Argolis compliance at the script wrapper layer.
