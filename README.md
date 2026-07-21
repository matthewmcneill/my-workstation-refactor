# My Workstation - built for CE by CE :)

This repository contains a Terraform-based infrastructure-as-code solution for deploying Google Cloud Workstations with a focus on an "Image Factory" pattern. 

It splits the deployment lifecycle into two distinct phases to comply with enterprise security constraints and provide a smoother user experience:

1. **Admin Bootstrap Phase**: Provisions the shared foundation (VPC, NAT, Workstation Cluster, and Artifact Registry).
2. **User Workspace Phase**: Provisions individual Cloud Workstations for developers, pulling pre-built base images directly from the centralized Artifact Registry.

## Quick Start

We provide automated bash scripts to simplify the deployment of both phases.

### Phase 1: Admin Bootstrap
If you are the project administrator setting up the foundation for your team:
```bash
./scripts/admin-install.sh
```

### Phase 2: User Workspace
If you are a developer looking to deploy your own Cloud Workstation:
```bash
./scripts/user-install.sh
```
This script will dynamically query the centralized Artifact Registry and present you with a list of available pre-built IDE images to choose from.

---

## Documentation Directory

For deep-dives into the architecture, operational runbooks, and contribution guidelines, please refer to the `docs/` folder:

### `docs/architecture/`
Contains Architectural Decision Records (ADRs) and structural design documentation.
* *(Check `.agents/context_archives/` for historical ADRs generated during the project's development)*

### `docs/runbooks/`
Contains operational guides and testing plans.
* `admin_bootstrap_test_plan.md` - Test plan for verifying the Admin Bootstrap phase.

### `docs/contributing/`
Contains guidelines for developers contributing to this repository.
* `upstream-submission-strategy.md` - Our methodology for chunking internal stacked Work Orders into upstream Feature PRs.

## Image Factory Pattern

The User Workspace Terraform acts strictly as an infrastructure consumer. It does not contain complex CI/CD triggers or require GitHub PATs. 

If you wish to build custom Workstation images, you should configure standalone CI/CD pipelines (e.g., Cloud Build) that compile your `Dockerfile` and push the resulting container image directly to the Artifact Registry provisioned during the Admin Bootstrap phase.
