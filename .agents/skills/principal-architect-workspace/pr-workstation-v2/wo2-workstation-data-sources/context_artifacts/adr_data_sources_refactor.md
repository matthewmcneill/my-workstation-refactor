# Architecture Decision Record: Workstation Data Source Discovery

## Context
Previously, `terraform/workstation/` required outputs from the foundation or admin-bootstrap module passed in as explicit input variables (e.g. `var.workstation_cluster_id`). This coupled the deployment phases.

## Decision
Refactored `terraform/workstation/` to discover infrastructure using GCP data sources:
1. `data.google_workstations_workstation_cluster.default`: Discovers cluster by `project_id`, `region`, and `workstation_cluster_name`.
2. `data.google_artifact_registry_repository.registry`: Discovers Artifact Registry repository by `project_id`, `region`, and `artifact_registry_name`.
3. `data.google_service_account.workstation_sa`: Discovers service account email by `project_id` and `workstation_sa_name`.

## Consequences
- The workstation module only needs `project_id`, `region`, and resource names to operate.
- Removed `workstation_cluster_id` from `variables.tf`.
- Added required `workstation_name` input variable and default name variables for cluster, registry, and service account.
