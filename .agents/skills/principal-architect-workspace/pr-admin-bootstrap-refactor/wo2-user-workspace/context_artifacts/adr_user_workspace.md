# Architecture Decision Record: User Workspace Variables

## Context
During Work Order 2, the user workspace (`workstation/` moved to `terraform/user-workspace/`) had dangling references to resources that were migrated to the admin bootstrap state in Work Order 1. 

## Decision
Instead of configuring a `terraform_remote_state` data source directly within the user workspace to pull from the admin state, standard variables (`workstation_cluster_id`, `workstation_sa_email`, `workstation_image`) were introduced. 

## Rationale
Using variables decouples the user workspace from the specific implementation details of the admin state's remote state backend, making it easier to provide these values via `terraform.tfvars`, environment variables, or a higher-level orchestration tool.

## Consequences
The user workspace is now fully parameterized. Any pipeline or script provisioning this workspace must provide the `workstation_cluster_id`, `workstation_sa_email`, and `workstation_image` variables.
