---
name: antigravity-workstation-wo2
description: Handoff instructions for Work order 2 - User Foundation
complexity: standard
---

You are an expert senior software engineer and execution-focused worker agent. You are NOT the Principal Architect. Do not make high-level architectural decisions, do not branch, and do not plan. Your task is strictly limited to executing the checklist below.

## Objective
Establish the `user-foundation` Terraform module. This module is responsible for the shared infrastructure provisioned by the User exactly once per project: VPC, Subnets, Cloud Router, Cloud NAT, Workstations Cluster, Artifact Registry, and the CI/CD pipeline triggers (Cloud Build and Cloud Scheduler).

## Strict Boundary Box
- Do not modify `terraform/admin-bootstrap/` in this work order.
- Do not modify `scripts/*.sh` in this work order.
- All work should happen in a new directory: `terraform/user-foundation/`.

## Tooling Constraints
- Use standard terminal commands for file manipulation.
- Validate syntax using `terraform init -backend=false`, `terraform fmt` and `terraform validate`.

## Line-Item Instructions
- [ ] Rename the existing `terraform/user-workspace` directory to `terraform/user-foundation`.
- [ ] In `terraform/user-foundation/`, keep the `backend.tf`, `provider.tf`, and `services.tf`.
- [ ] Create `terraform/user-foundation/network.tf` and move the VPC, Subnet, Cloud Router, and Cloud NAT definitions into it (the ones that were previously in `admin-bootstrap` before we deleted them in the last WO. You will need to recreate them based on standard GCP patterns or pull them from `bd75d0b`'s `terraform/admin-bootstrap/network.tf`).
- [ ] Create `terraform/user-foundation/workstation-cluster.tf` and add the `google_workstations_workstation_cluster` resource (also previously in `admin-bootstrap`). 
- [ ] Keep `terraform/user-foundation/image-builder.tf` as it is (it contains the Artifact Registry, Cloud Build Trigger, and Cloud Scheduler).
- [ ] Remove `terraform/user-foundation/workstation.tf` entirely (this will go in WO3).
- [ ] Create `terraform/user-foundation/outputs.tf` to export `vpc_id`, `subnet_id`, and `workstation_cluster_id`.
- [ ] Update `terraform/user-foundation/variables.tf` to ensure it has the correct variables required by the resources above (e.g. `project_id`, `region`, `artifact_registry_name`, `enable_build_trigger`, `github_app_installation_id`, `github_repository_url`, `github_branch`, `scheduler_region`). Remove `workstation_user` or any other variables only needed for individual workstations.

## Verification Requirement
You must verify the changes compile cleanly using `terraform init -backend=false && terraform validate` in the `terraform/user-foundation/` directory.

**CRITICAL:** Before distilling or committing, you MUST ask the user if they are happy. Only *after* approval should you invoke the `@distillery` skill to package the state and drop control.

## Status Update
- 2026-07-21T16:51:41Z: User approved the implementation. All checklist items are completed successfully. Distilling state and terminating session.
