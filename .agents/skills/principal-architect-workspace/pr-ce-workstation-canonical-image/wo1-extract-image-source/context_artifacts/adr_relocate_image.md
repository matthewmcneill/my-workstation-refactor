# Architecture Decision Record: Relocate Image Directory

## Context
As part of standardizing the repository layout, the `image/` directory located at the repository root needed to be relocated to a customized workspace path: `custom-images/ce-workstation/image/`.

## Decision
We moved `Dockerfile`, `cloudbuild.yaml`, and `scripts/` to `custom-images/ce-workstation/image/`. No changes were made to the files themselves, and importantly, no Terraform configurations were modified as per the strict boundary box constraints.
