---
title: Work Order 4 - Max Running Timeout
distilled_at: 2026-08-06T11:36:50+01:00
original_plan_id: emea-port-wo4
artifacts:
  - context_artifacts/adr_running_timeout.md
  - context_artifacts/graveyard_running_timeout.md
---

# Executive Summary
Successfully added `running_timeout` variable and Terraform configuration to `terraform/workstation/` and updated `scripts/user-create-workstation.sh` to extract image metadata label and propagate the timeout to Terraform, preventing runaway cloud workstation costs.

# Next Steps
Proceed to Work Order 5 or final stack review under parent project `emea-port`.

# Deep Context Menu

> [!WARNING]
> Do NOT read the detailed artifacts below unless your current task explicitly requires the deep context. If needed, use your read tool on `context_artifacts/[filename]`.

- `context_artifacts/adr_running_timeout.md` - Architecture decision record for max running timeout integration.
- `context_artifacts/graveyard_running_timeout.md` - Resolved diagnostics during terraform validation.
