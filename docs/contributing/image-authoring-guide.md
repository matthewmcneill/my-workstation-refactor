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

To allow workstation provisioning scripts (`user-create-workstation.sh`) to automatically configure hardware resources for a custom image without requiring manual input from the user, image authors SHOULD annotate their `Dockerfile` using the standard `LABEL` taxonomy.

> **Note**: These labels provide **recommended defaults** for the workstation creation script. They do not restrict the image to specific machine types or configurations — all values can be overridden at creation time via CLI flags (e.g. `--machine-type`, `--disk-size`). The `port` label is the only one that is image-intrinsic and should always match the container's listening port.

| Label Key | Description | Default Fallback | Example Value |
| --- | --- | --- | --- |
| `com.google.cloud.workstations.port` | Container port for web preview/IDE access | `80` | `80` (Code OSS), `8888` (Jupyter) |
| `com.google.cloud.workstations.machine_type` | Recommended Compute Engine machine type | `e2-standard-4` | `e2-standard-8`, `n2-standard-4` |
| `com.google.cloud.workstations.idle_timeout` | Recommended idle auto-shutdown timeout (in seconds) | `21600` (6h) | `7200` (2h), `21600` (6h) |
| `com.google.cloud.workstations.disk_size` | Recommended persistent disk size (in GB) | `100` | `100`, `200` |
| `com.google.cloud.workstations.running_timeout` | Recommended max continuous running timeout (in seconds) | `43200` (12h) | `21600` (6h), `43200` (12h) |

### Example Dockerfile Annotations

```dockerfile
ARG BASE_IMAGE=europe-west2-docker.pkg.dev/my-project/workstation-images/ce-workstation:latest
FROM ${BASE_IMAGE}

# Annotate hardware and runtime requirements
LABEL com.google.cloud.workstations.port="80"
LABEL com.google.cloud.workstations.machine_type="e2-standard-4"
LABEL com.google.cloud.workstations.idle_timeout="21600"
LABEL com.google.cloud.workstations.disk_size="100"
LABEL com.google.cloud.workstations.running_timeout="43200"

# Custom package installations
RUN apt-get update && apt-get install -y jq yq curl git
```

---

## Layered Images

Layered container images allow specialized tools, plugins, or AI assistant environments (`agy-workstation`, `claude-workstation`) to extend the base developer image (`ce-workstation`) without duplicating base tool installation or environment setup.

### 1. `ARG BASE_IMAGE` Dockerfile Pattern

Derived images MUST use an `ARG BASE_IMAGE` parameter at the top of the `Dockerfile` so the base image can be dynamically overridden during build:

```dockerfile
ARG BASE_IMAGE=europe-west2-docker.pkg.dev/my-project/workstation-images/ce-workstation:latest
FROM ${BASE_IMAGE}

# Add custom binaries, scripts, or plugin configs
```

### 2. Cloud Build Pattern with `_BASE_IMAGE` Substitution

When defining `cloudbuild.yaml` for a layered image, pass `_BASE_IMAGE` as a build argument:

```yaml
steps:
  - name: 'gcr.io/cloud-builders/docker'
    args:
      - 'build'
      - '--build-arg'
      - 'BASE_IMAGE=${_BASE_IMAGE}'
      - '-t'
      - '${_IMAGE_URI}'
      - 'custom-images/agy-workstation/image/'

substitutions:
  _BASE_IMAGE: 'europe-west2-docker.pkg.dev/${PROJECT_ID}/workstation-images/ce-workstation:latest'
  _IMAGE_URI: 'europe-west2-docker.pkg.dev/${PROJECT_ID}/workstation-images/agy-workstation:latest'

images:
  - '${_IMAGE_URI}'
```

### 3. Startup Scripts (`/etc/workstation-startup.d/`)

Custom container initializations are executed via bash scripts in `/etc/workstation-startup.d/`. Scripts are executed in numerical lexicographical order.

**Script Numbering Convention**:
- **`300-301` series**: Reserved for base `ce-workstation` initializations (e.g. `300-vscode-defaults.sh`, `301-zsh-setup.sh`).
- **`302+` series**: Reserved for downstream layered image initializations (e.g. `302-copy-plugins.sh`, `303-claude-config.sh`) to ensure base defaults exist before layer execution.

### 4. Batteries-Included Plugin Structure

The `agy-workstation` image bundles pre-baked Antigravity capabilities via a `batteries-included` plugin:
- **Location**: Pre-packaged under `/etc/antigravity/plugins/batteries-included/`.
- **Contents**:
  - `mcp_servers/`: MCP configuration definitions.
  - `agents/`: Custom agent roles (e.g. `code-reviewer`, `fullstack-architect`).
  - `rules/`: Project rules and guidelines.
  - `skills/`: Custom skills definitions.
- **Boot Sync**: On workstation startup, a 302-series script automatically syncs these resources into `$HOME/.gemini/` if they do not already exist, preserving user customizations while ensuring baseline tooling availability.

---

## Reference Implementation

The default CE workstation image in [`custom-images/ce-workstation/image/Dockerfile`](../../custom-images/ce-workstation/image/Dockerfile) and layered images (`custom-images/agy-workstation/image/Dockerfile`) serve as production-grade examples. They demonstrate:
- Extending base images using `ARG BASE_IMAGE`.
- Pre-installing developer tools (`gcloud`, `terraform`, `packer`, `k9s`, `glab`, `gh`, `helm`, `ffmpeg`, `maven`).
- Copying ordered custom startup scripts into `/etc/workstation-startup.d/`.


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
