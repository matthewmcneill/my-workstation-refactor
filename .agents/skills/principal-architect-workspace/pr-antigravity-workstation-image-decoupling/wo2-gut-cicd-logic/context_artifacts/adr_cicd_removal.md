# ADR: CI/CD Logic Removal from User Workspace

## Context
The previous architecture included image building (CI/CD) logic directly within the `user-workspace` terraform module, including variables and resources for GitHub connections, triggers, and scheduler jobs. The goal of this change is to decouple the image creation from the user workspace itself. The user workspace should purely be a consumer of a pre-built image URL.

## Decision
- Removed `image-builder.tf` entirely to delete GitHub and Cloud Build/Scheduler resources.
- Cleaned up `variables.tf` to remove `github_repository_url`, `github_app_installation_id`, `github_branch`, `scheduler_region`, `artifact_registry_name`, and `enable_build_trigger`.
- Simplified the `workstation.tf` configuration by removing the ternary conditional `var.enable_build_trigger` on the workstation image. It now simply assigns `var.workstation_image` to the container.

## Consequences
- The `user-workspace` terraform module is now solely responsible for deploying the workstation instance and configuration, avoiding complex conditional logic.
- Image building and pushing to Artifact Registry must now be handled completely outside of this module (e.g., via GitHub Actions or the `admin-bootstrap` module).
