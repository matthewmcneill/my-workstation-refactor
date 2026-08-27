---
name: textual-installer-wo1
description: Handoff instructions for Work Order 1 — Core modules, shared widgets, app skeleton, packaging
complexity: standard
---

# WO1 — Core Modules, Widgets, App Skeleton & Packaging

## Role Definition
> You are an expert senior software engineer and execution-focused worker agent. You are NOT the Principal Architect. Do not make high-level architectural decisions, do not branch, and do not plan. Your task is strictly limited to executing the checklist below.

## Objective

Build the foundational layer of the Textual TUI installer: the `installer/` directory with `pyproject.toml`, all `core/` modules, all shared `widgets/`, the TCSS stylesheet, the app shell with screen stubs, and the `__main__.py` entry point. This WO produces a runnable app that shows a placeholder home screen.

## Strict Boundary Box

- **IN SCOPE:** Only `installer/` directory and its contents.
- **OUT OF SCOPE:** Do NOT modify any files in `scripts/`, `terraform/`, `custom-images/`, or any other existing directory. Do NOT create or modify `README.md` at the repo root.
- **No real gcloud/terraform calls in this WO.** All core modules should be importable and have the correct async signatures, but actual subprocess execution will be connected in WO2+.

## Tooling Constraints

- Use `uv` for Python dependency management. The user will have `uv` available.
- Read the Textual TUI skill at `.agents/skills/textual-tui/SKILL.md` FIRST before writing any Textual code — it contains critical patterns for widgets, screens, workers, and testing.
- Use Python 3.11+ syntax (match statements OK, `type` aliases OK).

## Context: What the Core Modules Must Implement

The TUI replaces interactive shell scripts for a GCP Cloud Workstations platform. The core modules port logic from bash scripts into Python. Here is the exact logic each must implement:

### `core/validation.py`
Port from `scripts/admin-install.sh:44-51` (validate_argolis_email) and `scripts/user-create-workstation.sh:102,113-116` (workstation ID):
```python
def validate_argolis_email(email: str) -> tuple[bool, str]:
    """Valid domains: @gcp.altostrat.com, @googlecloud.corp-partner.google.com"""

def validate_workstation_id(name: str) -> tuple[bool, str]:
    """Lowercase alphanumeric + hyphens, max 20 chars, no leading/trailing hyphens."""

def derive_workstation_id(display_name: str) -> str:
    """Lowercase, spaces/underscores to hyphens, strip invalid chars, truncate to 20."""
```

### `core/config.py`
Port from `scripts/lib/tfvars.sh` (tfvars_read, tfvars_has) and env detection from all scripts:
```python
class PhaseConfig:
    def read_tfvars(self, path: Path) -> dict[str, str]:
        """Parse terraform.tfvars: key = "value" lines, handle booleans and numbers."""
    
    def write_tfvars(self, path: Path, values: dict) -> str:
        """Write dict to terraform.tfvars HCL format. Return content string."""
    
    def detect_project(self) -> str | None:
        """Check DEVSHELL_PROJECT_ID, GOOGLE_CLOUD_PROJECT, gcloud config get-value project."""
    
    def detect_region(self) -> str:
        """Default: europe-west2."""
    
    def list_active_workstations(self) -> list[dict]:
        """Scan terraform/active-workstations/*/terraform.tfvars, return list of parsed dicts."""
    
    def read_admin_config(self) -> dict | None:
        """Read terraform/admin-bootstrap/terraform.tfvars if exists."""
```

### `core/gcloud.py`
Async wrappers for gcloud subprocess calls:
```python
class GcloudError(Exception):
    """Raised when gcloud exits non-zero."""
    def __init__(self, command: str, returncode: int, stderr: str): ...

async def gcloud(*args: str, project: str | None = None) -> str:
    """Run gcloud command via asyncio.create_subprocess_exec, return stdout."""

async def gcloud_json(*args: str, project: str | None = None) -> dict:
    """Run gcloud with --format=json, parse and return."""

async def check_auth() -> tuple[str, bool]:
    """Returns (email, is_argolis_valid). Runs gcloud config get-value account."""

async def check_adc() -> bool:
    """Returns True if ADC file exists at default path."""

async def ensure_adc_or_token(project_id: str) -> dict[str, str]:
    """Returns env vars dict. Sets GOOGLE_OAUTH_ACCESS_TOKEN if ADC missing."""

async def resolve_tf_sa(project_id: str) -> str | None:
    """Check SA exists + impersonation works. Return email or None."""

async def enable_apis(project_id: str, apis: list[str]) -> None:
    """gcloud services enable ..."""

async def create_state_bucket(project_id: str, region: str, bucket_name: str) -> bool:
    """Create GCS bucket if not exists. Return True if created."""
```

