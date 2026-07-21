# Architecture Decision Record: Workstation Metadata Labels

## Context
Cloud Workstations requires certain Docker labels to self-describe the expected port and machine type. This allows the dynamic installer and Workstation configuration to seamlessly parse these requirements rather than requiring hardcoded assumptions in the Terraform configs.

## Decision
We added the following labels to the `ce-workstation` canonical image:
- `com.google.cloud.workstations.port="80"` (The standard HTTP port for basic configurations, satisfying the need for an explicitly defined default port)
- `com.google.cloud.workstations.machine_type="e2-standard-4"` (A reasonable and cost-effective default machine type for CE workstations)

## Consequences
- The dynamic infrastructure provisioning can extract these labels and configure the `google_workstations_workstation_config` resource automatically.
- Future developers creating new images can refer to this `Dockerfile` as the canonical example for how to inject Workstation metadata.
