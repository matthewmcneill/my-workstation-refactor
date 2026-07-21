# Architecture & Design: Multi-Workstation Decoupled Model

## Context and Motivations
The legacy architecture of this repository tightly coupled three distinct lifecycles into a single monolithic Terraform execution:
1.  **Foundational Infrastructure:** VPCs, Subnets, NAT Gateways, and Workstation Clusters.
2.  **Image CI/CD:** Cloud Build v2 connections to GitHub, triggers, and scheduler jobs to compile Docker images.
3.  **Workstation Provisioning:** The actual Workstation Config and Instance.

This coupling caused several critical issues:
*   **Compliance Violations:** Forcing users to supply GitHub PATs during infrastructure deployment violates Argolis security policies regarding short-lived tokens.
*   **Inflexibility:** Users could not easily deploy *multiple* distinct workstations (e.g., one for Python, one for KasmVNC) in the same project without conflicting Terraform state.
*   **Overhead:** Image creation was forced into the infrastructure provisioning path, rather than being handled asynchronously by standard CI/CD practices out-of-band.

## Architectural Decisions

We have decided to fundamentally decouple the Workstation architecture into three distinct operational phases, managed by three separate scripts. 

Furthermore, we are decentralizing image authoring: the responsibility of providing custom Workstation Configurations (Terraform variables) shifts to the image authors, allowing them to ship necessary customizations (e.g., port redirections for KasmVNC) alongside their custom images.

### Decision 1: The Three-Script Lifecycle

The lifecycle is now broken down into the following explicit scripts:

1.  **`admin-install.sh` (The Bootstrap)**
    *   **Scope:** Admin-level GCP Project setup.
    *   **Action:** Enables core APIs, configures baseline IAM permissions (granting the user the necessary roles to deploy infrastructure), and provisions the Terraform state bucket.
    *   **Rule:** This must be the absolute minimum required to bootstrap the environment to avoid requiring users to possess long-lived Org Admin privileges.

2.  **`user-install.sh` (Phase 1: Foundations)**
    *   **Scope:** User-level network and hub provisioning.
    *   **Action:** Executes the `terraform/user-foundations` module.
    *   **Outputs:** 
        *   A dedicated VPC, Subnet, and Cloud NAT.
        *   A Cloud Workstations Cluster.
        *   An **Artifact Registry Repository** dedicated to holding custom workstation images for this specific environment.
    *   **Note:** The CI/CD logic (Cloud Build triggers, GitHub connections) is completely removed. If users wish to use custom images, they must push them (via manual `docker push` or out-of-band CI/CD) into the Artifact Registry created by this script.

3.  **`user-create-workstation.sh` (Phase 2: Atomic Workstations)**
    *   **Scope:** Provisioning individual, atomic Workstation instances.
    *   **Action:** Executes the generic `terraform/workstation-core` module.
    *   **Workflow:**
        1. The script queries the Artifact Registry created in Phase 1 and presents a list of available images.
        2. The user inputs a desired workstation name.
        3. The script generates a dedicated Terraform workspace/folder for that specific workstation.
        4. The script extracts metadata labels from the selected image and generates the configuration.
        5. The script applies the Terraform to create the Workstation Config, the Workstation Instance, and the IAM bindings.
    *   **Benefit:** Users can run this script multiple times to spin up `workstation-python`, `workstation-go`, and `workstation-kasm` side-by-side in the same cluster.

### Decision 2: Self-Describing Artifacts (Docker Metadata)

Because custom images often require custom Workstation Configurations (for example, a KasmVNC image requires `PORT=6901` to be exposed in the Workstation Config), we cannot maintain a single monolithic Workstation Config template, nor do we want to centrally manage templates in this repository.

*   **The Shift:** Image authors will bake their infrastructure requirements directly into the Docker image itself using standard Docker `LABEL` instructions. The image becomes a self-describing artifact.
*   **The Mechanism:**
    *   In the author's `Dockerfile`, they specify overrides. Example:
        `LABEL com.google.cloud.workstations.port="6901"`
        `LABEL com.google.cloud.workstations.machine_type="e2-standard-8"`
    *   When a user runs `user-create-workstation.sh` and selects an image, the script inspects the remote image metadata (e.g., via `gcloud` or `crane`).
    *   The script reads these labels and dynamically translates them into a `terraform.tfvars` file.
    *   The standard atomic Workstation Terraform module is then executed, injecting the author's required overrides.
*   **The Benefit:** This is incredibly flexible. The configuration can never be lost or decoupled from the image. If an author needs to change the default idle timeout or port, they just update their Dockerfile, build a new tag, and the installer automatically adapts.

## Future State Directory Structure

```text
├── scripts/
│   ├── admin-install.sh           # Admin Bootstrap
│   ├── user-install.sh            # Phase 1: Foundations (VPC, Cluster, Registry)
│   └── user-create-workstation.sh # Phase 2: Instantiates atomic workstations
│
├── terraform/
│   ├── admin-bootstrap/           # Admin-level GCP Project setup
│   ├── user-foundations/          # User-level VPC, Cluster, Artifact Registry
│   ├── workstation-core/          # A single, generic module that accepts variables
│   └── active-workstations/       # Generated at runtime per workstation
│       ├── workstation-foo/       # Contains state for workstation 'foo'
│       └── workstation-bar/       # Contains state for workstation 'bar'
```

## Implementation Plan

