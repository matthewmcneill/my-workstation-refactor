---
name: ce-workstation-image-wo2
description: Handoff instructions for Work Order 2 — Unified CI/CD install script
complexity: standard
---

# WO2: Unified Install Script

**Role Definition:** You are an expert senior software engineer and execution-focused worker agent. You are NOT the Principal Architect. Do not make high-level architectural decisions, do not branch, and do not plan. Your task is strictly limited to executing the checklist below.

**Objective:** Create `scripts/install-ce-workstation-cicd.sh` — a single unified script that walks the user through building the CE workstation image and optionally setting up CI/CD automation (Cloud Build trigger + weekly scheduler). Uses `gcloud` commands exclusively (no Terraform) for multi-tenant safety.

**Parent Project:** `ce-workstation-image` (PR: CE Workstation Image — Canonical Example). Human approval of decomposition recorded in `.agents/skills/principal-architect-workspace/pr-ce-workstation-image/PROJECT.md`.

## Strict Boundary Box

- **ONLY** create/modify `scripts/install-ce-workstation-cicd.sh`.
- Do **NOT** modify any Terraform files, any files in `custom-images/`, any other scripts, the `README.md`, or any `.agents/` files.
- Do **NOT** create any branches or make architectural decisions.

## Tooling Constraints

- Use standard file operations. Verify with `bash -n` syntax check.
- Do not attempt to actually run the script against GCP — syntax validation only.

## Existing Conventions

Before writing the script, read these two files to understand the established UX conventions you MUST follow:
- `scripts/admin-install.sh` — for the overall script structure, `show_help()`, `--auto-approve` flag, `validate_argolis_email()`, dependency checking, and `terraform.tfvars` generation pattern.
- `scripts/user-create-workstation.sh` — for the image discovery pattern using `gcloud artifacts docker images list`.

## Infrastructure Context (DO NOT create these — they already exist from admin-bootstrap Phase 1)

| Resource | Already Provisioned By |
|---|---|
| `my-workstation-cloudbuild-sa` SA | `terraform/admin-bootstrap/iam.tf` |
| `my-workstation-scheduler-sa` SA | `terraform/admin-bootstrap/iam.tf` |
| `github-pat-secret` in Secret Manager | `terraform/admin-bootstrap/iam.tf` |
| Tenant user IAM (connectionAdmin, builds.editor, scheduler.admin) | `terraform/admin-bootstrap/iam-cloud-build.tf` |
| Artifact Registry `workstation-images` | `terraform/user-foundation/artifact-registry.tf` |

The script assumes Phase 1 (admin-bootstrap) and Phase 2 (user-foundation) have already been run.

## Script Specification

### File: `scripts/install-ce-workstation-cicd.sh`

**Make it executable** (`chmod +x`).

### Header & Flags

```bash
#!/bin/bash
set -euo pipefail
```

Support these flags:
- `-h` / `--help` — show usage
- `--skip-cicd` — build the image only, skip Cloud Build trigger + scheduler setup
- `--auto-approve` — skip confirmation prompts

### Function: `show_help()`
```
Usage: $0 [OPTIONS]

Builds the CE Workstation custom image and optionally sets up
automated CI/CD (Cloud Build trigger + weekly scheduler).

Options:
  -h, --help           Show this help message
  --skip-cicd          Build image only, skip CI/CD automation setup
  --auto-approve       Skip interactive confirmation prompts
```

### Function: `validate_argolis_email()`
Copy the exact pattern from `admin-install.sh` — validates `@gcp.altostrat.com` or `@googlecloud.corp-partner.google.com`.

### Step 1: Parameter Gathering

```
=== CE Workstation Image — Build & CI/CD Setup ===
```

- Dependency check: `gcloud` required.
- Auto-detect `project_id` from `gcloud config get-value project`.
- Prompt with default: `Enter GCP Project ID [${detected}]: `
- Auto-detect `region` from `gcloud config get-value compute/region` (default fallback: `europe-west2`).
- Prompt with default: `Enter Region [${detected}]: `
- Set `artifact_registry_name="workstation-images"` (hardcoded, matches user-foundation).
- Set `image_name="ce-workstation"`.
- Validate the current gcloud identity with `validate_argolis_email`.