### `core/terraform.py`
```python
def check_terraform_installed() -> tuple[bool, str | None]:
    """Sync check. Returns (installed, version_string)."""

async def terraform_stream(
    *args: str,
    cwd: Path,
    on_output: Callable[[str], Awaitable[None]],
    env: dict[str, str] | None = None,
) -> int:
    """Stream terraform stdout/stderr line-by-line via async callback. Return exit code."""

def generate_workstation_tf_files(ws_dir: Path, project_id: str, tf_sa: str) -> dict[str, str]:
    """Generate main.tf, variables.tf, provider.tf, backend.tf for a workstation workspace.
    Return {filename: content}. Port the heredocs from user-create-workstation.sh:312-417."""
```

The heredocs to port for `generate_workstation_tf_files` are:
- `main.tf`: Module reference with `terraform_remote_state.foundation` data source
- `variables.tf`: All variable declarations
- `provider.tf`: Google + Google-beta providers with SA impersonation
- `backend.tf`: GCS backend stub

### `core/docker_labels.py`
Port from `scripts/user-create-workstation.sh:244-277`:
```python
from dataclasses import dataclass
from typing import Literal

WORKSTATION_LABEL_KEYS = {
    "com.google.cloud.workstations.port": ("port", 80),
    "com.google.cloud.workstations.machine_type": ("machine_type", "e2-standard-4"),
    "com.google.cloud.workstations.idle_timeout": ("idle_timeout", 21600),
    "com.google.cloud.workstations.running_timeout": ("running_timeout", 43200),
    "com.google.cloud.workstations.disk_size": ("disk_size", 100),
}

@dataclass
class ImageDefaults:
    machine_type: str
    machine_type_source: Literal["image_label", "platform_default"]
    idle_timeout: int
    idle_timeout_source: Literal["image_label", "platform_default"]
    running_timeout: int
    running_timeout_source: Literal["image_label", "platform_default"]
    disk_size: int
    disk_size_source: Literal["image_label", "platform_default"]
    port: int
    port_source: Literal["image_label", "platform_default"]

async def extract_image_defaults(image_uri: str) -> ImageDefaults:
    """gcloud artifacts docker images describe, parse labels. Fallback to platform defaults."""

async def discover_custom_images(project_id: str, region: str, registry: str) -> list[dict]:
    """gcloud artifacts docker images list, return list of image dicts."""

# Google standard predefined images (hardcoded)
GOOGLE_STANDARD_IMAGES: list[dict]  # name, uri, description
```

Include the full list of Google standard images from `user-create-workstation.sh:174-192`.

### `core/cloudbuild.py`
```python
async def check_pat_stored(project_id: str) -> tuple[bool, str | None]:
    """Check github-pat-secret has a version. Returns (exists, version)."""

async def store_pat(project_id: str, pat: str) -> str:
    """gcloud secrets versions add. Return version."""

async def check_connection(project_id: str, region: str, name: str = "workstation-github-conn") -> tuple[bool, str]:
    """Check connection exists and install_state. Returns (exists, state)."""

async def create_connection(project_id: str, region: str, app_installation_id: str, name: str = "workstation-github-conn") -> None:
    """Grant CB agent secret access, create connection."""

async def setup_image_trigger(project_id: str, region: str, image_name: str, repo_url: str, branch: str, connection_name: str, registry_name: str = "workstation-images") -> dict:
    """Create repo link + trigger + scheduler. Return dict of created names."""

async def list_image_trigger_status(project_id: str, region: str) -> list[dict]:
    """Check trigger/scheduler status for custom images."""
```

## Widgets to Build

### `widgets/preflight_panel.py`
Reusable checklist panel with reactive state. Shows ✅/❌/⏳/⚠️ icons. Each check has name, status (pending/running/pass/warn/fail), and detail string.

### `widgets/tfvars_preview.py`
Read-only, syntax-highlighted display of terraform.tfvars content. Shows file path header. Use Rich Text for HCL-like highlighting.

### `widgets/terraform_log.py`
RichLog wrapper. Auto-scrolls. Colour-codes TF output lines: green for `+` (create), red for `-` (destroy), yellow for `~` (update). Shows progress summary.

