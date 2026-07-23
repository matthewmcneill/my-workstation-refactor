# Project: Antigravity Workstation Architecture Refactor

## Objective
Re-architect the `antigravity-workstation` repository to align with the principles of least privilege, strict separation of concerns, and Argolis Cloud Environments policies. The installation and lifecycle will be split into distinct boundaries: Admin Bootstrap, User Foundation, User Workspace, and disjoint Image CI/CD.

## Architectural Principles
1. **Admin Scope (Bootstrap):** Minimal surface area. Only IAM permissions and core APIs so the user can self-serve infrastructure.
2. **User Scope (Foundation):** User provisions shared infrastructure (VPC, Cluster, Artifact Registry) once.
3. **User Scope (Workstations):** User deploys lightweight workstation instances into the foundational cluster.
4. **Image Authoring Scope (CI/CD):** Disjoint pipeline pushing to the User's registry.

## Work Orders

- [x] **[wo1-admin-bootstrap](wo1-admin-bootstrap/WORKORDER.md):** Isolate the Admin Bootstrap to bare-minimum IAM and APIs. Remove VPC and Cluster from this scope.
- [x] **[wo2-user-foundation](wo2-user-foundation/WORKORDER.md):** Establish the User Foundation. Provision VPC, Subnets, Cloud Router, Cloud NAT, Workstations Cluster, and Artifact Registry.
- [x] **[wo3-user-workspace](wo3-user-workspace/WORKORDER.md):** Define the individual Workstation provisioner (Workstation Config and Workstation Instance).
- [x] **[wo4-script-refactor](wo4-script-refactor/WORKORDER.md):** Update `admin-install.sh`, `user-install.sh` and create new scripts to orchestrate the new terraform modules.
- [x] **[wo5-documentation](wo5-documentation/WORKORDER.md):** Re-introduce the finalized architecture documentation from the previous exploration.
