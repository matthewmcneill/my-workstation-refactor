# Graveyard: Dead Ends and Validation Traces

## Issues Encountered
1. **Grep search match in `.example` file**: Initial grep check for removed variables hit `github_repository` in `terraform.tfvars.example`. Fixed by updating `terraform.tfvars.example` to remove the obsolete variable reference.
2. **`terraform` CLI missing in local environment**: Attempting to execute `terraform init -backend=false && terraform validate` failed due to missing `terraform` binary in PATH (only `gcloud` SDK binaries were found). Syntax was verified manually by checking HCL block structures and variable usage across all `.tf` files.