### `widgets/step_progress.py`
Horizontal wizard progress indicator: `● Step1 → ● Step2 → ○ Step3 → ○ Step4`. Accepts current step index and step names.

### `widgets/image_selector.py`
OptionList with two sections (Custom / Standard). On selection change, emits a message with the selected image URI.

## App Shell

### `app.py`
```python
class WorkstationInstaller(App):
    CSS_PATH = "styles/app.tcss"
    TITLE = "My Workstation Installer"
    BINDINGS = [
        ("q", "quit", "Quit"),
        ("t", "toggle_dark", "Theme"),
        ("?", "help", "Help"),
    ]
    
    SCREENS = {
        "home": HomeScreen,
        # Screen stubs for WO2-WO6 will be added later
    }
```

### `__main__.py`
```python
from installer.app import WorkstationInstaller

def main():
    app = WorkstationInstaller()
    app.run()

if __name__ == "__main__":
    main()
```

### `screens/home.py`
A placeholder home screen that displays the app title and a message "Flows will be added in subsequent work orders." This will be fully built in WO6.

## Packaging

### `pyproject.toml`
```toml
[project]
name = "workstation-installer"
version = "0.1.0"
description = "Textual TUI installer for My Workstation v2"
requires-python = ">=3.11"
dependencies = [
    "textual>=0.79.0",
    "rich>=13.0",
]

[project.scripts]
workstation-installer = "installer.__main__:main"

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"
```

### `styles/app.tcss`
Create a comprehensive stylesheet using Textual's semantic colours. Include styles for:
- `.preflight-pass`, `.preflight-fail`, `.preflight-warn`, `.preflight-pending`
- `#tfvars-preview` — monospace, bordered
- `#terraform-log` — dark background, monospace
- `.step-active`, `.step-completed`, `.step-pending`
- General layout: consistent padding, responsive container queries

## Line-Item Instructions

- [ ] Read `.agents/skills/textual-tui/SKILL.md` before writing any Textual code
- [ ] Create `installer/pyproject.toml` with dependencies
- [ ] Create `installer/__init__.py`
- [ ] Create `installer/__main__.py` entry point
- [ ] Create `installer/core/__init__.py`
- [ ] Create `installer/core/validation.py` with all validators
- [ ] Create `installer/core/config.py` with PhaseConfig class
- [ ] Create `installer/core/gcloud.py` with all async wrappers
- [ ] Create `installer/core/terraform.py` with streaming runner + TF file generation
- [ ] Create `installer/core/docker_labels.py` with label extraction + Google image list
- [ ] Create `installer/core/cloudbuild.py` with CI/CD operations
- [ ] Create `installer/widgets/__init__.py`
- [ ] Create `installer/widgets/preflight_panel.py`
- [ ] Create `installer/widgets/tfvars_preview.py`
- [ ] Create `installer/widgets/terraform_log.py`
- [ ] Create `installer/widgets/step_progress.py`
- [ ] Create `installer/widgets/image_selector.py`
- [ ] Create `installer/screens/__init__.py`
- [ ] Create `installer/screens/home.py` (placeholder)
- [ ] Create `installer/screens/admin/__init__.py` (empty, for WO2)
- [ ] Create `installer/screens/foundation/__init__.py` (empty, for WO3)
- [ ] Create `installer/screens/workstation/__init__.py` (empty, for WO4)
- [ ] Create `installer/screens/cicd/__init__.py` (empty, for WO5)
- [ ] Create `installer/styles/app.tcss`
- [ ] Create `installer/app.py` main app class
- [ ] Create `installer/tests/__init__.py`
- [ ] Create `installer/tests/test_validation.py` with unit tests for all validators
- [ ] Create `installer/tests/test_config.py` with unit tests for tfvars read/write
- [ ] Verify: `cd installer && uv sync && uv run python -m installer` launches without errors
- [ ] Verify: `cd installer && uv run pytest tests/ -v` passes all tests

## Verification Requirement

The worker must verify:
1. `uv sync` succeeds in the `installer/` directory
2. `uv run python -m installer` launches the app (shows placeholder home screen, quit with `q`)
3. `uv run pytest tests/ -v` passes all unit tests
4. All Python files pass basic syntax check (no import errors)

**CRITICAL:** Before committing, the worker MUST ask the user if they are happy with the changes.

## Issue Surfacing

If you discover a defect, upstream bug, or concern *outside your boundary box*, surface it in your Completion Report below — do not file issues directly. The Principal Architect will triage and file them under the correct author identity.

---

## Completion Report
<!-- Written by the worker at task completion -->

(pending)
