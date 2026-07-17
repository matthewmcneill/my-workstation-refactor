**Title:** `[Admin Bootstrap Refactor]: Separate IaC into Admin and User phases`

**Body:**
### What this PR does
This PR completely restructures the Terraform infrastructure definitions. It replaces the monolithic `workstation/` directory with two decoupled directories:
1. `terraform/admin-bootstrap/`: Contains the foundational, project-level infrastructure (VPC, Subnets, Routers, Cloud NAT, Service Accounts, IAM Bindings, Artifact Registry, Cloud Build Triggers, and the Cloud Workstation Cluster itself).
2. `terraform/user-workspace/`: Contains only the Workstation Configuration and the Workstation Instance, wired up to receive parameters from the admin bootstrap layer.

### Why these changes are necessary
To align with the Argolis Identity and Access policies. Previously, to spin up a workstation, a user required high-level project administrative privileges (e.g., `roles/owner` or network admin) because the Terraform code created VPCs and Service Accounts alongside the workstation. 
By splitting the IaC into two phases, an Admin can pre-pave a project with the secure networking and builder pipelines (Principle of Least Privilege). A normal user/collaborator can then be safely dropped into that project with only `roles/workstations.admin` and `roles/iam.serviceAccountUser` to deploy their own workstation instance using the `user-workspace` terraform.

### Testing
- `admin-bootstrap` and `user-workspace` Terraform code extraction verified manually. 
- Variables and remote state outputs have been successfully mapped between the two phases.
