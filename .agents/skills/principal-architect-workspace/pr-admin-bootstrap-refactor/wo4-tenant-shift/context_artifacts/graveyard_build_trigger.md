# Graveyard: Build Trigger and Dependency Issues

## Missing Project APIs
- **Attempt**: We moved `image-builder.tf` which had a `depends_on = [ google_project_service.service ]`. However, `services.tf` had been deleted previously.
- **Result**: Validation errors because `google_project_service.service` was undeclared.
- **Fix**: Re-created `services.tf` in both `admin-bootstrap` (for compute/workstations) and `user-workspace` (for artifactregistry/cloudbuild/iam/cloudscheduler).

## GitHub Connection String Confusion
- **Attempt**: We initially prompted the user for a "GitHub Repository URL".
- **Result**: The `repository` field in `google_cloudbuild_trigger.repository_event_config` actually requires the Google Cloud Build Connection resource name (e.g. `projects/.../locations/.../connections/.../repositories/...`), NOT a standard URL.
- **Fix**: Wrapped the prompt in `user-install.sh` to only ask if `enable_build_trigger` is yes, and explicitly provided the `gcloud builds repositories list` command so the user knows exactly what format to provide.
