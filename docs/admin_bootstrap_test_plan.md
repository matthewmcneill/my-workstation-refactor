# End-to-End Test & Verification Plan: Admin Bootstrap & User Workspace Separation

This plan outlines the steps required to validate the refactored Infrastructure-as-Code for `my-workstation`. We will simulate the Argolis separation of duties by deploying the "Admin Bootstrap" phase as a highly privileged administrator, and the "User Workspace" phase as a normal collaborator with least privilege.

## Prerequisites

1.  **Two distinct GCP identities:**
    *   **Admin User:** (e.g., `admin@<username>.altostrat.com` or your FTE account). Requires project-wide `roles/owner` or equivalent network/security admin roles.
    *   **Normal User:** (e.g., a collaborator `@gcp.altostrat.com` or test account). Requires **only** `roles/workstations.admin` and `roles/iam.serviceAccountUser` within the target project.
2.  **A test GCP Project** provisioned in Argolis (e.g., a new project in your SMO).
3.  **Local Environment:** Ensure `gcloud`, `terraform`, and `git` are installed and authenticated.

---

## Phase 1: Admin Bootstrap Provisioning (Run by Admin User)

**Objective:** Verify that the admin can successfully pre-pave the network, security, and cluster infrastructure.

1.  **Authenticate as Admin:**
    ```bash
    gcloud auth login <admin-user-email>
    gcloud auth application-default login
    gcloud config set project <your-test-project-id>
    ```
2.  **Initialize and Plan:**
    ```bash
    cd terraform/admin-bootstrap
    terraform init
    
    # Create a terraform.tfvars file with necessary variables (project_id, region, etc.)
    cp ../../workstation/terraform.tfvars.example terraform.tfvars
    # Update tfvars with your test project details
    
    terraform plan -out=tfplan
    ```
3.  **Apply Infrastructure:**
    ```bash
    terraform apply tfplan
    ```
4.  **Verification Checkpoints (Admin):**
    *   [ ] Go to the GCP Console -> VPC Network. Verify `workstation-vpc` and `workstation-subnet` are created.
    *   [ ] Go to Cloud NAT. Verify the NAT gateway is active.
    *   [ ] Go to Artifact Registry. Verify the `my-workstation-image` repo exists.
    *   [ ] Go to IAM & Admin -> Service Accounts. Verify the `my-workstation-sa` and builder SAs exist.
    *   [ ] Go to Cloud Workstations -> Cluster. Verify `my-workstation-cluster` is provisioned and ready (this can take up to 20 minutes).
    *   [ ] **CRITICAL:** Ensure the `outputs.tf` successfully prints the `workstation_cluster_id`, `workstation_sa_email`, and `vpc_id`/`subnet_id`.

---

## Phase 2: Role Assignment (Run by Admin User)

**Objective:** Grant the "Normal User" the exact least-privilege roles required to spawn a workstation.

1.  **Grant Project-Level Roles:**
    *   Assign `roles/workstations.admin` (or `roles/workstations.configAdmin` if you prefer to restrict cluster creation) to the Normal User at the project level.
2.  **Grant Service Account Impersonation:**
    *   Assign `roles/iam.serviceAccountUser` to the Normal User on the newly created `my-workstation-sa` service account.

---

## Phase 3: User Workspace Provisioning (Run by Normal User)

**Objective:** Verify that the normal user can provision their own workstation instance *without* triggering permission denied errors for missing org-level or VPC-level permissions.

1.  **Authenticate as Normal User:**
    ```bash
    gcloud auth login <normal-user-email>
    gcloud auth application-default login
    ```
2.  **Initialize and Plan:**
    ```bash
    cd ../user-workspace
    terraform init
    
    # Create terraform.tfvars populated with the outputs from Phase 1
    # Example variables: workstation_cluster_id, workstation_sa_email, project_id
    
    terraform plan -out=tfplan
    ```
    *If the user encounters `403 Permission Denied` here on resources like VPCs or Service Accounts, the boundary box in our Terraform refactor was breached, and we must fix the IaC.*
3.  **Apply Infrastructure:**
    ```bash
    terraform apply tfplan
    ```
4.  **Verification Checkpoints (Normal User):**
    *   [ ] Go to GCP Console -> Cloud Workstations.
    *   [ ] Verify the Workstation Configuration (`my-workstation-config`) was created successfully inside the admin's cluster.
    *   [ ] Verify the Workstation Instance (`my-workstation`) is created and assigned to the Normal User.
    *   [ ] Start the workstation instance and successfully launch into the IDE/Desktop via the browser.

---

## Phase 4: Teardown & Cleanup

1.  **User Workspace Teardown (Run by Normal User):**
    ```bash
    cd terraform/user-workspace
    terraform destroy -auto-approve
    ```
2.  **Admin Bootstrap Teardown (Run by Admin User):**
    ```bash
    gcloud auth login <admin-user-email>
    cd ../admin-bootstrap
    terraform destroy -auto-approve
    ```
3.  Verify all resources, including the VPC and Cluster, are cleanly deleted from the GCP project.
