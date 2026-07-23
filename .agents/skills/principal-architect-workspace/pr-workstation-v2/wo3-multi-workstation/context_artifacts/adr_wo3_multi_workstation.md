# Architecture Decision Record: Work Order 3 - Multi-Workstation Pattern

## Context
We needed a way to dynamically deploy Cloud Workstations per user based on a generic module (created in WO2). The setup had to allow dynamic discovery of Docker images from an Artifact Registry and extract runtime configurations (e.g., ports, machine types, idle timeout) via Docker labels. It also required creating isolated Terraform state per workstation.

## Decision
1. **Dynamic Image Discovery**: We used `gcloud artifacts docker images list` to dynamically append custom images from the user's registry to a static predefined menu. This ensures the CLI script remains decoupled from the specific images built.
2. **Configuration by Label Extraction**: Rather than hardcoding config values, we parsed the `com.google.cloud.workstations.*` Docker labels using `gcloud artifacts docker images describe --format="json"`. We utilized a robust Python script to handle the JSON parsing in bash.
3. **Isolated Terraform State**: We implemented a per-workstation state structure. The script generates a `terraform/active-workstations/<name>` directory, complete with `backend.tf`, linking to a dedicated GCS state bucket (`<project_id>-ws-<name>-tfstate`). This isolates blast radiuses between workstation deployments and prevents state lock contention.
4. **.gitignore exclusion**: By explicitly ignoring `*/` in `terraform/active-workstations/.gitignore`, we prevent users from mistakenly committing transient state configurations and unencrypted variables into source control.

## Consequences
- Scripts are modular and rely heavily on convention.
- New images simply need the correct Docker labels to automatically configure the right workstation specs.
- Users can safely create and destroy identical independent workstation environments without conflict.