To safely migrate from the legacy coupled architecture to the new decoupled multi-workstation architecture, we will execute the following phased implementation plan.

### Phase 1: Structural Reorganization
The objective of this phase is to split the monolithic `user-workspace` terraform into the two foundational modules without breaking existing functionality.

*   **Step 1.1: Create User Foundations Module**
    *   Create a new directory: `terraform/user-foundations`.
    *   Migrate `vpc.tf`, `cluster.tf`, and `image-builder.tf` (renamed to `artifact-registry.tf`) from `user-workspace` into `user-foundations`.
    *   **CRITICAL:** Remove all Cloud Build v2 connections, triggers, and scheduler jobs from the `artifact-registry.tf` file. The output of this module should be just the registry repository.
*   **Step 1.2: Create Workstation Core Module**
    *   Rename the `terraform/user-workspace` directory to `terraform/workstation-core`.
    *   This module should now only contain `workstation-config.tf`, `workstation.tf`, and `iam.tf`.
    *   Update `variables.tf` to remove all GitHub and CI/CD related variables. Ensure the module accepts generic configuration overrides (e.g., `port`, `machine_type`, `idle_timeout`).

### Phase 2: The Scripting Layer
The objective of this phase is to update the bash scripts to orchestrate the new two-phase terraform structure and implement the Docker Label configuration discovery.

*   **Step 2.1: Update `user-install.sh`**
    *   Refactor the script to only execute the `terraform/user-foundations` module.
    *   Remove all interactive prompts regarding GitHub integrations and image selection. This script's sole purpose is to establish the hub.
*   **Step 2.2: Create `user-create-workstation.sh`**
    *   Create a net-new script that handles Phase 2.
    *   **Image Discovery:** Implement `gcloud artifacts docker images list` to query the localized Artifact Registry provisioned in Phase 1 and present a menu.
    *   **Metadata Extraction:** Implement `gcloud artifacts docker images describe [IMAGE] --format="json"` to extract the `com.google.cloud.workstations.*` labels from the selected image.
    *   **Dynamic Workspaces:** Write logic to create a new directory (e.g., `terraform/active-workstations/[NAME]`), copy or symlink the `workstation-core` module into it, and generate a `terraform.tfvars` file populated with the extracted label overrides.
    *   Execute `terraform apply` within that dynamic workspace.

### Phase 3: The Image Authoring Standard
The objective of this phase is to document the contract for external image authors.

*   **Step 3.1: Authoring Guide**
    *   Create `docs/image-authoring-guide.md`.
    *   Document the required Docker `LABEL` taxonomy (e.g., `com.google.cloud.workstations.port`) that authors must use to self-describe their configurations.
    *   Provide examples of out-of-band CI/CD pipelines (GitHub Actions, Cloud Build standalone) that push to the admin-provisioned Artifact Registry.

### Phase 4: Migration of the CE Workstation Image
The objective of this phase is to migrate the existing "my-workstation" image logic out of this repository and into a dedicated authoring repository.

*   **Step 4.1: Extract the Image Source**
    *   Extract the `image/` directory (containing the `Dockerfile` and `cloudbuild.yaml`) from this repository.
*   **Step 4.2: Create the Authoring Repository**
    *   Initialize a new repository (e.g., `cloud-gtm/ce-workstation-image`).
    *   Commit the extracted `Dockerfile` and `cloudbuild.yaml` into this new repository.
*   **Step 4.3: Implement Self-Describing Labels**
    *   Update the `Dockerfile` in the new repository to include standard workstation labels, ensuring it self-describes any specific requirements (though the standard CE image may not require overrides).
*   **Step 4.4: Establish Standalone CI/CD**
    *   Configure a standalone CI/CD pipeline (e.g., using Cloud Build triggers directly on the new repo, or GitHub Actions) that builds the image and pushes it. 
    *   *Note:* For CE users, the push target will be the central Artifact Registry provisioned in their individual GCP project during Phase 1.

## Managing Multiple Workstations

The transition to atomic workstations allows a single user to manage multiple, disparate environments (e.g., one workstation for Data Science, another for Web Development) within the same GCP project and Workstation Cluster.

### How it works under the hood:

1.  **State Isolation:** When `user-create-workstation.sh` runs, it asks for a workstation name (e.g., `data-sci-ws`). It creates a discrete directory: `terraform/active-workstations/data-sci-ws/`. 
2.  **Module Instantiation:** The script generates a `main.tf` inside that directory that simply calls the generic `../../workstation-core` module.
3.  **Variable Injection:** The script generates a `terraform.tfvars` file specifically for `data-sci-ws`, injecting the image URL and the overrides extracted from that specific image's Docker labels.
4.  **Independent Terraform Runs:** Because `data-sci-ws` has its own directory, it has its own isolated Terraform state (configured to use a specific prefix in the GCS backend, e.g., `prefix = "workstations/data-sci-ws"`).
5.  **The Result:** The user can run `terraform apply` or `terraform destroy` inside `terraform/active-workstations/data-sci-ws/` without impacting any other workstation they have provisioned.

### User Experience:
To the user, the experience is simple:
*   Run `./scripts/user-create-workstation.sh` -> Name it "python-dev" -> Select the Python image.
*   Run `./scripts/user-create-workstation.sh` -> Name it "kasm-desktop" -> Select the Kasm image.
*   Both workstations now exist side-by-side in the Google Cloud Console, running different images with different underlying configurations.
