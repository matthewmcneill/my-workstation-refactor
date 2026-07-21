# Architecture Decision: Dynamic Installer

## Context
The previous user-install.sh script used a static case statement to select workstation images and also prompted for GitHub-related variables to configure image builds dynamically via Cloud Build.

## Decision
As part of the image decoupling initiative, we replaced the static image menu with a dynamic menu that queries Google Artifact Registry using `gcloud artifacts docker images list`. The script now appends available custom images found in the user's pre-provisioned artifact registry to the static list of Google predefined images. All GitHub App dependencies (installation ID, repo URL, build trigger flags) have been removed from the script and terraform.tfvars generation, as the user workspace no longer handles the image build phase.

## Consequences
- `user-install.sh` is much cleaner and focused strictly on user workspace provisioning.
- **Known Issue / Out of Scope:** If a user chooses to reuse an existing `terraform.tfvars` file (by answering 'Y' to the prompt), the script does not scrub the old variables. They will remain in the file. This could cause terraform errors if the user-workspace module no longer accepts these variables. This needs to be handled either manually or via a separate migration script.
