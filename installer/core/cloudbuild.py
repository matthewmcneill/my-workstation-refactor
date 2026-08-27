"""Google Cloud Build and GitHub CI/CD automation helpers."""

import json
from pathlib import Path
from typing import Any

from installer.core.config import find_repo_root
from installer.core.gcloud import GcloudError, gcloud


async def check_pat_stored(project_id: str) -> tuple[bool, str | None]:
    """Check if the GitHub PAT secret exists and has at least one active version.

    Returns:
        tuple[bool, str | None]: (exists, latest_version_name_or_none)
    """
    try:
        await gcloud("secrets", "describe", "github-pat-secret", project=project_id)
    except GcloudError:
        return False, None

    try:
        version_out = await gcloud(
            "secrets",
            "versions",
            "list",
            "github-pat-secret",
            "--limit=1",
            "--format=value(name)",
            project=project_id,
        )
        version = version_out.strip()
        if version:
            return True, version
    except GcloudError:
        pass

    return False, None


async def store_pat(project_id: str, pat: str) -> str:
    """Store a GitHub Personal Access Token into Secret Manager as a new version.

    Args:
        project_id: Target GCP Project ID.
        pat: GitHub Personal Access Token string.

    Returns:
        str: Added secret version name.
    """
    await gcloud(
        "secrets",
        "versions",
        "add",
        "github-pat-secret",
        "--data-file=-",
        input_data=pat.strip(),
        project=project_id,
    )

    version_out = await gcloud(
        "secrets",
        "versions",
        "list",
        "github-pat-secret",
        "--limit=1",
        "--format=value(name)",
        project=project_id,
    )
    return version_out.strip()


async def check_connection(
    project_id: str,
    region: str,
    name: str = "workstation-github-conn",
) -> tuple[bool, str]:
    """Check if the Cloud Build 2nd-gen GitHub connection exists and its install state.

    Returns:
        tuple[bool, str]: (exists, stage_state e.g. 'COMPLETE' or 'PENDING_INSTALL_TOKEN')
    """
    try:
        state = await gcloud(
            "builds",
            "connections",
            "describe",
            name,
            f"--region={region}",
            "--format=value(installationState.stage)",
            project=project_id,
        )
        return True, state.strip() or "UNKNOWN"
    except GcloudError:
        return False, "NOT_FOUND"


async def create_connection(
    project_id: str,
    region: str,
    app_installation_id: str,
    name: str = "workstation-github-conn",
) -> None:
    """Grant Cloud Build service agent secret access and create the GitHub connection."""
    # 1. Look up project number to construct Cloud Build service agent email
    project_number_str = await gcloud(
        "projects",
        "describe",
        project_id,
        "--format=value(projectNumber)",
    )
    project_number = project_number_str.strip()
    cb_agent = f"serviceAccount:service-{project_number}@gcp-sa-cloudbuild.iam.gserviceaccount.com"

    # 2. Grant Cloud Build service agent Secret Accessor role on github-pat-secret
    try:
        await gcloud(
            "secrets",
            "add-iam-policy-binding",
            "github-pat-secret",
            f"--member={cb_agent}",
            "--role=roles/secretmanager.secretAccessor",
            "--quiet",
            project=project_id,
        )
    except Exception:
        pass

    # 3. Create Cloud Build GitHub connection
    await gcloud(
        "builds",
        "connections",
        "create",
        "github",
        name,
        f"--region={region}",
        f"--app-installation-id={app_installation_id.strip()}",
        f"--authorizer-token-secret-version=projects/{project_id}/secrets/github-pat-secret/versions/latest",
        project=project_id,
    )


