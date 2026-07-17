# Project: Admin Bootstrap Refactor (my-workstation)

## Goal
Restructure the `my-workstation` repository to separate the Infrastructure-as-Code into an "Admin Bootstrap" phase and a "User Provisioning" phase. This enforces the Principle of Least Privilege in Argolis environments by preventing normal users from requiring project owner roles to spin up workstations.

## Strategic Plan
The current repository has all Terraform in `workstation/`. We need to decompose it into:
1. `terraform/admin-bootstrap/`: Contains VPC, subnets, routers, NAT, service accounts, IAM bindings, Artifact Registry, Cloud Build triggers, and the Workstation Cluster.
2. `terraform/user-workspace/`: Contains only the Workstation Config and the Workstation instance, utilizing the resources paved by the admin.

## Status Log
- **2026-07-17:** User approved plan / decomposition.
- **2026-07-17:** wo1-admin-bootstrap completed successfully.
- **2026-07-17:** wo2-user-workspace completed successfully.

## Work Orders
- **[x] [wo1-admin-bootstrap](wo1-admin-bootstrap/WORKORDER.md):** Create the `admin-bootstrap` directory and move infrastructure resources into it.
- **[x] [wo2-user-workspace](wo2-user-workspace/WORKORDER.md):** Create the `user-workspace` directory and move workstation config and instance resources into it.
