# Graveyard: User Foundation

## Missing Workstations Definitions
During the retrieval of previous implementations from the `admin-bootstrap` module in commit `bd75d0b`, the file `terraform/admin-bootstrap/workstations.tf` could not be found. 
- Dead-end: Trying to restore `workstations.tf` from the `admin-bootstrap` git history. 
- Solution: The `google_workstations_workstation_cluster` resource was extracted from `network.tf` instead, where it had been originally placed.
