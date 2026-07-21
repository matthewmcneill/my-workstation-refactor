# Architecture Decision Record: Workstation Module

## Context
We needed to extract the workstation instance and configuration provisioning logic into its own isolated module (`terraform/workstation/`) within the `antigravity-workstation` repository, decoupling it from the administrative bootstrap and foundation structures.

## Decision
- Extracted `google_workstations_workstation_config`, `google_workstations_workstation`, and `google_workstations_workstation_iam_member` resources into a dedicated `workstation.tf`.
- Ensured inputs like `workstation_cluster_id` and `artifact_registry_name` are passed as variables, derived from the foundation module's output.
- Re-used the boilerplate files (`backend.tf`, `provider.tf`, `services.tf`) from `terraform/user-foundation/` for consistency.

## Consequences
- The individual user workspace setup is now clearly separated from the underlying foundational network and cluster configurations.
- Improves maintainability and independent deployments of the workstation instances.
