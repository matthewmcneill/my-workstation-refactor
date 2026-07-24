# End-to-End Test & Verification Plan: 4-Phase Architecture

This plan outlines the steps required to validate the refactored Infrastructure-as-Code for `my-workstation-v2`. We simulate the Argolis separation of duties by executing **Phase 1 (Admin Bootstrap)** as a privileged administrator, and **Phases 2 & 3 (User Foundation and Workstation Provisioning)** as a normal collaborator with tenant permissions.

---

## Prerequisites

1. **Two distinct GCP identities (or single user acting in both personas for testing):**
   * **Admin Persona:** Requires project-wide permissions to enable APIs and assign project-level IAM roles.
   * **Tenant User Persona:** Valid Argolis user (e.g. `@gcp.altostrat.com` or `@googlecloud.corp-partner.google.com`). Granted 10 fine-grained roles by Phase 1.
2. **Target GCP Project** provisioned in Argolis (e.g. `<user>-workstations`).
3. **Local Tooling:** Ensure `gcloud`, `terraform`, and `bash` are installed.

---

## Phase 1: Admin Bootstrap Provisioning (Run by Admin Persona)

**Objective:** Verify that the admin script enables required APIs, creates the state bucket, grants the 9 tenant IAM roles, creates the runtime service account, and initializes the GitHub PAT secret.

1. **Authenticate as Admin:**
   ```bash
   gcloud auth login <admin-user-email>
   gcloud auth application-default login
   ```
2. **Execute Admin Bootstrap Script:**
   ```bash
   ./scripts/admin-install.sh
   ```
   *The script will prompt for project_id, region (default `europe-west2`), and tenant workstation user email.*
3. **Add GitHub PAT to Secret Manager:**
   ```bash
   printf "<YOUR_FINE_GRAINED_PAT>" | gcloud secrets versions add github-pat-secret --data-file=- --project="<PROJECT_ID>"
   ```
4. **Verification Checkpoints (Admin):**
   * [ ] Verify Cloud Storage bucket `gs://<PROJECT_ID>-tfstate` exists.
   * [ ] Go to GCP Console -> Secret Manager. Verify `github-pat-secret` exists and contains a version.
   * [ ] Go to IAM & Admin -> IAM. Verify the tenant user has been granted all 10 roles (`roles/workstations.admin`, `roles/artifactregistry.admin`, `roles/compute.networkAdmin`, `roles/cloudbuild.connectionAdmin`, `roles/cloudbuild.builds.editor`, `roles/cloudscheduler.admin`, `roles/secretmanager.admin`, `roles/iam.serviceAccountAdmin`, `roles/iam.serviceAccountUser`, `roles/aiplatform.user`).
   * [ ] Go to IAM & Admin -> Service Accounts. Verify `my-workstation-sa`, `my-workstation-cloudbuild-sa`, and `my-workstation-scheduler-sa` exist.

---

## Phase 2: User Foundation Provisioning (Run by Tenant User Persona)

**Objective:** Verify that the tenant user can provision the foundational network, workstation cluster, and Artifact Registry repository without requiring administrative privileges.

1. **Authenticate as Tenant User:**
   ```bash
   gcloud auth login <tenant-user-email>
   gcloud auth application-default login
   ```
2. **Execute User Foundation Script:**
   ```bash
   ./scripts/user-foundation-install.sh
   ```
   *The script will detect parameters from Phase 1, create state bucket `gs://<PROJECT_ID>-foundation-tfstate`, and run terraform apply.*
3. **Verification Checkpoints (Tenant User Foundation):**
   * [ ] Go to GCP Console -> VPC Network. Verify `workstation-vpc` and `workstation-subnet` are active.
   * [ ] Go to Cloud NAT. Verify the NAT gateway is running.
   * [ ] Go to Artifact Registry. Verify repository `workstation-images` exists.
   * [ ] Go to Cloud Workstations -> Clusters. Verify cluster `workstation-cluster` is provisioned and READY (cluster creation may take ~15-20 mins on first run).

---

## Phase 3: Workstation Instance Provisioning (Run by Tenant User Persona)

**Objective:** Verify that the tenant user can dynamically discover foundation infrastructure and spin up an isolated workstation instance.

1. **Execute Workstation Creation Script:**
   ```bash
   ./scripts/user-create-workstation.sh
   ```
2. **Interactive Prompts & Discovery:**
   * Enter workstation name (e.g. `dev-ws1`).
   * Confirm project ID and region.
   * Select a container image from the discovery menu (predefined Code OSS / IDEs, or custom images discovered from `workstation-images`).
   * Verify Docker `LABEL` metadata extraction populates machine type, port, idle timeout, and disk size automatically.
3. **Verification Checkpoints (Workstation Instance):**
   * [ ] Verify local directory `terraform/active-workstations/dev-ws1/` was created with `main.tf`, `provider.tf`, `backend.tf`, `variables.tf`, and `terraform.tfvars`.
   * [ ] Verify Cloud Storage state bucket `gs://<PROJECT_ID>-ws-dev-ws1-tfstate` was created.
   * [ ] Go to GCP Console -> Cloud Workstations -> Workstations. Verify instance `dev-ws1` is READY.
   * [ ] Click "Start" and launch the browser IDE interface to confirm end-to-end functionality.

---

## Phase 4: Teardown & Cleanup

**Objective:** Verify clean, non-destructive, phased teardown.

1. **Destroy Specific Workstation Instance:**
   ```bash
   ./scripts/user-destroy-workstation.sh dev-ws1
   ```
2. **Option A: Phased Manual Teardown:**
   ```bash
   ./scripts/user-foundation-uninstall.sh
   ./scripts/admin-uninstall.sh
   ```
3. **Option B: Automated Complete Teardown:**
   ```bash
   ./scripts/nuke-all.sh
   ```
4. **Verification Checkpoints (Cleanup):**
   * [ ] Verify workstation instance `dev-ws1` is deleted.
   * [ ] Verify foundation resources (VPC, Cluster, Registry) are removed.
   * [ ] Verify project IAM bindings and service accounts are removed.
