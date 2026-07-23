# State Configuration: User Foundation

## Current Components
- `network.tf`: Defines `workstation_vpc`, `workstation_subnet`, `workstation-router`, and `workstation-nat`.
- `workstation-cluster.tf`: Defines `my-workstation-cluster`.
- `image-builder.tf`: Configures the custom image CI/CD pipeline using Google Cloud Build, Cloud Scheduler, and Artifact Registry.
- `outputs.tf`: Exports `vpc_id`, `subnet_id`, and `workstation_cluster_id`.
- `variables.tf`: Scoped down to exclude workstation user specific variables.

## Build Triggers
- Image builder features are conditionally deployed via the `enable_build_trigger` variable. 
- This requires GitHub App authorization and repository links.
