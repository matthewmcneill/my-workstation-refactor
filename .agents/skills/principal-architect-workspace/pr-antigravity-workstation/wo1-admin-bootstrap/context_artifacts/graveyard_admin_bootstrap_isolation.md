# Graveyard: Admin Bootstrap Isolation

## Failed Attempts and Lessons
- **Provider Initialization**: `terraform validate` failed initially because the providers were not installed. Running `terraform init && terraform validate` failed because the backend configuration requested interactive input for a GCS bucket. 
- **Resolution**: Use `terraform init -backend=false && terraform validate` to properly initialize the plugins and validate the local syntax without needing to authenticate to the remote backend or pass in GCS bucket details.
