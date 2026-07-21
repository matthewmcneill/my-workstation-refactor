---
name: pr-antigravity-workstation-image-decoupling-wo3
description: Handoff instructions for Work order 3 - Dynamic Installer
complexity: standard
---

# pr-antigravity-workstation-image-decoupling / WO3 - Dynamic Installer

You are an expert senior software engineer and execution-focused worker agent. You are NOT the Principal Architect. Do not make high-level architectural decisions, do not branch, and do not plan. Your task is strictly limited to executing the checklist below.

## Objective
Rewrite the `scripts/user-install.sh` script to remove all GitHub-related prompts and replace the image selection menu with a dynamic menu that queries the pre-provisioned Artifact Registry using `gcloud`.

## Strict Boundary Box
- Do not modify any terraform files (they have already been refactored in previous WOs).
- Only modify `scripts/user-install.sh`.

## Line-Item Instructions
- [ ] In `scripts/user-install.sh`, completely remove the static text menu (lines ~51-58) and the `case` statement handling (lines ~65-100).
- [ ] Remove any references to `github_app_installation_id`, `github_repository_url`, and `enable_build_trigger`.
- [ ] Implement a dynamic menu for `workstation_image`:
  - It should still offer the Google predefined images (Code OSS, IntelliJ, PyCharm).
  - It should use `gcloud artifacts docker images list LOCATION-docker.pkg.dev/PROJECT_ID/REPOSITORY_NAME --format="value(package,version)"` to dynamically fetch images from the artifact registry (use variables like `${region}-docker.pkg.dev/${project_id}/my-workstation-image`). Note: you may need to ask for `region` and `project_id` slightly earlier in the script to construct this query.
  - Present these dynamic choices alongside the static ones to the user.
  - Set the `workstation_image` variable based on their selection.
- [ ] Ensure the generated `terraform.tfvars` strictly sets only the remaining required variables (`project_id`, `region`, `workstation_cluster_id`, `workstation_user`, `workstation_image`).
- [ ] Test your script syntax (e.g. `bash -n scripts/user-install.sh` or shellcheck) and verify logic.
- [ ] Surface any findings or issues that fall outside this scope to me in your final message; do not file external issues yourself.

## Verification Requirement
You must verify your bash script is syntactically valid and the logic is sound.
**CRITICAL:** Before distilling or committing, you MUST ask the user if they are happy. Only *after* approval should you invoke the `@distillery` skill to package the state and drop control.

---
**Status Update (2026-07-21):**
Work Order 3 has been successfully completed. The `user-install.sh` script now implements a dynamic gcloud query for custom base images, and GitHub-related tfvars have been removed. User approval was obtained, and context has been distilled via the distillery skill.
