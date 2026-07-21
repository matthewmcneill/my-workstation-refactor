# Architecture Decision Record: Image Decoupling Project

## Context
Previously, the `user-workspace` terraform module was responsible for both provisioning the Cloud Workstation and setting up a Cloud Build CI/CD pipeline linked to a GitHub repository to build the underlying workstation image. This required users to possess complex GitHub PATs, violating short-lived token policies, and improperly coupled the image lifecycle to the infrastructure lifecycle.

## Decision
We pivoted to an "Image Factory" model where:
1. **Artifact Registry Extraction (WO1):** The Artifact Registry `my-workstation-image` repository was extracted and shifted to the `admin-bootstrap` phase so it exists prior to user deployment.
2. **Gutting User CI/CD Logic (WO2):** The `user-workspace` terraform was stripped of all Cloud Build, Trigger, and Scheduler logic, operating strictly as an image consumer.
3. **Dynamic Image Selection (WO3):** The `user-install.sh` installer script was refactored. We removed static GitHub configuration prompts and implemented a dynamic `gcloud` query (`gcloud artifacts docker images list`) against the centralized registry to let users select pre-built images at installation time.

## Consequences
- **Positive:** Users no longer need GitHub App Installations or PAT secrets to deploy a workstation. The deployment is vastly simplified.
- **Positive:** The architecture now natively supports a centralized image factory approach.
- **Negative (Mitigated):** Outdated `terraform.tfvars` containing deprecated GitHub variables (`enable_build_trigger`, `github_repository_url`, etc.) may cause Terraform validation issues if reused on older environments. We documented this as a known edge case for users upgrading existing environments.
