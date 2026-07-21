# ADR: Workstation Image Decoupling & Multi-Workstation Architecture

## The Problem
The legacy `my-workstation` architecture tightly coupled Image CI/CD (Cloud Build, GitHub connections) with Infrastructure Provisioning (VPC, Clusters, Workstation Configs).
*   **Compliance Issue:** Requiried users to supply GitHub PATs during infrastructure deployment, violating Argolis policies on short-lived tokens.
*   **Scaling Issue:** Prevented users from easily running multiple distinct workstations in the same cluster/project due to monolithic Terraform state.

## The Decision
We are shifting to an **Image Factory** pattern coupled with **Self-Describing Artifacts**:
1.  **Three-Script Lifecycle:**
    *   `admin-install.sh`: Minimal bootstrap (APIs, TF state bucket).
    *   `user-install.sh` (Phase 1): User foundations. Deploys VPC, Cluster, and a centralized *Artifact Registry* hub in the user's project.
    *   `user-create-workstation.sh` (Phase 2): Generates atomic workstation instances.
2.  **Decoupled CI/CD:** CI/CD logic is removed entirely from the core terraform. Image authors maintain their own repos and push built images to the Artifact Registry hub provisioned in Phase 1.
3.  **Self-Describing Artifacts via Docker Labels:** We avoid centralized Terraform templates. Image authors bake required configuration overrides directly into their Docker images using labels (e.g., `LABEL com.google.cloud.workstations.port="6901"`).
4.  **Dynamic Workstation Provisioning:** `user-create-workstation.sh` runs `gcloud artifacts docker images describe [IMAGE] --format="json"`, extracts the labels, and generates a dynamic `terraform.tfvars` file for a generic `workstation-core` terraform module. Each workstation gets its own isolated terraform state directory under `terraform/active-workstations/[NAME]/`.
