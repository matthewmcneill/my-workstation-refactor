"""Async wrappers and utilities for Google Cloud SDK (gcloud) interactions."""

import asyncio
import json
import os
from pathlib import Path
import sys
from typing import Any

from installer.core.validation import validate_argolis_email


class GcloudError(Exception):
    """Raised when a gcloud command execution fails with a non-zero exit code."""

    def __init__(
        self,
        command: str,
        returncode: int,
        stderr: str,
        stdout: str = "",
    ) -> None:
        self.command = command
        self.returncode = returncode
        self.stderr = stderr
        self.stdout = stdout
        err_msg = stderr.strip() or stdout.strip() or f"exit code {returncode}"
        super().__init__(f"gcloud command failed ({command}): {err_msg}")


async def gcloud(
    *args: str,
    project: str | None = None,
    input_data: str | None = None,
    env: dict[str, str] | None = None,
) -> str:
    """Execute a gcloud command asynchronously and return stripped stdout.

    Args:
        *args: Command line arguments for gcloud.
        project: Optional GCP Project ID to pass via --project flag.
        input_data: Optional string data to feed to stdin.
        env: Optional environment variables dictionary.

    Returns:
        str: Decoded and stripped stdout output.

    Raises:
        GcloudError: If gcloud exits with a non-zero status code.
    """
    cmd_args = list(args)
    if project and not any(a.startswith("--project") for a in cmd_args):
        cmd_args.append(f"--project={project}")

    full_cmd = ["gcloud"] + cmd_args

    merged_env = os.environ.copy()
    if env:
        merged_env.update(env)

    proc = await asyncio.create_subprocess_exec(
        *full_cmd,
        stdin=asyncio.subprocess.PIPE if input_data is not None else None,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        env=merged_env,
    )

    stdin_bytes = input_data.encode("utf-8") if input_data is not None else None
    stdout_bytes, stderr_bytes = await proc.communicate(input=stdin_bytes)

    stdout = stdout_bytes.decode("utf-8", errors="replace") if stdout_bytes else ""
    stderr = stderr_bytes.decode("utf-8", errors="replace") if stderr_bytes else ""

    from datetime import datetime
    from installer.core.logging import log
    
    now = datetime.now().strftime("%H:%M:%S")
    log(f"[{now}] CMD: {' '.join(full_cmd)}\nSTDOUT: {stdout}\nSTDERR: {stderr}\n---")

    if proc.returncode != 0:
        raise GcloudError(
            command=" ".join(full_cmd),
            returncode=proc.returncode or -1,
            stderr=stderr,
            stdout=stdout,
        )

    return stdout.strip()


async def gcloud_json(
    *args: str,
    project: str | None = None,
    env: dict[str, str] | None = None,
) -> Any:
    """Execute a gcloud command with --format=json and return the parsed JSON.

    Returns:
        Any: Parsed JSON data (dict or list).
    """
    cmd_args = list(args)
    if not any(a.startswith("--format") for a in cmd_args):
        cmd_args.append("--format=json")

    raw_output = await gcloud(*cmd_args, project=project, env=env)
    if not raw_output:
        return {}

    try:
        return json.loads(raw_output)
    except json.JSONDecodeError as exc:
        raise GcloudError(
            command=f"gcloud {' '.join(cmd_args)}",
            returncode=0,
            stderr=f"Failed to parse JSON output: {exc}",
            stdout=raw_output,
        ) from exc


async def check_auth() -> tuple[str, bool]:
    """Check active gcloud authentication and validate if it is an Argolis identity.

    Returns:
        tuple[str, bool]: (email, is_argolis_valid)
    """
    try:
        email = await gcloud("config", "get-value", "account")
        email = email.strip()
        if not email or "(unset)" in email:
            return "", False

        is_valid, _ = validate_argolis_email(email)
        return email, is_valid
    except Exception:
        return "", False


async def check_adc() -> bool:
    """Check if Application Default Credentials (ADC) file exists on the system."""
    # Check explicit env var
    adc_env = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")
    if adc_env and Path(adc_env).is_file():
        return True

    # Standard locations
    if sys.platform == "win32":
        appdata = os.environ.get("APPDATA")
        if appdata:
            win_adc = Path(appdata) / "gcloud" / "application_default_credentials.json"
            if win_adc.is_file():
                return True
    else:
        unix_adc = Path.home() / ".config" / "gcloud" / "application_default_credentials.json"
        if unix_adc.is_file():
            return True

    return False


async def ensure_adc_or_token(project_id: str) -> dict[str, str]:
    """Ensure authentication is available for Terraform.

    If ADC is present, returns an empty dictionary.
    If ADC is missing, fetches an access token via gcloud and returns
    {'GOOGLE_OAUTH_ACCESS_TOKEN': token}.

    Returns:
        dict[str, str]: Environment variables dict to inject into child processes.
    """
    if await check_adc():
        return {}

    try:
        token = await gcloud("auth", "print-access-token", project=project_id)
        return {"GOOGLE_OAUTH_ACCESS_TOKEN": token.strip()}
    except Exception:
        return {}


async def resolve_tf_sa(project_id: str) -> str | None:
    """Resolve the Terraform provisioning service account for a project.

    Checks:
      1. SA (terraform-provisioner-sa@<project>.iam.gserviceaccount.com) exists.
      2. Caller can impersonate it.

    Returns:
        str | None: SA email if valid and impersonable, or None to fall back to ADC.
    """
    sa_email = f"terraform-provisioner-sa@{project_id}.iam.gserviceaccount.com"

    # Step 1: Check if SA exists
    try:
        await gcloud(
            "iam",
            "service-accounts",
            "describe",
            sa_email,
            project=project_id,
        )
    except GcloudError:
        return None

    # Step 2: Check if impersonation works
    try:
        await gcloud(
            "auth",
            "print-access-token",
            f"--impersonate-service-account={sa_email}",
            project=project_id,
        )
        return sa_email
    except GcloudError:
        return None


async def enable_apis(project_id: str, apis: list[str]) -> None:
    """Enable Google Cloud APIs in a project."""
    if not apis:
        return
    await gcloud("services", "enable", *apis, project=project_id)


async def create_state_bucket(
    project_id: str,
    region: str,
    bucket_name: str,
) -> bool:
    """Create a Terraform GCS state bucket if it does not already exist.

    Returns:
        bool: True if created, False if it already existed.
    """
    bucket_uri = f"gs://{bucket_name}"
    try:
        await gcloud("storage", "buckets", "describe", bucket_uri)
        return False  # Already exists
    except GcloudError:
        pass

    # Create bucket
    await gcloud(
        "storage",
        "buckets",
        "create",
        bucket_uri,
        f"--location={region}",
        "--uniform-bucket-level-access",
        project=project_id,
    )
    return True
