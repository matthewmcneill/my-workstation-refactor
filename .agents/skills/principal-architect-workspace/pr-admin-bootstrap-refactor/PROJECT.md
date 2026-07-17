# Project: Admin Bootstrap Refactor (my-workstation)

## Goal
Restructure the `my-workstation` repository to separate the Infrastructure-as-Code into an "Admin Bootstrap" phase and a "User Provisioning" phase. This enforces the Principle of Least Privilege in Argolis environments by preventing normal users from requiring project owner roles to spin up workstations.

## Strategic Plan
The repository is decomposed into:
1. `terraform/admin-bootstrap/`: Contains VPC, subnets, routers, NAT, and the Workstation Cluster (the Platform layer).
2. `terraform/user-workspace/`: Contains the Workstation Config, Workstation instance, Artifact Registry, Cloud Build triggers, and Service Accounts (the Tenant layer).

## Status Log
- **2026-07-17:** User approved plan / decomposition.
- **2026-07-17:** wo1-admin-bootstrap completed successfully.
- **2026-07-17:** wo2-user-workspace completed successfully.
- **2026-07-17:** wo3-automation-scripts completed successfully.

## Work Orders
- **[x] [wo1-admin-bootstrap](wo1-admin-bootstrap/WORKORDER.md):** Create the `admin-bootstrap` directory and move infrastructure resources into it.
- **[x] [wo2-user-workspace](wo2-user-workspace/WORKORDER.md):** Create the `user-workspace` directory and move workstation config and instance resources into it.
- **[x] [wo3-automation-scripts](wo3-automation-scripts/WORKORDER.md):** Create installation and uninstallation scripts.
- **[ ] [wo4-tenant-shift](wo4-tenant-shift/WORKORDER.md):** Shift the image builder, artifact registry, and workstation service account into the user-workspace phase.
