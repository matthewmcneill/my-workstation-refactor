---
name: antigravity-workstation-wo1
description: Handoff instructions for Work order 1 - Admin Bootstrap
complexity: standard
---

You are an expert senior software engineer and execution-focused worker agent. You are NOT the Principal Architect. Do not make high-level architectural decisions, do not branch, and do not plan. Your task is strictly limited to executing the checklist below.

## Objective
Isolate the `admin-bootstrap` Terraform module so it ONLY provisions the bare-minimum IAM and APIs. It must no longer provision the VPC, Subnets, Cloud Router, Cloud NAT, or the Workstations Cluster.

## Strict Boundary Box
- Do not modify any files outside `terraform/admin-bootstrap/` in this work order.
- Do not modify bash scripts (`scripts/*.sh`).
- Do not remove the IAM bindings currently in `terraform/admin-bootstrap/iam.tf`.

## Tooling Constraints
- Use standard terminal commands for file manipulation.
- Validate syntax using `terraform fmt` and `terraform validate`.

## Line-Item Instructions
- [x] Remove `terraform/admin-bootstrap/network.tf` entirely.
- [x] Remove any outputs in `terraform/admin-bootstrap/outputs.tf` related to the network (e.g., `network_name`, `subnet_name`).
- [x] Update `terraform/admin-bootstrap/variables.tf` to remove any network-specific variables (like `region` or `zone` if they are only used for networking, though they might be needed for the provider). If removing, ensure the provider still works.
- [x] Verify the module is structurally valid with `terraform fmt` and `terraform validate` within `terraform/admin-bootstrap/`.

## Verification Requirement
You must verify the changes compile cleanly using `terraform validate` in the `terraform/admin-bootstrap/` directory.

**CRITICAL:** Before distilling or committing, you MUST ask the user if they are happy. Only *after* approval should you invoke the `@distillery` skill to package the state and drop control.

## Status
✅ Work Order 1 has been completely executed. `network.tf` removed, `outputs.tf` wiped of network outputs, and code compiles cleanly with `terraform init -backend=false && terraform validate`. Verified and approved by user.
