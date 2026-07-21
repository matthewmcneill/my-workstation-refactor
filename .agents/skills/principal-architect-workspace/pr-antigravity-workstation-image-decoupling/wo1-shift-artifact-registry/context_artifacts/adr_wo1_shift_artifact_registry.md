# ADR: Shift Artifact Registry (WO1)

## Context and Problem
The `google_artifact_registry_repository` resource was previously defined in the `user-workspace` terraform module. This tightly coupled the infrastructure provisioning lifecycle with the image CI/CD lifecycle.

## Decision
As part of the image decoupling effort, the `google_artifact_registry_repository` was removed from `user-workspace` and recreated in the `admin-bootstrap` terraform module. 

## Consequences
- The Artifact Registry is now provisioned during the Admin Bootstrap phase, making it available before user deployment.
- The `user-workspace` terraform is now strictly an infrastructure consumer. We introduced a `data "google_artifact_registry_repository" "repository"` block in `user-workspace/image-builder.tf` to maintain existing downstream references to `repository_id` without breaking validation.
