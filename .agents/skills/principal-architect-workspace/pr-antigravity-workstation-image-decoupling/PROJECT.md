# Project: Workstation Image Decoupling

## The Architectural Shift
We are pivoting the architecture of the Cloud Workstation deployment to decouple the image creation/CI/CD lifecycle from the workstation deployment lifecycle.

Currently, the user workspace terraform attempts to build the image (setting up Cloud Build v2 connections, triggers, and scheduler jobs). This requires the user running the terraform to possess complex GitHub PATs and violates Argolis short-lived token policies.

The new architecture assumes an "Image Factory" model:
1. The Artifact Registry is provisioned during the Admin Bootstrap phase, so it exists before the user deployment.
2. The User Workspace terraform is strictly an infrastructure consumer. It takes an image URL as a string and deploys the workstation. It contains ZERO logic for building images.
3. The `user-install.sh` script queries the Admin-provisioned Artifact Registry and presents the user with a dynamic list of available, pre-compiled images to choose from.
4. (Out of scope for this project) Image authors will use separate repositories to define their CI/CD pipelines (or manual build scripts) that push compiled images to the Admin-provisioned Artifact Registry.

## Status
- **2026-07-21**: Human approved the Work Order decomposition. Initiating execution.

## Work Orders
- **[ ] [wo1-shift-artifact-registry](wo1-shift-artifact-registry/WORKORDER.md):** Move `google_artifact_registry_repository` from `user-workspace` to `admin-bootstrap`.
- **[ ] [wo2-gut-cicd-logic](wo2-gut-cicd-logic/WORKORDER.md):** Delete `image-builder.tf`, remove github variables from `variables.tf`, and simplify `workstation.tf` in the `user-workspace` terraform.
- **[ ] [wo3-dynamic-installer](wo3-dynamic-installer/WORKORDER.md):** Rewrite `user-install.sh` to remove GitHub prompts and replace them with a dynamic `gcloud artifacts docker images list` menu.
