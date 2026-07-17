# State Configuration: User Workspace

## Current Architecture
- Directory: `terraform/user-workspace/`
- Core file: `workstation.tf` containing `google_workstations_workstation_config`, `google_workstations_workstation`, and `google_workstations_workstation_iam_member`.
- Missing resources: Service account and cluster creation have been deferred to `admin-bootstrap` and are now inputs.

## Expected Variables
- `workstation_cluster_id`: The ID of the workstation cluster provided by admin bootstrap.
- `workstation_sa_email`: The service account email for the workstation provided by admin bootstrap.
- `workstation_image`: The full path to the workstation container image.
- `project_id`, `workstation_user`, `region`, `machine_type`, `idle_timeout`, `workstation_disk_size`.
