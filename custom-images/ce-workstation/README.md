# CE Workstation — Custom Image

## What This Image Contains
This image extends `code-oss:latest`, the Google Cloud Workstation IDE base.

Major tool categories installed:
- **Cloud CLIs**: gcloud (inherited), az, aws, pulumi
- **IaC**: terraform, packer, kustomize
- **Dev Tools**: gh, glab, uv, bun, ollama, shellcheck, direnv, jq, yq
- **AI**: gemini-cli, agy CLI
- **Monitoring**: k9s, btop, htop
- **Shell**: zsh

VS Code extensions are installed at startup via `120-install-extensions.sh`.

## Docker Label Configuration
The following LABEL values control workstation settings. See the taxonomy docs in [image-authoring-guide.md](../../docs/contributing/image-authoring-guide.md) for details.
- `com.google.cloud.workstations.port`
- `com.google.cloud.workstations.machine_type`
- `com.google.cloud.workstations.idle_timeout`
- `com.google.cloud.workstations.disk_size`

## Quick Start — Build & Install
To build the image and optionally set up CI/CD:
```bash
./custom-images/ce-workstation/install.sh
```
- Use the `--skip-cicd` flag for image-only build.
- Use `--help` for full options.

## Manual Build
To perform a manual build:
```bash
gcloud builds submit . \
  --config=custom-images/ce-workstation/image/cloudbuild.yaml \
  --substitutions=_IMAGE_NAME=<REGION>-docker.pkg.dev/<PROJECT_ID>/workstation-images/ce-workstation \
  --service-account=projects/<PROJECT_ID>/serviceAccounts/my-workstation-cloudbuild-sa@<PROJECT_ID>.iam.gserviceaccount.com \
  --project=<PROJECT_ID> \
  --region=<REGION>
```

## Prerequisites
- Phase 1 (admin-bootstrap) must be completed.
- Phase 2 (user-foundation) must be completed.
- GitHub PAT must be added to Secret Manager.
