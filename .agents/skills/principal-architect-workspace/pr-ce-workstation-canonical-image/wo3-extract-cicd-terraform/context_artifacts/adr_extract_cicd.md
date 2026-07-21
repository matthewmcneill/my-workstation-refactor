# Architecture Decision Record: Extract CI/CD Pipeline

## Context
The legacy architecture coupled the CI/CD image-building process (Cloud Build Triggers, GitHub Webhooks, Cloud Scheduler triggers) with the `user-workspace` terraform, which is typically deployed dynamically for end-users. Image builds are static and orthogonal to tenant workspaces; coupling them causes pipeline deployments per tenant workspace, conflicting configurations, and unnecessary IAM privileges granted at runtime.

## Decision
The CI/CD pipeline resources:
- `google_cloudbuildv2_connection`
- `google_cloudbuildv2_repository`
- `google_cloudbuild_trigger`
- `google_cloud_scheduler_job`
- `google_service_account` for build and scheduler

Were fully extracted into `custom-images/ce-workstation/terraform/`. This directory now acts as the sole orchestrator for configuring the automated build process for the canonical image.

## Consequences
- The Artifact Registry repository itself remains defined elsewhere (currently within `user-workspace` but likely being shifted to `admin-bootstrap`) since it is a central sink that the pipeline pushes into.
- Image building and user workspace provisioning can now evolve entirely independently.
