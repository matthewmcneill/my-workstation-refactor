# State: CI/CD Terraform Pipeline

## Location
`custom-images/ce-workstation/terraform/`

## Resources Defined
- `google_cloudbuildv2_connection.github_connection`
- `google_cloudbuildv2_repository.my_repository`
- `google_cloudbuild_trigger.build_trigger`
- `google_cloud_scheduler_job.weekly_build`
- `google_service_account.my_workstation_builder_sa`
- `google_service_account.scheduler`
- `google_secret_manager_secret.github_token_secret`

## Dependencies / External Links
- Expects an existing Google Artifact Registry to push into.
- Assumes `github-pat-secret` exists or is managed through the defined `google_secret_manager_secret` for OAuth tokens.
- Reads `artifact_registry_name` and `project_id` via variables to dynamically route outputs.
