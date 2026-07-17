# Graveyard & Dead-ends: Admin Bootstrap Refactoring

## Failed Attempts & Expected Errors
- **`terraform validate` in `workstation/`**: Due to the strict boundary box of Work Order 1, the `google_workstations_workstation_config` and `google_workstations_workstation` resources were left unmodified in `workstation/workstation.tf`. Because the `google_workstations_workstation_cluster`, `google_artifact_registry_repository`, and `google_service_account` resources were moved to `terraform/admin-bootstrap`, validation in the `workstation/` module currently fails because it tries to reference resources that no longer exist in its state/module. 
- Do **not** attempt to fix these reference errors inside `workstation/workstation.tf` during WO1, as it falls outside the requested execution boundary. This will be remediated in the next phase (WO2) which will likely wire up terraform outputs or data sources.
