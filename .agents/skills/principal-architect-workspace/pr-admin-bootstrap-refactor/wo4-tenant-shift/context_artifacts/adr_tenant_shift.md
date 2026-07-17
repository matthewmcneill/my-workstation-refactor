# Architecture Decision Record: Tenant Shift

## Context
The workstation platform previously managed all resources, including user-specific image build pipelines and service accounts, inside the `admin-bootstrap` terraform. This created tight coupling and required the admin to know the user's specific build parameters upfront.

## Decision
We moved `image-builder.tf` and `iam.tf` into `user-workspace`. 
- `github_repository`, `github_branch`, `artifact_registry_name`, and `scheduler_region` variables were migrated to the user workspace.
- The `user-workspace/workstation.tf` was updated to reference local resources (`google_service_account.my_workstation_sa.email` and `google_artifact_registry_repository.repository.repository_id`) instead of relying on inputs from the admin module.
- We introduced an `enable_build_trigger` toggle. If false, the workstation uses a predefined public image (`europe-west2-docker.pkg.dev/cloud-workstations-images/predefined/code-oss:latest`) and skips creating the Cloud Build trigger and Cloud Scheduler job.

## Consequences
Users can now deploy their workspace using standard images without needing a GitHub connection string, or they can opt-in to building their own custom images by providing a Cloud Build GitHub Connection resource name. The `admin-bootstrap` is now purely for underlying cluster and VPC networking.
