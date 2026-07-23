# Architecture Decision Record: WO4 Script Refactoring

## Context
The shell scripts needed to be refactored to orchestrate a new three-phase architecture: `admin-bootstrap`, `user-foundation`, and `user-workspace`. Previously, the user install script was handling both foundation and workstation.

## Decision
- Split `user-install.sh` into `user-foundation.sh` and `user-workstation.sh`.
- `user-foundation.sh` is responsible for foundational networking, artifact registry, and CI/CD elements, using its own state bucket (`<project_id>-foundation-tfstate`).
- `user-workstation.sh` queries foundation outputs (e.g., `workstation_cluster_id`) and manages the workstation cluster, using a dedicated state bucket (`<project_id>-workstation-tfstate`).
- Uninstall scripts were mirrored to properly destroy resources with independent state bucket lookups.
- Standardized flags (`--help`, `--auto-approve`, `--enable-ci`) across scripts for consistent UX.