### Step 2: Verify Prerequisites

Check these exist and print status. If any fail, print a helpful error and exit:
- AR repo exists: `gcloud artifacts repositories describe ${artifact_registry_name} --project=${project_id} --location=${region}`
- Cloud Build SA exists: `gcloud iam service-accounts describe my-workstation-cloudbuild-sa@${project_id}.iam.gserviceaccount.com --project=${project_id}`
- GitHub PAT secret has a version: `gcloud secrets versions list github-pat-secret --project=${project_id} --limit=1 --format="value(name)"`
  - If no version, print: `"❌ No GitHub PAT configured. Run the command shown at the end of admin-install.sh to add your token."` and exit.

### Step 3: Build & Push Image

```bash
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
IMAGE_URI="${region}-docker.pkg.dev/${project_id}/${artifact_registry_name}/${image_name}"

echo "Building CE Workstation image..."
gcloud builds submit "${REPO_ROOT}" \
  --config="custom-images/ce-workstation/image/cloudbuild.yaml" \
  --substitutions="_IMAGE_NAME=${IMAGE_URI}" \
  --service-account="projects/${project_id}/serviceAccounts/my-workstation-cloudbuild-sa@${project_id}.iam.gserviceaccount.com" \
  --project="${project_id}" \
  --region="${region}"
```

Then verify:
```bash
echo "Verifying image in Artifact Registry..."
gcloud artifacts docker images list "${region}-docker.pkg.dev/${project_id}/${artifact_registry_name}" \
  --filter="package~ce-workstation" \
  --project="${project_id}" \
  --format="table(package,version,createTime)" \
  --limit=3
echo "✅ Image built and pushed: ${IMAGE_URI}:latest"
```

### Step 4: CI/CD Setup (skip if `--skip-cicd`)

If `--skip-cicd` was NOT passed:

```
--- Setting up CI/CD automation ---
```

**Prompt for GitHub details:**
- GitHub App Installation ID: `read -rp "Enter GitHub App Installation ID: " github_app_installation_id`
- GitHub Repository URL: auto-detect default from `git remote get-url origin 2>/dev/null`. Prompt: `Enter GitHub Repository URL [${detected}]: `
- GitHub Branch: default `main`. Prompt: `Enter branch to trigger builds on [main]: `

**Create GitHub connection** (idempotent — check first):
```bash
CONNECTION_NAME="ce-workstation-github-conn"
if gcloud builds connections describe "${CONNECTION_NAME}" --region="${region}" --project="${project_id}" &>/dev/null; then
  echo "GitHub connection '${CONNECTION_NAME}' already exists, skipping."
else
  echo "Creating GitHub connection..."
  gcloud builds connections create github "${CONNECTION_NAME}" \
    --region="${region}" \
    --app-installation-id="${github_app_installation_id}" \
    --pat-secret-version="projects/${project_id}/secrets/github-pat-secret/versions/latest" \
    --project="${project_id}"
fi
```

**Link repository** (idempotent — check first):
```bash
REPO_LINK_NAME="ce-workstation-repo"
if gcloud builds repositories describe "${REPO_LINK_NAME}" --connection="${CONNECTION_NAME}" --region="${region}" --project="${project_id}" &>/dev/null; then
  echo "Repository link '${REPO_LINK_NAME}' already exists, skipping."
else
  echo "Linking GitHub repository..."
  gcloud builds repositories create "${REPO_LINK_NAME}" \
    --connection="${CONNECTION_NAME}" \
    --region="${region}" \
    --remote-uri="${github_repository_url}" \
    --project="${project_id}"
fi
```

