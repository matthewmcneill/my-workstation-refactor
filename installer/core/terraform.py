"""Terraform execution, output streaming, and HCL code generation helpers."""

import asyncio
from collections.abc import Awaitable, Callable
import inspect
import os
from pathlib import Path
import shutil
import subprocess
from typing import Union

OutputCallback = Union[Callable[[str], Awaitable[None]], Callable[[str], None]]


def check_terraform_installed() -> tuple[bool, str | None]:
    """Synchronously verify if the terraform binary is installed and executable.

    Returns:
        tuple[bool, str | None]: (is_installed, version_string)
    """
    tf_path = shutil.which("terraform")
    if not tf_path:
        return False, None

    try:
        res = subprocess.run(
            ["terraform", "version"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        if res.returncode == 0 and res.stdout:
            first_line = res.stdout.splitlines()[0].strip()
            return True, first_line
    except Exception:
        pass

    return False, None


async def terraform_stream(
    *args: str,
    cwd: Path,
    on_output: OutputCallback,
    env: dict[str, str] | None = None,
) -> int:
    """Execute terraform asynchronously, streaming stdout and stderr line-by-line.

    Args:
        *args: Terraform command arguments (e.g. "init", "apply", "-auto-approve").
        cwd: Working directory to run terraform within.
        on_output: Async or sync callback function called with each decoded line of output.
        env: Additional environment variables to pass to the subprocess.

    Returns:
        int: Process exit code.
    """
    merged_env = os.environ.copy()
    if env:
        merged_env.update(env)

    # Disable interactive prompts and coloring if appropriate
    cmd = ["terraform"] + list(args)

    proc = await asyncio.create_subprocess_exec(
        *cmd,
        cwd=str(cwd),
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
        env=merged_env,
    )

    if proc.stdout is not None:
        from installer.core.logging import log
        while True:
            line_bytes = await proc.stdout.readline()
            if not line_bytes:
                break
            line_str = line_bytes.decode("utf-8", errors="replace")
            log(line_str.rstrip("\n"))
            if inspect.iscoroutinefunction(on_output):
                await on_output(line_str)
            else:
                on_output(line_str)  # type: ignore

    await proc.wait()
    if proc.returncode != 0:
        from installer.core.logging import log
        log(f"[ERROR] Terraform exited with code {proc.returncode}")
    return proc.returncode or 0


def generate_workstation_tf_files(
    ws_dir: Path,
    project_id: str,
    tf_sa: str = "",
    tfstate_project: str = "",
) -> dict[str, str]:
    """Generate main.tf, variables.tf, provider.tf, and backend.tf for a workstation workspace.

    Ports the configurations from scripts/user-create-workstation.sh:312-417.

    Args:
        ws_dir: Target directory where files will be created.
        project_id: GCP Project ID for remote foundation state bucket.
        tf_sa: Optional Service Account email for Terraform provider impersonation.
        tfstate_project: Optional dedicated GCP project for Terraform state bucket.

    Returns:
        dict[str, str]: Map of filename to generated file content string.
    """
    ws_path = Path(ws_dir)
    ws_path.mkdir(parents=True, exist_ok=True)

    if tfstate_project:
        foundation_bucket = f'"tfstate-{project_id}"'
        foundation_prefix = '"user-foundation"'
    else:
        foundation_bucket = '"${var.project_id}-foundation-tfstate"'
        foundation_prefix = '"user-foundation"'

    main_tf = f"""data "terraform_remote_state" "foundation" {{
  backend = "gcs"
  config = {{
    bucket = {foundation_bucket}
    prefix = {foundation_prefix}
  }}
}}

locals {{
  workstation_cluster_name = data.terraform_remote_state.foundation.outputs.workstation_cluster_id
  artifact_registry_name   = data.terraform_remote_state.foundation.outputs.artifact_registry_name
}}

module "workstation" {{
  source = "../../workstation"
  project_id                = var.project_id
  region                    = var.region
  workstation_name          = var.workstation_name
  workstation_display_name  = var.workstation_display_name
  workstation_user          = var.workstation_user
  workstation_image         = var.workstation_image
  machine_type              = var.machine_type
  idle_timeout              = var.idle_timeout
  running_timeout           = var.running_timeout
  workstation_disk_size     = var.workstation_disk_size
  workstation_cluster_name  = local.workstation_cluster_name
  artifact_registry_name    = local.artifact_registry_name
  tf_sa                     = var.tf_sa
}}
"""

    variables_tf = """variable "project_id" { type = string }
variable "region" { type = string }
variable "workstation_name" { type = string }
variable "workstation_display_name" { type = string }
variable "workstation_user" { type = string }
variable "workstation_image" { type = string }
variable "machine_type" { type = string }
variable "idle_timeout" { type = number }
variable "running_timeout" { type = number }
variable "workstation_disk_size" { type = number }
variable "tf_sa" {
  type    = string
  default = ""
}
"""

    provider_tf = """terraform {
  required_providers {
    google = {
      source  = "hashicorp/google"
    }
    google-beta = {
      source  = "hashicorp/google-beta"
    }
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
  alias   = "impersonation"
}

data "google_service_account_access_token" "default" {
  count                  = var.tf_sa != "" ? 1 : 0
  provider               = google.impersonation
  target_service_account = var.tf_sa
  scopes                 = ["cloud-platform"]
  lifetime               = "3600s"
}

provider "google" {
  project         = var.project_id
  region          = var.region
  access_token    = var.tf_sa != "" ? data.google_service_account_access_token.default[0].access_token : null
  request_timeout = "60s"
}

provider "google-beta" {
  project         = var.project_id
  region          = var.region
  access_token    = var.tf_sa != "" ? data.google_service_account_access_token.default[0].access_token : null
  request_timeout = "60s"
}
"""

    backend_tf = """terraform {
  backend "gcs" {}
}
"""

    files = {
        "main.tf": main_tf,
        "variables.tf": variables_tf,
        "provider.tf": provider_tf,
        "backend.tf": backend_tf,
    }

    for filename, content in files.items():
        (ws_path / filename).write_text(content, encoding="utf-8")

    return files
