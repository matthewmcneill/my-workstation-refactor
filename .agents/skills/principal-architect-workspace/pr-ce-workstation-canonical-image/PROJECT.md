# Project: CE Workstation Canonical Image Migration

## The Architectural Shift
In accordance with Phase 4 of the decoupled multi-workstation architecture, we are migrating the legacy "CE specific docker image" into a self-contained structure. Instead of creating a separate repository, we will house it within this repository as a **canonical example of a custom image authoring package**. 

This package will contain everything an image author needs: the Docker image source, self-describing metadata labels, and the Terraform scripts required to deploy a CI/CD pipeline that automatically builds and pushes the image to the user's Artifact Registry.

**Target Structure:**
`custom-images/ce-workstation/`
├── `image/` (Dockerfile & cloudbuild.yaml)
├── `terraform/` (CI/CD pipeline provisioning: Cloud Build trigger)
└── `README.md`

## Status
- **2026-07-21**: Human approved the Work Order decomposition. Initiating execution.

## Work Orders
- **[x] [wo1-extract-image-source](wo1-extract-image-source/WORKORDER.md):** Relocate the root `image/` directory (containing `Dockerfile` and `cloudbuild.yaml`) into `custom-images/ce-workstation/image/`.
- **[x] [wo2-add-metadata-labels](wo2-add-metadata-labels/WORKORDER.md):** Update the `Dockerfile` to implement the self-describing label taxonomy (`com.google.cloud.workstations.*`) so the dynamic installer can parse its configuration requirements.
- **[ ] [wo3-extract-cicd-terraform](wo3-extract-cicd-terraform/WORKORDER.md):** Extract the CI/CD terraform logic (Cloud Build triggers, etc.) from its legacy location and encapsulate it into `custom-images/ce-workstation/terraform/`. This terraform will stand up the pipeline that builds and pushes the image so it shows up in Artifact Registry.
- **[ ] [wo4-documentation](wo4-documentation/WORKORDER.md):** Author a `README.md` in the sub-folder explaining how to deploy this canonical image pipeline and how it serves as a template for future custom images.
