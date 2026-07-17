# Current State: Admin Bootstrap

## `terraform/admin-bootstrap/`
- `iam.tf`: Contains `my-workstation-sa` service account and its project-level IAM bindings.
- `network.tf`: Contains the VPC, Subnet, Router, NAT, and the `google_workstations_workstation_cluster.default` resource.
- `image-builder.tf`: Unchanged from original except location. Contains Artifact Registry, Cloud Build triggers, and Scheduler.
- `outputs.tf`: Outputs `workstation_cluster_id`, `vpc_id`, and `subnet_id`.
- `variables.tf`: Contains variables needed by the above (e.g. `project_id`, `region`, `machine_type`, `artifact_registry_name`, `github_repository`, etc).

## `workstation/`
- `workstation.tf`: Contains `google_workstations_workstation_config.default`, `google_workstations_workstation.default`, and `google_workstations_workstation_iam_member.member`. Still contains raw terraform resource references to the extracted bootstrap resources.
- `variables.tf`: Stripped of variables unused in this module (`github_repository`, `github_branch`, `artifact_registry_name`, `scheduler_region`).
- `provider.tf`, `services.tf`, `backend.tf`: Unchanged.
