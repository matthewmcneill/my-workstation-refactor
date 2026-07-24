# Custom Image Authoring Guide

This guide explains how to build, package, and publish custom container images for Cloud Workstations.

---

## Overview

Image authoring (Phase 4) is completely disjoint from foundation and workstation provisioning. Custom images are built out-of-band via GitHub Actions or Cloud Build and pushed to the project's central Artifact Registry repository (`workstation-images`).

When creating a workstation instance via `user-create-workstation.sh`, the script discovers all available images in `workstation-images`, extracts embedded Docker `LABEL` metadata, and automatically configures the workstation instance with the requested hardware and runtime parameters.

---

## Canonical Package Structure

Custom image definitions should be self-contained in a dedicated folder structure under `custom-images/<name>/` (or top-level `image/` for repository default images):

```
custom-images/<image-name>/
├── image/
│   ├── Dockerfile            # Container image definition
│   └── scripts/             # Startup scripts / entrypoint extensions
└── terraform/ (optional)    # Optional out-of-band trigger IAC (e.g. Cloud Build triggers)
```

---

## Docker `LABEL` Metadata Taxonomy

To allow workstation provisioning scripts (`user-create-workstation.sh`) to automatically configure hardware resources for a custom image without requiring manual input from the user, image authors MUST annotate their `Dockerfile` using the standard `LABEL` taxonomy:

| Label Key | Description | Default Fallback | Example Value |
| --- | --- | --- | --- |
| `com.google.cloud.workstations.port` | Container port for web preview/IDE access | `80` | `80` (Code OSS), `8888` (Jupyter) |
| `com.google.cloud.workstations.machine_type` | Compute Engine machine type required | `e2-standard-4` | `e2-standard-8`, `n2-standard-4` |
| `com.google.cloud.workstations.idle_timeout` | Idle auto-shutdown timeout (in seconds) | `21600` (6h) | `7200` (2h), `21600` (6h) |
| `com.google.cloud.workstations.disk_size` | Persistent disk size required (in GB) | `100` | `100`, `200` |

### Example Dockerfile Annotations

```dockerfile
FROM us-central1-docker.pkg.dev/cloud-workstations-images/predefined/code-oss:latest

# Annotate hardware and runtime requirements
LABEL com.google.cloud.workstations.port="80"
LABEL com.google.cloud.workstations.machine_type="e2-standard-4"
LABEL com.google.cloud.workstations.idle_timeout="21600"
LABEL com.google.cloud.workstations.disk_size="100"

# Custom package installations
RUN apt-get update && apt-get install -y jq yq curl git
```

---

## Reference Implementation

The default CE workstation image in [`custom-images/ce-workstation/image/Dockerfile`](../../custom-images/ce-workstation/image/Dockerfile) serves as a production-grade working example. It demonstrates:
- Extending the Google base image (`code-oss:latest`).
- Pre-installing developer tools (`gcloud`, `terraform`, `packer`, `k9s`, `glab`, `gh`, `aws`, `az`, `pulumi`, `uv`, `bun`, `ollama`).
- Copying custom startup scripts into `/etc/workstation-startup.d/`.

---

## Out-of-Band CI/CD Examples

Custom images can be built and pushed to Artifact Registry using any CI/CD platform.

### Option A: GitHub Actions Workflow (`.github/workflows/build-image.yml`)

```yaml
name: Build Custom Workstation Image

on:
  push:
    branches: [ main ]
    paths:
      - 'custom-images/my-custom-image/**'

jobs:
  build-and-push:
    runs-on: ubuntu-latest
    permissions:
      contents: read
      id-token: write

    steps:
      - name: Checkout Code
        uses: actions/checkout@v4

      - name: Authenticate to GCP
        uses: google-github-actions/auth@v2
        with:
          workload_identity_provider: 'projects/${{ secrets.GCP_PROJECT_NUMBER }}/locations/global/workloadIdentityPools/github-pool/providers/github-provider'
          service_account: '${{ secrets.BUILDER_SA_EMAIL }}'

      - name: Set up Cloud SDK
        uses: google-github-actions/setup-gcloud@v2

      - name: Configure Docker for Artifact Registry
        run: gcloud auth configure-docker europe-west2-docker.pkg.dev --quiet

      - name: Build and Push Image
        run: |
          IMAGE_URI="europe-west2-docker.pkg.dev/${{ secrets.GCP_PROJECT_ID }}/workstation-images/my-custom-image:latest"
          docker build -t "$IMAGE_URI" custom-images/my-custom-image/image/
          docker push "$IMAGE_URI"
```

### Option B: Standalone Cloud Build (`cloudbuild.yaml`)

```yaml
steps:
  - name: 'gcr.io/cloud-builders/docker'
    args:
      - 'build'
      - '-t'
      - 'europe-west2-docker.pkg.dev/$PROJECT_ID/workstation-images/my-custom-image:latest'
      - 'custom-images/my-custom-image/image/'

images:
  - 'europe-west2-docker.pkg.dev/$PROJECT_ID/workstation-images/my-custom-image:latest'
```

Trigger via `gcloud`:
```bash
gcloud builds submit --config=cloudbuild.yaml --project=<PROJECT_ID>
```
