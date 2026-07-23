# Architecture Decision Record: Clean User Foundation

## Context & Objective
The CI/CD pipeline resources were previously bundled into `terraform/user-foundation/image-builder.tf`. The decision was made to decouple build pipelines so each custom image in `custom-images/<name>/terraform/` owns its build trigger independently.

## Key Changes
1. Removed `image-builder.tf` entirely.
2. Extracted the `google_artifact_registry_repository` resource into its own dedicated file `terraform/user-foundation/artifact-registry.tf` to keep Artifact Registry in user-foundation.
3. Cleaned `variables.tf` to remove build trigger and Cloud Scheduler variables (`enable_build_trigger`, `github_app_installation_id`, `github_repository_url`, `github_branch`, `scheduler_region`).
4. Updated `services.tf` to remove unused API enablements (`cloudbuild.googleapis.com`, `cloudscheduler.googleapis.com`), maintaining only required APIs (`artifactregistry.googleapis.com`, `iam.googleapis.com`).
5. Removed unused `github_repository` variable reference from `terraform.tfvars.example`.
