# Architecture Decision Record: User Foundation Module

## Context
The infrastructure required separating admin bootstrap (tenant-level resources) from user foundation (project-level resources). This work order separated out the VPC, subnets, NAT, and Workstation cluster into a distinct module: `user-foundation`.

## Decisions
- Renamed the `user-workspace` placeholder to `user-foundation` to align with the correct terminology.
- The `user-foundation` module exclusively contains shared infrastructure provisioned once per project.
- Excluded individual workstation definitions (`workstation.tf`) which will be deployed in WO3.
- Kept image building components (Cloud Build, Cloud Scheduler, Artifact Registry) in this module.
- Consolidated outputs into `outputs.tf` for easy reference by future modules.
