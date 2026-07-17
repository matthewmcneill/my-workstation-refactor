# Architecture Decision Record: Admin Bootstrap Refactoring

## Context
The infrastructure codebase was originally a monolith inside the `workstation/` directory. To improve separation of concerns, foundational infrastructure such as networking, IAM permissions, Artifact Registry resources, and the Cloud Workstation Cluster were moved to a new `terraform/admin-bootstrap` module. 

## Decision
- Extracted `google_compute_network`, `google_compute_subnetwork`, `google_compute_router`, and `google_compute_router_nat` into `admin-bootstrap/network.tf`.
- Extracted `google_workstations_workstation_cluster` into `admin-bootstrap/network.tf` (since it acts as the foundation for configs/instances).
- Extracted `google_service_account` and associated IAM roles into `admin-bootstrap/iam.tf`.
- Moved `image-builder.tf` entirely to `admin-bootstrap/image-builder.tf`.
- Retained `google_workstations_workstation_config`, `google_workstations_workstation`, and `google_workstations_workstation_iam_member` inside `workstation/workstation.tf` as bounded by WO1.
- Updated `workstation/variables.tf` to remove unused variables and created `admin-bootstrap/variables.tf` with the necessary ones.
- Exported outputs (`workstation_cluster_id`, `vpc_id`, `subnet_id`) from `admin-bootstrap/outputs.tf` so future layers can ingest them.

## Consequences
- The separation makes `admin-bootstrap` responsible for foundational layer and `workstation` responsible for user-specific instances.
- The `workstation/workstation.tf` file currently retains direct resource references to `google_workstations_workstation_cluster.default.workstation_cluster_id` and `google_service_account.my_workstation_sa.email` which will fail validation until they are updated to consume data sources or variables (to be handled in WO2).
