# CE Workstation Canonical Image

This folder serves as the canonical template for authoring custom Google Cloud Workstations images according to the decoupled architecture. It provides a standard pattern for building, testing, and deploying custom container images that can be used in your Workstation Configurations.

## Architecture

This template is broken down into two main components:

- `image/`: Contains the actual image definition (`Dockerfile`) and the build configuration (`cloudbuild.yaml`). This is where you customize the software and tools installed in your workstation image.
- `terraform/`: Contains the CI/CD pipeline infrastructure. This Terraform code provisions a Cloud Build Trigger that automatically builds your image and pushes it to an Artifact Registry repository upon changes.

## Workstation Configuration Requirements

You can specify Workstation Configuration requirements natively within the image itself using Docker `LABEL`s in your `Dockerfile`. This allows the container image to declare its own runtime requirements.

For example, to configure the default port that the workstation should expose, you can use:

```dockerfile
LABEL com.google.cloud.workstations.port="8080"
```

## Deployment Instructions

To set up an automated build pipeline that will build and push this custom image to your personal Artifact Registry, follow these steps to deploy the infrastructure in the `terraform/` folder:

1. **Navigate to the terraform directory:**
   ```bash
   cd terraform/
   ```

2. **Initialize Terraform:**
   Initialize the directory, which downloads the necessary providers.
   ```bash
   terraform init
   ```

3. **Configure Variables:**
   Create a `terraform.tfvars` file or supply the required variables via command-line arguments (such as project ID, region, and repository details).

4. **Review the Plan:**
   Review the resources that will be created.
   ```bash
   terraform plan
   ```

5. **Apply the Configuration:**
   Deploy the resources to your Google Cloud project.
   ```bash
   terraform apply
   ```

Once deployed, the Cloud Build trigger will automatically build your image using the `cloudbuild.yaml` and push it to your Artifact Registry whenever changes are detected.
