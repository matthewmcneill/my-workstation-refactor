# Graveyard: Extract CI/CD Pipeline

## Missing File Issue

### Problem
When attempting to extract the `image-builder.tf` logic from `terraform/user-workspace/`, we discovered that another PR/branch had already proactively gutted this file. This left the current branch without the source logic.

### Solution
Instead of abandoning the extraction or redefining the logic from scratch, the historic git log was probed:
`git log --all --full-history --oneline -- "**/image-builder.tf"`

We identified the commit `0c885ff` as the point prior to deletion, and used `git show 0c885ff:terraform/user-workspace/image-builder.tf` to pull the precise historic configuration of the cloud build triggers and scheduler jobs, porting them successfully into `custom-images/ce-workstation/terraform/main.tf`.

Future agents should note that `user-workspace/image-builder.tf` now exclusively houses the `google_artifact_registry_repository` and its lifecycle policy.
