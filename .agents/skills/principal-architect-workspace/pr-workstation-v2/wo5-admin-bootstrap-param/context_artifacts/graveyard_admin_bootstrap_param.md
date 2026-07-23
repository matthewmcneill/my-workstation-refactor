# Graveyard & Troubleshooting - Admin Bootstrap Parameterisation

## Execution Notes & Observations
- Combined sub-shell execution (`terraform init -backend=false && terraform fmt -check && terraform validate`) experienced an OS process kill (exit code 137) when run chained. Running each command sequentially confirmed clean execution:
  - `terraform init -backend=false` -> Exit Code 0
  - `terraform fmt -check` -> Exit Code 0
  - `terraform validate` -> Exit Code 0
