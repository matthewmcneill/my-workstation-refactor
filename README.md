# My Workstation - built for CE by CE :)

This Terraform configuration provisions a complete, Argolis compliant, Cloud Workstation environment with all the tools you'd typically need in CE in the base image. It includes:

-   A weekly Cloud Scheduler driven Cloud Build job to build a custom Cloud Workstation Docker image based on the latest code-oss and push it to an Artifact Registry repository.  It installs a wide range of [useful tools](image/Dockerfile) - **contributions welcome**!
-   All the terraform to deploy a fresh Cloud Workstation with a dedicated VPC and NAT Gateway, a persistent disk to store data and with a timeout to save costs.

Note that it does not today provide any machinery for userspace configuration management, that is out of scope.

There are a couple of manual steps required to get started:

-   Make sure to create a `gcs.tfbackend` and `terraform.tfvars` for your own environment - the examples are for mine.
-   The terraform is structured to use a service account impersonation, you'll need permissions to impersonate the service account specified in `gcs.tfbackend`. **NOTE** This service account should have 'Owner' permissions on the target project for the workstation in order to deploy.
-   [Connect your GitHub repository to Google Cloud Build](https://docs.cloud.google.com/build/docs/automating-builds/github/connect-repo-github?generation=2nd-gen) in the Google Cloud Console. This is a one-time setup that cannot be automated with Terraform. (**NOTE:** it must be in the same region as the Cloud Build Trigger).  If you don't do this you will see a vague "Error creating Trigger: googleapi: Error 400: Request contains an invalid argument." when the terraform attempts to create the Cloud Build Trigger.

## Deploying in Argolis Environments

- Argolis compliance prohibits collaborators from holding `roles/owner`.
- Because this Terraform provisions Service Accounts and assigns them IAM roles (like `roles/artifactregistry.reader`), the applying identity must have `setIamPolicy` permissions.
- Therefore, the user or the CI/CD pipeline Service Account executing `terraform apply` MUST be granted `roles/resourcemanager.projectIamAdmin`.

## Usage

1.  Navigate to the `workstation` directory:
    ```sh
    cd workstation
    ```

2.  Initialize Terraform:
    ```sh
    terraform init -backend-config="gcs.tfbackend"
    ```

3.  Create a `terraform.tfvars` file and provide values for the required variables. 

4.  Apply the Terraform configuration:
    ```sh
    terraform apply -var-file="terraform.tfvars"
    ```

**Important Note:** After initial deployment, be sure to manually trigger the Cloud Build to build the image, otherwise the workstation won't have an image to start.

## Resources

This configuration will create the following resources:

### Image Builder
-   **Artifact Registry Repository:** A Docker repository to store the built images.
-   **Cloud Build Trigger:** A trigger that starts a build when changes are pushed to the repository.
-   **Cloud Scheduler Job:** A cron job that runs the Cloud Build trigger weekly.
-   **Service Accounts and IAM Bindings:** Necessary permissions for the services to interact with each other.

### Cloud Workstation
-   **VPC, Subnet, Router, and NAT Gateway:** A dedicated network for the Cloud Workstation.
-   **Cloud Workstation Cluster:** The cluster to host the workstation.
-   **Cloud Workstation Config:** The configuration for the workstation instance.
-   **Cloud Workstation:** The actual workstation instance.
-   **IAM Binding:** Grants the specified user access to the Cloud Workstation.
-   **Service Account User IAM Binding:** Grants `workstation_user` the `roles/iam.serviceAccountUser` on the workstation's service account.

## Inputs

| Name | Description | Type | Default | Required |
|------|-------------|------|---------|:--------:|
| tf_sa | Service Account for Terraform - you must have Service Account Token Creator IAM role for your own account. | `string` | | yes |
| tf_project | GCP project where Terraform state is stored | `string` | | yes |
| project_id | The Google Cloud project ID. | `string` | | yes |
| workstation_user | The organisation user that will be granted access to the workstation. | `string` | | yes |
| region | The Google Cloud region to deploy resources in. | `string` | `"europe-west2"` | no |
| scheduler_region | The Google Cloud region to run Cloud Scheduler from. | `string` | `"europe-west2"` | no |
| artifact_registry_name | The name of the Artifact Registry repository. | `string` | `"my-workstation-image"` | no |
| github_repository | The URI of the linked GitHub repository in Google Cloud Build. | `string` | | yes |
| machine_type | The machine type for the Cloud Workstation. | `string` | `"e2-standard-4"` | no |
| idle_timeout | The idle timeout in seconds after which the workstation will automatically stop. | `number` | `21600` | no |
| workstation_disk_size | The size of the persistent disk attached to the workstation. | `number` | `200` | no |