**Create build trigger** (idempotent — check first):
```bash
TRIGGER_NAME="ce-workstation-build"
if gcloud builds triggers describe "${TRIGGER_NAME}" --region="${region}" --project="${project_id}" &>/dev/null; then
  echo "Build trigger '${TRIGGER_NAME}' already exists, skipping."
else
  echo "Creating Cloud Build trigger..."
  gcloud builds triggers create github "${TRIGGER_NAME}" \
    --region="${region}" \
    --repository="projects/${project_id}/locations/${region}/connections/${CONNECTION_NAME}/repositories/${REPO_LINK_NAME}" \
    --branch-pattern="^${github_branch}$" \
    --build-config="custom-images/ce-workstation/image/cloudbuild.yaml" \
    --service-account="projects/${project_id}/serviceAccounts/my-workstation-cloudbuild-sa@${project_id}.iam.gserviceaccount.com" \
    --substitutions="_IMAGE_NAME=${IMAGE_URI}" \
    --project="${project_id}"
fi
```

**Create weekly scheduler** (idempotent — check first):
```bash
SCHEDULER_NAME="ce-workstation-weekly-build"

# Get trigger ID for the scheduler URI
TRIGGER_ID=$(gcloud builds triggers describe "${TRIGGER_NAME}" --region="${region}" --project="${project_id}" --format="value(id)")

if gcloud scheduler jobs describe "${SCHEDULER_NAME}" --location="${region}" --project="${project_id}" &>/dev/null; then
  echo "Scheduler job '${SCHEDULER_NAME}' already exists, skipping."
else
  echo "Creating weekly build scheduler..."
  gcloud scheduler jobs create http "${SCHEDULER_NAME}" \
    --schedule="0 0 * * 0" \
    --time-zone="Etc/UTC" \
    --uri="https://cloudbuild.googleapis.com/v1/projects/${project_id}/locations/${region}/triggers/${TRIGGER_ID}:run" \
    --http-method="POST" \
    --message-body="{\"source\":{\"branchName\":\"${github_branch}\"}}" \
    --oauth-service-account-email="my-workstation-scheduler-sa@${project_id}.iam.gserviceaccount.com" \
    --location="${region}" \
    --project="${project_id}"
fi
```

### Step 5: Summary

```
=== Setup Complete ===
✅ Image: ${IMAGE_URI}:latest
```

If CI/CD was set up:
```
✅ Build trigger: ${TRIGGER_NAME} (triggers on push to ${github_branch})
✅ Weekly rebuild: ${SCHEDULER_NAME} (Sundays at midnight UTC)
```

Always:
```
Next step: Run ./scripts/user-create-workstation.sh to create a workstation using this image.
```

Completed At: 2026-07-23T11:41:15+01:00

## Status Update
- **Status:** COMPLETED
- **Completed At:** 2026-07-23T11:41:15+01:00
- **Summary:** Created `scripts/install-ce-workstation-cicd.sh`, verified executable permissions (`chmod +x`), verified syntax (`bash -n`), tested `--help` output, and committed changes to git. Distillation completed into context artifacts.

## Line-Item Instructions

- [x] Create `scripts/install-ce-workstation-cicd.sh` with all sections above
- [x] Make it executable: `chmod +x scripts/install-ce-workstation-cicd.sh`
- [x] Verify syntax: `bash -n scripts/install-ce-workstation-cicd.sh`
- [x] Verify help output: `bash scripts/install-ce-workstation-cicd.sh --help`
- [x] Commit with message: `feat: add unified CE workstation image install and CI/CD setup script`


## Verification Requirement

Run these commands to verify your work:

```bash
# 1. Syntax check
bash -n scripts/install-ce-workstation-cicd.sh && echo "✅ syntax OK"

# 2. Help output
bash scripts/install-ce-workstation-cicd.sh --help

# 3. File is executable
test -x scripts/install-ce-workstation-cicd.sh && echo "✅ executable" || echo "❌ not executable"
```

**CRITICAL:** Before distilling or committing, you MUST ask the user if they are happy. Only *after* their approval should you invoke the `@distillery` skill to package the state and drop control.
