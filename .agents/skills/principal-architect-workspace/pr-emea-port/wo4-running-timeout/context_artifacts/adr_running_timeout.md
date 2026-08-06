# ADR: Workstation Max Running Timeout Configuration

## Context
Cloud workstations can accumulate costs if left running indefinitely by users. While an `idle_timeout` auto-stops inactive workstations, active workstations or background tasks that never trigger idle condition could run continuously.

## Decision
1. Added a `running_timeout` variable (default `43200` seconds / 12 hours) to `terraform/workstation/variables.tf`.
2. Updated `terraform/workstation/workstation.tf` to set `running_timeout = "${var.running_timeout}s"` on the `google_workstations_workstation_config.default` resource.
3. Updated `scripts/user-create-workstation.sh` to extract `com.google.cloud.workstations.running_timeout` Docker label if present on custom images, falling back to 43200 seconds, and passing `running_timeout` to the generated workstation module configuration.
4. Added `running_timeout = 43200` to `terraform/workstation/terraform.tfvars.example`.
