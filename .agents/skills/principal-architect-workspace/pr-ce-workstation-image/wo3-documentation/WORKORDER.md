---
name: ce-workstation-image-wo3
description: Handoff instructions for Work Order 3 — Documentation
complexity: mechanical
---

# WO3: Documentation

**Role Definition:** You are an expert senior software engineer and execution-focused worker agent. You are NOT the Principal Architect. Do not make high-level architectural decisions, do not branch, and do not plan. Your task is strictly limited to executing the checklist below.

**Objective:** Create `custom-images/ce-workstation/README.md` documenting the canonical image example, and update the main `README.md` to reflect the new directory structure and install script.

**Parent Project:** `ce-workstation-image` (PR: CE Workstation Image — Canonical Example). Human approval of decomposition recorded in `.agents/skills/principal-architect-workspace/pr-ce-workstation-image/PROJECT.md`.

## Strict Boundary Box

- **ONLY** create/modify `custom-images/ce-workstation/README.md` and `README.md` (repo root).
- Do **NOT** modify any Terraform files, any scripts, the Dockerfile, the image-authoring-guide, or any `.agents/` files.
- Do **NOT** create any branches or make architectural decisions.

## Tooling Constraints

- Use standard file operations. Verify with `grep` checks.

## Context to Read First

Before writing documentation, read these files to understand what you're documenting:
- `custom-images/ce-workstation/image/Dockerfile` — the image contents and labels
- `custom-images/ce-workstation/image/cloudbuild.yaml` — the build config
- `scripts/install-ce-workstation-cicd.sh` — the unified install script
- `docs/contributing/image-authoring-guide.md` — the image authoring guide (link to this)
- `README.md` — the current main README (you will update this)

## Line-Item Instructions

### Task A: Create `custom-images/ce-workstation/README.md`

- [ ] Create `custom-images/ce-workstation/README.md` with the following sections:

**Title:** `# CE Workstation — Custom Image`

**Section: What This Image Contains**
- State it extends `code-oss:latest` (Google's Cloud Workstation IDE base)
- List the major tool categories installed (read the Dockerfile for the actual list):
  - Cloud CLIs: gcloud (inherited), az, aws, pulumi
  - IaC: terraform, packer, kustomize
  - Dev Tools: gh, glab, uv, bun, ollama, shellcheck, direnv, jq, yq
  - AI: gemini-cli, agy CLI
  - Monitoring: k9s, btop, htop
  - Shell: zsh
- Note: VS Code extensions installed at startup via `120-install-extensions.sh`

**Section: Docker Label Configuration**
- Show the 4 LABEL values and what they control
- Reference the taxonomy docs in `docs/contributing/image-authoring-guide.md` (use relative link: `../../docs/contributing/image-authoring-guide.md`)

**Section: Quick Start — Build & Install**
- Point to the unified script:
  ```bash
  ./scripts/install-ce-workstation-cicd.sh
  ```
- Explain this builds the image AND optionally sets up CI/CD
- Mention `--skip-cicd` flag for image-only build
- Mention `--help` for full options

**Section: Manual Build**
- Show the manual `gcloud builds submit` command:
  ```bash
  gcloud builds submit . \
    --config=custom-images/ce-workstation/image/cloudbuild.yaml \
    --substitutions=_IMAGE_NAME=<REGION>-docker.pkg.dev/<PROJECT_ID>/workstation-images/ce-workstation \
    --service-account=projects/<PROJECT_ID>/serviceAccounts/my-workstation-cloudbuild-sa@<PROJECT_ID>.iam.gserviceaccount.com \
    --project=<PROJECT_ID> \
    --region=<REGION>
  ```

**Section: Prerequisites**
- Created At: 2026-07-23T11:41:50+01:00
- Completed At: 2026-07-23T11:42:31+01:00
- Phase 1 (admin-bootstrap) must be completed
- Phase 2 (user-foundation) must be completed
- GitHub PAT must be added to Secret Manager

### Task B: Update `README.md` (repo root)

- [ ] In the **Repository Directory Structure** section, update the tree. Replace:
  ```
  └── image/                            # Reference CE workstation Docker image definition
  ```
  With:
  ```
  ├── custom-images/                    # Phase 4: Custom workstation image definitions
  │   └── ce-workstation/              # Canonical CE developer image (reference implementation)
  │       ├── image/                   # Dockerfile, cloudbuild.yaml, startup scripts
  │       └── README.md               # Image documentation
  ```

- [ ] In the **scripts listing** within the tree, add after the `nuke-all.sh` line:
  ```
  │   ├── install-ce-workstation-cicd.sh  # Builds CE image & sets up CI/CD automation
  ```

- [ ] In the **Phase 4** description in the "4-Phase Architecture Overview" section, add a note that `custom-images/ce-workstation/` is the canonical reference implementation.

- [ ] Commit all changes with message: `docs: add CE workstation image README and update main README structure`

## Verification Requirement

Run these commands to verify your work:

```bash
# 1. Verify ce-workstation README exists and has key sections
grep -c "Quick Start\|Manual Build\|Docker Label\|What This Image" custom-images/ce-workstation/README.md

# 2. Verify main README references new structure
grep "ce-workstation" README.md
grep "install-ce-workstation-cicd" README.md
```

**CRITICAL:** Before distilling or committing, you MUST ask the user if they are happy. Only *after* their approval should you invoke the `@distillery` skill to package the state and drop control.
