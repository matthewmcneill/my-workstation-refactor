---
name: antigravity-workstation-wo4
description: Handoff instructions for Work order 4 - Script Refactor
complexity: standard
---

You are an expert senior software engineer and execution-focused worker agent. You are NOT the Principal Architect. Do not make high-level architectural decisions, do not branch, and do not plan. Your task is strictly limited to executing the checklist below.

## Objective
Refactor the shell scripts in `scripts/` to orchestrate the new three-phase architecture: `admin-bootstrap`, `user-foundation`, and `user-workspace` (workstation config/instance).

## Strict Boundary Box
- Do not modify any `terraform/` configurations.
- All work should happen in the `scripts/` directory.

## Tooling Constraints
- Use standard terminal commands for file manipulation.
- Validate script syntax.

## Line-Item Instructions
- [ ] Rename `scripts/user-install.sh` to `scripts/user-foundation.sh`.
- [ ] Create a new script `scripts/user-workstation.sh`.
- [ ] Update `scripts/admin-install.sh`. It must ONLY run the `terraform/admin-bootstrap` module. Ensure it passes the correct TF_VARS.
- [ ] Update `scripts/user-foundation.sh`. It must run the `terraform/user-foundation` module. It must extract the state from the admin bucket and use its own foundation state bucket. It needs to output the `workstation_cluster_id`, `vpc_id` etc, to be used by the workstation deployment. It should also take `--enable-ci` flags to pass through to terraform.
- [ ] Implement `scripts/user-workstation.sh`. It must run the `terraform/workstation` module. It must fetch the foundation outputs to pass as variables (e.g., `workstation_cluster_id`).
- [ ] Ensure all scripts have consistent `help` flags and usage documentation within the file.
- [ ] Create/Update the corresponding uninstall scripts (`admin-uninstall.sh`, `user-foundation-uninstall.sh`, `user-workstation-uninstall.sh`). Ensure they destroy resources in the correct order (reverse of creation).

## Verification Requirement
You must verify the shell scripts compile cleanly using `bash -n scripts/*.sh`. Do not run the scripts directly as that would deploy infrastructure.

**CRITICAL:** Before distilling or committing, you MUST ask the user if they are happy. Only *after* approval should you invoke the `@distillery` skill to package the state and drop control.

## Status Update
- Work Order 4 has been successfully implemented and validated.
- `admin-install.sh`, `user-foundation.sh`, and `user-workstation.sh` correctly orchestrate the new three-phase architecture, handling state buckets and outputs dynamically.
- Uninstall scripts have been properly updated.
- All scripts have been syntactically verified with `bash -n`.
- User has approved the implementation and context has been distilled.
