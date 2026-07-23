# ADR: Unified Install Script Design (`scripts/install-ce-workstation-cicd.sh`)

## Context
Work Order 2 requested a single unified Bash script (`scripts/install-ce-workstation-cicd.sh`) that builds the CE custom workstation image and optionally configures automated CI/CD infrastructure (Cloud Build trigger and weekly Cloud Scheduler job) using `gcloud` CLI commands exclusively (no Terraform) to respect multi-tenant boundaries.

## Decisions Made

1. **Idempotency and Resource Existence Verification**:
   - Before attempting to create GCP resources (Cloud Build Connection, Repository link, Trigger, Scheduler job), the script checks whether they already exist via `gcloud ... describe`. If found, creation steps are skipped gracefully.

2. **UX Alignment**:
   - Reused identity validation logic (`validate_argolis_email`) matching `@gcp.altostrat.com` and `@googlecloud.corp-partner.google.com`.
   - Reused auto-detection patterns for project ID, region, and GitHub repository URL (`git remote get-url origin`).

3. **Prerequisite Checks**:
   - Added validation for existing Artifact Registry repository `workstation-images`, Cloud Build SA `my-workstation-cloudbuild-sa`, and Secret Manager secret `github-pat-secret` before starting builds.

4. **Multi-Tenant Safety**:
   - Executed image builds and trigger setup entirely via `gcloud` calls scoped to the target project, ensuring non-admin users cannot accidentally break or mutate shared root Terraform state.