async def setup_image_trigger(
    project_id: str,
    region: str,
    image_name: str,
    repo_url: str,
    branch: str = "main",
    connection_name: str = "workstation-github-conn",
    registry_name: str = "workstation-images",
) -> dict[str, str]:
    """Create repository link, Cloud Build trigger, and Cloud Scheduler job for an image.

    Returns:
        dict[str, str]: Names of created resources.
    """
    repo_link_name = f"{image_name}-repo"
    trigger_name = f"{image_name}-build"
    scheduler_name = f"{image_name}-weekly-build"
    image_uri = f"{region}-docker.pkg.dev/{project_id}/{registry_name}/{image_name}"

    # 1. Create or verify Repository Link
    try:
        await gcloud(
            "builds",
            "repositories",
            "describe",
            repo_link_name,
            f"--connection={connection_name}",
            f"--region={region}",
            project=project_id,
        )
    except GcloudError:
        await gcloud(
            "builds",
            "repositories",
            "create",
            repo_link_name,
            f"--connection={connection_name}",
            f"--region={region}",
            f"--remote-uri={repo_url.strip()}",
            project=project_id,
        )

    # 2. Create or verify Cloud Build Trigger
    try:
        await gcloud(
            "builds",
            "triggers",
            "describe",
            trigger_name,
            f"--region={region}",
            project=project_id,
        )
    except GcloudError:
        repo_res = (
            f"projects/{project_id}/locations/{region}/connections/"
            f"{connection_name}/repositories/{repo_link_name}"
        )
        sa = f"projects/{project_id}/serviceAccounts/my-workstation-cloudbuild-sa@{project_id}.iam.gserviceaccount.com"

        await gcloud(
            "builds",
            "triggers",
            "create",
            "github",
            f"--name={trigger_name}",
            f"--region={region}",
            f"--repository={repo_res}",
            f"--branch-pattern=^{branch}$",
            f"--build-config=custom-images/{image_name}/image/cloudbuild.yaml",
            f"--service-account={sa}",
            f"--substitutions=_IMAGE_NAME={image_uri}",
            project=project_id,
        )

    # 3. Retrieve Trigger ID
    trigger_id_out = await gcloud(
        "builds",
        "triggers",
        "describe",
        trigger_name,
        f"--region={region}",
        "--format=value(id)",
        project=project_id,
    )
    trigger_id = trigger_id_out.strip()

    # 4. Create or verify Cloud Scheduler Job
    try:
        await gcloud(
            "scheduler",
            "jobs",
            "describe",
            scheduler_name,
            f"--location={region}",
            project=project_id,
        )
    except GcloudError:
        msg_body = json.dumps({"source": {"branchName": branch}})
        sched_sa = f"my-workstation-scheduler-sa@{project_id}.iam.gserviceaccount.com"

        await gcloud(
            "scheduler",
            "jobs",
            "create",
            "http",
            scheduler_name,
            "--schedule=0 0 * * 0",
            "--time-zone=Etc/UTC",
            f"--uri=https://cloudbuild.googleapis.com/v1/projects/{project_id}/locations/{region}/triggers/{trigger_id}:run",
            "--http-method=POST",
            f"--message-body={msg_body}",
            f"--oauth-service-account-email={sched_sa}",
            f"--location={region}",
            project=project_id,
        )

    return {
        "repo_link": repo_link_name,
        "trigger": trigger_name,
        "scheduler": scheduler_name,
    }


async def list_image_trigger_status(
    project_id: str,
    region: str,
) -> list[dict[str, Any]]:
    """Scan custom image directories and check trigger and scheduler statuses.

    Returns:
        list[dict[str, Any]]: Status information for each discovered custom image.
    """
    repo_root = find_repo_root()
    custom_images_dir = repo_root / "custom-images"
    if not custom_images_dir.is_dir():
        return []

    results: list[dict[str, Any]] = []

    for image_dir in sorted(custom_images_dir.iterdir()):
        if not image_dir.is_dir() or image_dir.name.startswith("."):
            continue

        image_name = image_dir.name
        trigger_name = f"{image_name}-build"
        scheduler_name = f"{image_name}-weekly-build"

        trigger_exists = False
        try:
            await gcloud(
                "builds",
                "triggers",
                "describe",
                trigger_name,
                f"--region={region}",
                project=project_id,
            )
            trigger_exists = True
        except GcloudError:
            pass

        scheduler_exists = False
        try:
            await gcloud(
                "scheduler",
                "jobs",
                "describe",
                scheduler_name,
                f"--location={region}",
                project=project_id,
            )
            scheduler_exists = True
        except GcloudError:
            pass

        results.append({
            "image_name": image_name,
            "trigger_name": trigger_name,
            "trigger_exists": trigger_exists,
            "scheduler_name": scheduler_name,
            "scheduler_exists": scheduler_exists,
        })

    return results
