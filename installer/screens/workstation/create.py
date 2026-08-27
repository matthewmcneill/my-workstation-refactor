"""Workstation creation wizard screens (Step 2 of Phase 3).

Includes:
  - WorkstationConfig dataclass
  - Step 1: WorkstationCreateImage (Image selection & intelligent defaults extraction)
  - Step 2: WorkstationConfigure (Parameter configuration & validation)
  - Step 3: WorkstationReview (Tfvars preview, action list, command copy)
  - Step 4: WorkstationDeploy (HCL generation, bucket creation, TF streaming)
"""

import asyncio
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from rich.syntax import Syntax
from textual.app import ComposeResult
from textual.containers import Container, Horizontal, Vertical, VerticalScroll
from textual.screen import Screen
from textual.widgets import (
    Button,
    Footer,
    Header,
    Input,
    Label,
    Static,
)
from textual.worker import Worker

# Compatibility shim for upstream TfvarsPreview widget bug
if not hasattr(Syntax, "get_theme_names"):
    Syntax.get_theme_names = staticmethod(lambda: ["terraform", "hcl", "github-dark"])  # type: ignore

from installer.core.config import PhaseConfig
from installer.core.docker_labels import (
    GOOGLE_STANDARD_IMAGES,
    ImageDefaults,
    discover_custom_images,
    extract_image_defaults,
)
from installer.core.gcloud import (
    create_state_bucket,
    ensure_adc_or_token,
    gcloud,
)
from installer.core.terraform import generate_workstation_tf_files, terraform_stream
from installer.core.validation import (
    derive_workstation_id,
    validate_argolis_email,
    validate_workstation_id,
)
from installer.widgets.image_selector import ImageSelector
from installer.widgets.step_progress import StepProgress
from installer.widgets.terraform_log import TerraformLog
from installer.widgets.tfvars_preview import TfvarsPreview


@dataclass
class WorkstationConfig:
    """Configuration model for Cloud Workstation provisioning."""

    project_id: str = ""
    region: str = "europe-west2"
    workstation_name: str = ""
    workstation_display_name: str = ""
    workstation_user: str = ""
    workstation_image: str = ""
    machine_type: str = "e2-standard-4"
    idle_timeout: int = 21600
    running_timeout: int = 43200
    workstation_disk_size: int = 100
    tf_sa: str = ""
    port: int = 80
    tfstate_project: str = ""

    @property
    def effective_tfstate_project(self) -> str:
        """GCP project where state buckets are hosted."""
        return self.tfstate_project if self.tfstate_project else self.project_id

    @property
    def effective_tfstate_bucket(self) -> str:
        """Bucket name for TF state. When split, bucket = tfstate-<resource project ID>."""
        if self.tfstate_project:
            return f"tfstate-{self.project_id}"
        return f"{self.project_id}-ws-{self.workstation_name}-tfstate"

    def state_prefix(self, phase: str | None = None) -> str:
        """Prefix inside the bucket."""
        return phase or f"ws-{self.workstation_name}"

    def to_tfvars_dict(self) -> dict[str, Any]:
        """Convert configuration to dictionary suitable for terraform.tfvars."""
        data: dict[str, Any] = {
            "project_id": self.project_id,
            "region": self.region,
            "workstation_name": self.workstation_name,
            "workstation_display_name": self.workstation_display_name,
            "workstation_user": self.workstation_user,
            "workstation_image": self.workstation_image,
            "machine_type": self.machine_type,
            "idle_timeout": self.idle_timeout,
            "running_timeout": self.running_timeout,
            "workstation_disk_size": self.workstation_disk_size,
        }
        if self.tf_sa:
            data["tf_sa"] = self.tf_sa
        return data

    def to_hcl(self) -> str:
        """Format configuration as terraform.tfvars HCL string."""
        lines = [
            f'project_id = "{self.project_id}"',
            f'region = "{self.region}"',
            f'workstation_name = "{self.workstation_name}"',
            f'workstation_display_name = "{self.workstation_display_name}"',
            f'workstation_user = "{self.workstation_user}"',
            f'workstation_image = "{self.workstation_image}"',
            f'machine_type = "{self.machine_type}"',
            f'idle_timeout = {self.idle_timeout}',
            f'running_timeout = {self.running_timeout}',
            f'workstation_disk_size = {self.workstation_disk_size}',
        ]
        if self.tf_sa:
            lines.append(f'tf_sa = "{self.tf_sa}"')
        return "\n".join(lines) + "\n"


# ==============================================================================
# Step 1: Image Selection Screen
# ==============================================================================


class WorkstationCreateImage(Screen):
    """Step 1: Select container base image with custom image discovery and metadata label extraction."""

    DEFAULT_CSS = """
    WorkstationCreateImage {
        align: center top;
        background: $background;
    }
    #create-image-container {
        width: 88;
        max-width: 95%;
        height: 1fr;
        margin: 1 2;
        padding: 1 2;
        background: $surface;
        border: solid $primary;
    }
    #create-image-scroll {
        height: 1fr;
    }
    #create-image-title {
        text-style: bold;
        color: $primary;
        text-align: center;
        margin-bottom: 1;
    }
    #create-image-subtitle {
        color: $text-muted;
        margin-bottom: 1;
    }
    .defaults-card {
        border: round $secondary;
        background: $panel;
        padding: 1;
        margin-top: 1;
        height: auto;
    }
    .defaults-title {
        text-style: bold;
        color: $accent;
        margin-bottom: 1;
    }
    .defaults-content {
        color: $text;
        padding-left: 1;
    }
    .button-bar {
        layout: horizontal;
        align: right middle;
        height: auto;
        margin-top: 1;
        padding-top: 1;
        border-top: solid $secondary;
    }
    """

    def __init__(self, config: WorkstationConfig | None = None, id: str | None = None) -> None:
        super().__init__(id=id)
        self.config = config or WorkstationConfig()
        self.extracted_defaults = ImageDefaults()
        if not self.config.workstation_image:
            self.config.workstation_image = GOOGLE_STANDARD_IMAGES[0]["uri"]

    def compose(self) -> ComposeResult:
        yield Header()
        yield StepProgress(
            steps=["Image", "Configure", "Review", "Deploy"],
            current_step=0,
            id="ws-step-progress",
        )
        with Vertical(id="create-image-container"):
            yield Label("✨ Step 1: Select Workstation Base Image", id="create-image-title")
            yield Static(
                "Choose a pre-configured Google standard IDE image or a custom container image "
                "from your project's Artifact Registry repository.",
                id="create-image-subtitle",
            )

            with VerticalScroll(id="create-image-scroll"):
                # Image selector widget
                yield ImageSelector(
                    custom_images=[],
                    standard_images=GOOGLE_STANDARD_IMAGES,
                    id="image-selector",
                )

                # Intelligent defaults display panel
                with Vertical(classes="defaults-card"):
                    yield Label("💡 Intelligent Image Defaults", classes="defaults-title")
                    yield Static(self._format_defaults_text(), id="defaults-details", classes="defaults-content")

            # Button bar
            with Horizontal(classes="button-bar"):
                yield Button("Back", id="btn-back", variant="default")
                yield Button("Next: Configure", id="btn-next", variant="primary")

        yield Footer()

    def on_mount(self) -> None:
        """Discover custom images and extract defaults for initial image."""
        self.run_worker(self._discover_and_load_images(), exclusive=True, name="discover_images")

    async def _discover_and_load_images(self) -> None:
        """Discover custom Artifact Registry images and update selector."""
        cfg = PhaseConfig()
        admin_cfg = cfg.read_admin_config() or {}
        if not self.config.tfstate_project and "tfstate_project" in admin_cfg:
            self.config.tfstate_project = str(admin_cfg["tfstate_project"])

        project_id = self.config.project_id or cfg.detect_project() or ""
        region = self.config.region or cfg.detect_region()

        if project_id:
            self.config.project_id = project_id
            self.config.region = region
            try:
                custom_images = await discover_custom_images(project_id, region)
                if custom_images:
                    selector = self.query_one("#image-selector", ImageSelector)
                    selector.set_images(custom_images=custom_images, standard_images=GOOGLE_STANDARD_IMAGES)
            except Exception:
                pass

        # Extract defaults for current image
        await self._update_extracted_defaults(self.config.workstation_image)

    def _format_defaults_text(self) -> str:
        """Format the extracted intelligent defaults with origin annotations."""
        d = self.extracted_defaults
        m_src = "(from image label)" if d.machine_type_source == "image_label" else "(platform default)"
        disk_src = "(from image label)" if d.disk_size_source == "image_label" else "(platform default)"
        idle_src = "(from image label)" if d.idle_timeout_source == "image_label" else "(platform default)"
        run_src = "(from image label)" if d.running_timeout_source == "image_label" else "(platform default)"

        return (
            f"• [bold]Machine Type:[/]    [cyan]{d.machine_type:<18}[/] [dim]{m_src}[/dim]\n"
            f"• [bold]Disk Size:[/]       [cyan]{f'{d.disk_size} GB':<18}[/] [dim]{disk_src}[/dim]\n"
            f"• [bold]Idle Timeout:[/]    [cyan]{f'{d.idle_timeout}s ({d.idle_timeout//3600}h)':<18}[/] [dim]{idle_src}[/dim]\n"
            f"• [bold]Running Timeout:[/] [cyan]{f'{d.running_timeout}s ({d.running_timeout//3600}h)':<18}[/] [dim]{run_src}[/dim]"
        )

    async def _update_extracted_defaults(self, image_uri: str) -> None:
        """Extract Docker labels and update info panel."""
        try:
            self.extracted_defaults = await extract_image_defaults(image_uri)
        except Exception:
            self.extracted_defaults = ImageDefaults()

        try:
            details_lbl = self.query_one("#defaults-details", Static)
            details_lbl.update(self._format_defaults_text())
        except Exception:
            pass

    def on_image_selector_selected(self, event: ImageSelector.Selected) -> None:
        """Handle image selection from the ImageSelector widget."""
        self.config.workstation_image = event.image_uri
        self.run_worker(self._update_extracted_defaults(event.image_uri), exclusive=True, name="extract_defaults")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle wizard navigation buttons."""
        if event.button.id == "btn-back":
            self.app.pop_screen()
        elif event.button.id == "btn-next":
            # Apply defaults to config
            self.config.machine_type = self.extracted_defaults.machine_type
            self.config.idle_timeout = self.extracted_defaults.idle_timeout
            self.config.running_timeout = self.extracted_defaults.running_timeout
            self.config.workstation_disk_size = self.extracted_defaults.disk_size
            self.config.port = self.extracted_defaults.port

            self.app.push_screen(WorkstationConfigure(self.config, defaults=self.extracted_defaults))


# ==============================================================================
# Step 2: Workstation Configure Screen
# ==============================================================================


class WorkstationConfigure(Screen):
    """Step 2: Form configuration with real-time workstation ID and Argolis email validation."""

    DEFAULT_CSS = """
    WorkstationConfigure {
        align: center top;
        background: $background;
    }
    #configure-container {
        width: 88;
        max-width: 95%;
        height: 1fr;
        margin: 1 2;
        padding: 1 2;
        background: $surface;
        border: solid $primary;
    }
    #configure-scroll {
        height: 1fr;
    }
    #configure-title {
        text-style: bold;
        color: $primary;
        text-align: center;
        margin-bottom: 1;
    }
    .form-label {
        text-style: bold;
        color: $text;
        margin-top: 1;
    }
    .form-help {
        color: $text-muted;
        margin-bottom: 0;
    }
    .validation-msg {
        height: auto;
        margin-bottom: 1;
    }
    .button-bar {
        layout: horizontal;
        align: right middle;
        height: auto;
        margin-top: 1;
        padding-top: 1;
        border-top: solid $secondary;
    }
    """

    def __init__(
        self,
        config: WorkstationConfig | None = None,
        defaults: ImageDefaults | None = None,
        id: str | None = None,
    ) -> None:
        super().__init__(id=id)
        self.config = config or WorkstationConfig()
        self.defaults = defaults or ImageDefaults()
        self._user_edited_id = bool(self.config.workstation_name)

    def compose(self) -> ComposeResult:
        yield Header()
        yield StepProgress(
            steps=["Image", "Configure", "Review", "Deploy"],
            current_step=1,
            id="ws-step-progress",
        )
        with Vertical(id="configure-container"):
            yield Label("⚙️ Step 2: Configure Workstation Parameters", id="configure-title")

            with VerticalScroll(id="configure-scroll"):
                # Display Name
                yield Label("Display Name:", classes="form-label")
                yield Static("Human-readable name for the workstation (e.g. 'CE Dev').", classes="form-help")
                yield Input(
                    value=self.config.workstation_display_name,
                    placeholder="e.g. CE Dev",
                    id="input-display-name",
                )
                yield Static("", id="msg-display-name", classes="validation-msg")

                # Workstation ID
                yield Label("Workstation ID:", classes="form-label")
                yield Static("Unique resource identifier (lowercase alphanumeric, hyphens, max 20 chars).", classes="form-help")
                yield Input(
                    value=self.config.workstation_name,
                    placeholder="e.g. ce-dev",
                    id="input-workstation-name",
                )
                yield Static("", id="msg-workstation-name", classes="validation-msg")

                # Machine Type
                m_src = "(from image label)" if self.defaults.machine_type_source == "image_label" else "(platform default)"
                yield Label(f"Machine Type [dim]{m_src}[/dim]:", classes="form-label")
                yield Static("GCP Compute Engine machine type (e.g. e2-standard-4, n2-standard-8).", classes="form-help")
                yield Input(
                    value=self.config.machine_type or "e2-standard-4",
                    placeholder="e2-standard-4",
                    id="input-machine-type",
                )
                yield Static("", id="msg-machine-type", classes="validation-msg")

                # Disk Size (GB)
                d_src = "(from image label)" if self.defaults.disk_size_source == "image_label" else "(platform default)"
                yield Label(f"Persistent Disk Size (GB) [dim]{d_src}[/dim]:", classes="form-label")
                yield Static("Persistent home directory disk capacity in Gigabytes (min 10, max 64000).", classes="form-help")
                yield Input(
                    value=str(self.config.workstation_disk_size or 100),
                    placeholder="100",
                    id="input-disk-size",
                )
                yield Static("", id="msg-disk-size", classes="validation-msg")

                # Idle Timeout
                i_src = "(from image label)" if self.defaults.idle_timeout_source == "image_label" else "(platform default)"
                yield Label(f"Idle Timeout (seconds) [dim]{i_src}[/dim]:", classes="form-label")
                yield Static("Automatically stops inactive workstation (e.g. 21600s = 6h, 0 to disable).", classes="form-help")
                yield Input(
                    value=str(self.config.idle_timeout if self.config.idle_timeout is not None else 21600),
                    placeholder="21600",
                    id="input-idle-timeout",
                )
                yield Static("", id="msg-idle-timeout", classes="validation-msg")

                # Running Timeout
                r_src = "(from image label)" if self.defaults.running_timeout_source == "image_label" else "(platform default)"
                yield Label(f"Running Timeout (seconds) [dim]{r_src}[/dim]:", classes="form-label")
                yield Static("Maximum continuous running duration (e.g. 43200s = 12h, 0 to disable).", classes="form-help")
                yield Input(
                    value=str(self.config.running_timeout if self.config.running_timeout is not None else 43200),
                    placeholder="43200",
                    id="input-running-timeout",
                )
                yield Static("", id="msg-running-timeout", classes="validation-msg")

                # Workstation User Email
                yield Label("Workstation User Email:", classes="form-label")
                yield Static("Argolis identity granted access to connect to this workstation.", classes="form-help")
                yield Input(
                    value=self.config.workstation_user,
                    placeholder="user@gcp.altostrat.com",
                    id="input-workstation-user",
                )
                yield Static("", id="msg-workstation-user", classes="validation-msg")

            # Button bar
            with Horizontal(classes="button-bar"):
                yield Button("Back", id="btn-back", variant="default")
                yield Button("Next: Review", id="btn-next", variant="primary")

        yield Footer()

    def on_mount(self) -> None:
        """Detect environment defaults if not yet set."""
        cfg = PhaseConfig()
        if not self.config.project_id:
            self.config.project_id = cfg.detect_project() or ""
        if not self.config.region:
            self.config.region = cfg.detect_region()

        admin_cfg = cfg.read_admin_config() or {}
        if not self.config.tfstate_project and "tfstate_project" in admin_cfg:
            self.config.tfstate_project = str(admin_cfg["tfstate_project"])
        if not self.config.workstation_user and "workstation_user" in admin_cfg:
            self.config.workstation_user = str(admin_cfg["workstation_user"])
            self.query_one("#input-workstation-user", Input).value = self.config.workstation_user

        # Validate initial workstation user if populated
        if self.config.workstation_user:
            is_valid, err = validate_argolis_email(self.config.workstation_user)
            msg = self.query_one("#msg-workstation-user", Static)
            if is_valid:
                msg.update("[green]✓ Valid Argolis identity[/green]")
            else:
                msg.update(f"[red]{err}[/red]")

        # Validate initial workstation ID if populated
        if self.config.workstation_name:
            is_valid, err = validate_workstation_id(self.config.workstation_name)
            msg = self.query_one("#msg-workstation-name", Static)
            if is_valid:
                msg.update("[green]✓ Valid identifier[/green]")
            else:
                msg.update(f"[red]{err}[/red]")

    def on_input_changed(self, event: Input.Changed) -> None:
        """Handle real-time inputs derivation and validation."""
        val = event.value.strip()

        if event.input.id == "input-display-name":
            msg_d = self.query_one("#msg-display-name", Static)
            if not val:
                msg_d.update("[red]Display name is required.[/red]")
            else:
                msg_d.update("")

            # Auto-derive workstation ID if not manually edited by user
            if not self._user_edited_id:
                derived = derive_workstation_id(val)
                ws_input = self.query_one("#input-workstation-name", Input)
                ws_input.value = derived

        elif event.input.id == "input-workstation-name":
            msg_name = self.query_one("#msg-workstation-name", Static)
            if not val:
                msg_name.update("[red]Workstation ID cannot be empty.[/red]")
            else:
                is_valid, err = validate_workstation_id(val)
                if is_valid:
                    msg_name.update("[green]✓ Valid identifier[/green]")
                else:
                    msg_name.update(f"[red]{err}[/red]")

        elif event.input.id == "input-workstation-user":
            msg_user = self.query_one("#msg-workstation-user", Static)
            if not val:
                msg_user.update("[red]Workstation user email is required.[/red]")
            else:
                is_valid, err = validate_argolis_email(val)
                if is_valid:
                    msg_user.update("[green]✓ Valid Argolis identity[/green]")
                else:
                    msg_user.update(f"[red]{err}[/red]")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle navigation buttons."""
        if event.button.id == "btn-back":
            self.app.pop_screen()
        elif event.button.id == "btn-next":
            self._submit()

    def _submit(self) -> None:
        """Validate all form inputs and push Review screen."""
        display_name = self.query_one("#input-display-name", Input).value.strip()
        if not display_name:
            self.notify("Display Name cannot be empty.", severity="error")
            self.query_one("#input-display-name", Input).focus()
            return

        ws_name = self.query_one("#input-workstation-name", Input).value.strip()
        is_valid_id, err_id = validate_workstation_id(ws_name)
        if not is_valid_id:
            self.notify(f"Invalid Workstation ID: {err_id}", severity="error")
            self.query_one("#input-workstation-name", Input).focus()
            return

        user_email = self.query_one("#input-workstation-user", Input).value.strip()
        is_valid_email, err_email = validate_argolis_email(user_email)
        if not is_valid_email:
            self.notify(f"Invalid User Email: {err_email}", severity="error")
            self.query_one("#input-workstation-user", Input).focus()
            return

        machine_type = self.query_one("#input-machine-type", Input).value.strip()
        if not machine_type:
            self.notify("Machine Type cannot be empty.", severity="error")
            self.query_one("#input-machine-type", Input).focus()
            return

        try:
            disk_size = int(self.query_one("#input-disk-size", Input).value.strip())
            if disk_size < 10:
                raise ValueError("Disk size must be at least 10 GB.")
        except ValueError as exc:
            self.notify(f"Invalid disk size: {exc}", severity="error")
            self.query_one("#input-disk-size", Input).focus()
            return

        try:
            idle_timeout = int(self.query_one("#input-idle-timeout", Input).value.strip())
            if idle_timeout < 0:
                raise ValueError("Idle timeout cannot be negative.")
        except ValueError as exc:
            self.notify(f"Invalid idle timeout: {exc}", severity="error")
            self.query_one("#input-idle-timeout", Input).focus()
            return

        try:
            running_timeout = int(self.query_one("#input-running-timeout", Input).value.strip())
            if running_timeout < 0:
                raise ValueError("Running timeout cannot be negative.")
        except ValueError as exc:
            self.notify(f"Invalid running timeout: {exc}", severity="error")
            self.query_one("#input-running-timeout", Input).focus()
            return

        # Ensure project_id is populated
        cfg = PhaseConfig()
        if not self.config.project_id:
            self.config.project_id = cfg.detect_project() or "my-project"
        if not self.config.region:
            self.config.region = cfg.detect_region()

        # Update config model
        self.config.workstation_display_name = display_name
        self.config.workstation_name = ws_name
        self.config.workstation_user = user_email
        self.config.machine_type = machine_type
        self.config.workstation_disk_size = disk_size
        self.config.idle_timeout = idle_timeout
        self.config.running_timeout = running_timeout

        self.app.push_screen(WorkstationReview(self.config))


# ==============================================================================
# Step 3: Workstation Review Screen
# ==============================================================================


class WorkstationReview(Screen):
    """Step 3: Review generated Terraform code, pre-TF actions, and copy bash commands."""

    DEFAULT_CSS = """
    WorkstationReview {
        align: center top;
        background: $background;
    }
    #review-container {
        width: 88;
        max-width: 95%;
        height: 1fr;
        margin: 1 2;
        padding: 1 2;
        background: $surface;
        border: solid $primary;
    }
    #review-scroll {
        height: 1fr;
    }
    #review-title {
        text-style: bold;
        color: $primary;
        text-align: center;
        margin-bottom: 1;
    }
    #review-subtitle {
        color: $text-muted;
        margin-bottom: 1;
    }
    .review-panel {
        border: round $secondary;
        background: $panel;
        padding: 1;
        margin: 1 0;
        height: auto;
    }
    .panel-title {
        text-style: bold;
        color: $accent;
        margin-bottom: 1;
    }
    .panel-item {
        color: $text;
        padding-left: 1;
    }
    .button-bar {
        layout: horizontal;
        align: right middle;
        height: auto;
        margin-top: 1;
        padding-top: 1;
        border-top: solid $secondary;
    }
    """

    def __init__(self, config: WorkstationConfig | None = None, id: str | None = None) -> None:
        super().__init__(id=id)
        self.config = config or WorkstationConfig()

    def compose(self) -> ComposeResult:
        yield Header()
        yield StepProgress(
            steps=["Image", "Configure", "Review", "Deploy"],
            current_step=2,
            id="ws-step-progress",
        )
        with Vertical(id="review-container"):
            yield Label("📋 Step 3: Review Workstation Deployment", id="review-title")
            yield Static(
                "Verify files to be generated, Terraform variables, and Cloud Workstation resources "
                "before starting deployment.",
                id="review-subtitle",
            )

            with VerticalScroll(id="review-scroll"):
                # 1. Target files panel
                with Vertical(classes="review-panel"):
                    yield Label("📁 Files to Generate in Workspace", classes="panel-title")
                    target_dir = f"terraform/active-workstations/{self.config.workstation_name}/"
                    yield Static(
                        f"Directory: [bold cyan]{target_dir}[/]\n"
                        "  📄 [bold]main.tf[/]         — Remote state lookup & workstation module\n"
                        "  📄 [bold]variables.tf[/]    — Input variable declarations\n"
                        "  📄 [bold]provider.tf[/]     — Google provider & SA impersonation\n"
                        "  📄 [bold]backend.tf[/]      — GCS remote backend\n"
                        "  📄 [bold]terraform.tfvars[/] — Workstation parameter assignments",
                        classes="panel-item",
                    )

                # 2. Tfvars preview widget
                yield TfvarsPreview(
                    content=self.config.to_hcl(),
                    file_path=f"terraform/active-workstations/{self.config.workstation_name}/terraform.tfvars",
                    id="ws-tfvars-preview",
                )

                # 3. Pre-Terraform actions panel
                with Vertical(classes="review-panel"):
                    yield Label("⚙️ Pre-Terraform Actions (GCP / GCS)", classes="panel-title")
                    foundation_bucket = f"tfstate-{self.config.project_id}" if self.config.tfstate_project else f"{self.config.project_id}-foundation-tfstate"
                    yield Static(
                        f"• Ensure state GCS bucket: [cyan]gs://{self.config.effective_tfstate_bucket}[/]\n"
                        f"• Connect remote foundation state: [cyan]gs://{foundation_bucket}[/]\n"
                        f"• Generate workspace files in [cyan]terraform/active-workstations/{self.config.workstation_name}/[/]",
                        classes="panel-item",
                    )

                # 4. Terraform-managed resources panel
                with Vertical(classes="review-panel"):
                    yield Label("📦 Terraform-Managed Workstation Resources", classes="panel-title")
                    yield Static(
                        f"• Workstation Config: [cyan]{self.config.workstation_name}-config[/] ([dim]Machine: {self.config.machine_type}, Disk: {self.config.workstation_disk_size}GB[/dim])\n"
                        f"• Workstation Instance: [cyan]{self.config.workstation_name}[/] ([dim]Display: '{self.config.workstation_display_name}'[/dim])\n"
                        f"• IAM Member Binding: [cyan]roles/workstations.user[/] granted to [cyan]{self.config.workstation_user}[/]",
                        classes="panel-item",
                    )

            # Button bar
            with Horizontal(classes="button-bar"):
                yield Button("Back", id="btn-back", variant="default")
                yield Button("Copy Commands", id="btn-copy", variant="default")
                yield Button("Deploy Now", id="btn-deploy", variant="primary")

        yield Footer()

    def _generate_commands(self) -> str:
        """Generate equivalent bash CLI commands for manual provisioning."""
        state_bucket = self.config.effective_tfstate_bucket
        state_project = self.config.effective_tfstate_project
        ws_dir = f"terraform/active-workstations/{self.config.workstation_name}"
        init_cmd = (
            f'terraform init -backend-config="bucket={state_bucket}" -backend-config="prefix={self.config.state_prefix()}"'
            if self.config.tfstate_project
            else f'terraform init -backend-config="bucket={state_bucket}"'
        )
        lines = [
            "# ==========================================================================",
            f"# Workstation Deployment Commands: {self.config.workstation_name}",
            "# ==========================================================================",
            "",
            "# 1. Ensure Workstation Terraform State Bucket",
            f"gcloud storage buckets create gs://{state_bucket} \\",
            f"  --project={state_project} \\",
            f"  --location={self.config.region} \\",
            "  --uniform-bucket-level-access",
            "",
            "# 2. Terraform Initialization & Apply",
            f"mkdir -p {ws_dir}",
            f"cd {ws_dir}",
            init_cmd,
            "terraform validate",
            "terraform apply -auto-approve",
        ]
        return "\n".join(lines)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle review screen buttons."""
        if event.button.id == "btn-back":
            self.app.pop_screen()
        elif event.button.id == "btn-copy":
            try:
                self.app.copy_to_clipboard(self._generate_commands())
                self.notify("Deployment commands copied to clipboard!", severity="information")
            except Exception as exc:
                self.notify(f"Could not copy to clipboard: {exc}", severity="warning")
        elif event.button.id == "btn-deploy":
            self.app.push_screen(WorkstationDeploy(self.config))


# ==============================================================================
# Step 4: Workstation Deploy Screen
# ==============================================================================


class WorkstationDeploy(Screen):
    """Step 4: Execute Terraform files generation, state bucket creation, and streaming apply."""

    DEFAULT_CSS = """
    WorkstationDeploy {
        align: center top;
        background: $background;
    }
    #deploy-container {
        width: 94;
        max-width: 98%;
        height: 1fr;
        margin: 1 1;
        padding: 1 2;
        background: $surface;
        border: solid $primary;
    }
    #deploy-scroll {
        height: 1fr;
    }
    #deploy-title {
        text-style: bold;
        color: $primary;
        text-align: center;
        margin-bottom: 1;
    }
    #deploy-status {
        text-style: bold;
        color: $accent;
        padding: 0 1;
        margin-bottom: 1;
    }
    #deploy-summary {
        border: round $success;
        background: $panel;
        padding: 1 2;
        margin: 1 0;
        height: auto;
    }
    .summary-title {
        text-style: bold;
        color: $success;
        margin-bottom: 1;
    }
    .hidden {
        display: none;
    }
    .button-bar {
        layout: horizontal;
        align: right middle;
        height: auto;
        margin-top: 1;
        padding-top: 1;
        border-top: solid $secondary;
    }
    """

    def __init__(self, config: WorkstationConfig | None = None, id: str | None = None) -> None:
        super().__init__(id=id)
        self.config = config or WorkstationConfig()
        self._deploy_worker: Worker | None = None

    def compose(self) -> ComposeResult:
        yield Header()
        yield StepProgress(
            steps=["Image", "Configure", "Review", "Deploy"],
            current_step=3,
            id="ws-step-progress",
        )
        with Vertical(id="deploy-container"):
            yield Label("🚀 Executing Workstation Deployment", id="deploy-title")
            yield Static("Initializing deployment sequence...", id="deploy-status")

            with VerticalScroll(id="deploy-scroll"):
                # Streaming log widget
                yield TerraformLog(id="deploy-tf-log")

                # Summary card (unhidden after deployment)
                with Vertical(id="deploy-summary", classes="hidden"):
                    yield Label("🎉 Workstation Created Successfully!", classes="summary-title")
                    yield Static("", id="summary-details")

            # Button bar
            with Horizontal(classes="button-bar"):
                yield Button("Cancel", id="btn-cancel", variant="error")
                yield Button("Done", id="btn-done", variant="primary", disabled=True)

        yield Footer()

    def on_mount(self) -> None:
        """Run deployment worker on mount."""
        self._deploy_worker = self.run_worker(
            self._execute_deployment(),
            exclusive=True,
            name="ws_deploy_task",
        )

    async def _execute_deployment(self) -> None:
        """Execute workstation file generation, bucket creation, and terraform apply."""
        log_widget = self.query_one("#deploy-tf-log", TerraformLog)
        status_lbl = self.query_one("#deploy-status", Static)
        cfg = PhaseConfig()
        ws_dir = cfg.repo_root / "terraform" / "active-workstations" / self.config.workstation_name
        tfvars_path = ws_dir / "terraform.tfvars"
        state_bucket = self.config.effective_tfstate_bucket
        state_project = self.config.effective_tfstate_project

        try:
            # ──────────────────────────────────────────────────────────────────
            # Phase 1: Pre-Terraform Preparation
            # ──────────────────────────────────────────────────────────────────
            status_lbl.update("Phase 1/3: Generating Terraform files & State Bucket...")
            log_widget.write_line("[bold cyan]========================================[/bold cyan]")
            log_widget.write_line("[bold cyan]Phase 1: Workspace Generation & Setup[/bold cyan]")
            log_widget.write_line("[bold cyan]========================================[/bold cyan]")

            # 1. Generate TF HCL Files
            log_widget.write_line(f"Generating Terraform configurations in {ws_dir}...")
            generate_workstation_tf_files(
                ws_dir,
                self.config.project_id,
                self.config.tf_sa,
                tfstate_project=self.config.tfstate_project,
            )
            log_widget.write_line("[green]✓ Generated main.tf, variables.tf, provider.tf, backend.tf[/green]")

            # 2. Write terraform.tfvars
            log_widget.write_line(f"Writing variables to {tfvars_path}...")
            cfg.write_tfvars(tfvars_path, self.config.to_tfvars_dict())
            log_widget.write_line("[green]✓ Configuration saved to terraform.tfvars[/green]")

            # 3. Create state GCS bucket
            log_widget.write_line(f"Ensuring state bucket gs://{state_bucket} exists...")
            created = await create_state_bucket(state_project, self.config.region, state_bucket)
            if created:
                log_widget.write_line(f"[green]✓ State bucket gs://{state_bucket} created.[/green]")
            else:
                log_widget.write_line(f"[green]✓ State bucket gs://{state_bucket} verified.[/green]")

            # 4. Authentication credentials
            log_widget.write_line("Configuring Terraform authentication credentials...")
            env_vars = await ensure_adc_or_token(self.config.project_id)
            if env_vars:
                log_widget.write_line("[yellow]Using gcloud OAuth access token for Terraform authentication.[/yellow]")
            else:
                log_widget.write_line("[green]✓ Application Default Credentials (ADC) active.[/green]")

            # ──────────────────────────────────────────────────────────────────
            # Phase 2: Terraform Execution
            # ──────────────────────────────────────────────────────────────────
            status_lbl.update("Phase 2/3: Executing Terraform (init, validate, apply)...")
            log_widget.write_line("\n[bold cyan]========================================[/bold cyan]")
            log_widget.write_line("[bold cyan]Phase 2: Terraform Execution[/bold cyan]")
            log_widget.write_line("[bold cyan]========================================[/bold cyan]")

            # 1. terraform init
            log_widget.write_line("\n[bold cyan]─── Step 1: terraform init ───[/bold cyan]")
            init_args = ["init", f"-backend-config=bucket={state_bucket}"]
            if self.config.tfstate_project:
                init_args.append(f"-backend-config=prefix={self.config.state_prefix()}")
            init_code = await terraform_stream(
                *init_args,
                cwd=ws_dir,
                on_output=log_widget.write_line,
                env=env_vars,
            )
            if init_code != 0:
                raise RuntimeError(f"terraform init failed with exit code {init_code}")

            # 2. terraform validate
            log_widget.write_line("\n[bold cyan]─── Step 2: terraform validate ───[/bold cyan]")
            val_code = await terraform_stream(
                "validate",
                cwd=ws_dir,
                on_output=log_widget.write_line,
                env=env_vars,
            )
            if val_code != 0:
                raise RuntimeError(f"terraform validate failed with exit code {val_code}")

            # 3. terraform apply
            log_widget.write_line("\n[bold cyan]─── Step 3: terraform apply -auto-approve ───[/bold cyan]")
            apply_code = await terraform_stream(
                "apply",
                "-auto-approve",
                cwd=ws_dir,
                on_output=log_widget.write_line,
                env=env_vars,
            )
            if apply_code != 0:
                raise RuntimeError(f"terraform apply failed with exit code {apply_code}")

            # ──────────────────────────────────────────────────────────────────
            # Phase 3: Summary
            # ──────────────────────────────────────────────────────────────────
            status_lbl.update("[green]Phase 3/3: Workstation Ready! 🎉[/green]")
            log_widget.write_line("\n[bold green]========================================[/bold green]")
            log_widget.write_line("[bold green]✅ Workstation Successfully Provisioned![/bold green]")
            log_widget.write_line("[bold green]========================================[/bold green]")

            summary_text = (
                f"[bold]Workstation Name:[/] [cyan]{self.config.workstation_name}[/]\n"
                f"[bold]Display Name:[/]     [cyan]{self.config.workstation_display_name}[/]\n"
                f"[bold]Target Project:[/]   [cyan]{self.config.project_id}[/]\n"
                f"[bold]Region:[/]           [cyan]{self.config.region}[/]\n"
                f"[bold]User Identity:[/]    [cyan]{self.config.workstation_user}[/]\n"
                f"[bold]Machine Type:[/]     [cyan]{self.config.machine_type}[/] ([dim]Disk: {self.config.workstation_disk_size}GB[/dim])\n"
                f"[bold]Container Image:[/]  [cyan]{self.config.workstation_image}[/]\n\n"
                f"[bold green]Access:[/] Connect via Google Cloud Console > Cloud Workstations or ssh."
            )
            self.query_one("#summary-details", Static).update(summary_text)
            self.query_one("#deploy-summary", Vertical).remove_class("hidden")

            # Update buttons
            self.query_one("#btn-cancel", Button).disabled = True
            self.query_one("#btn-done", Button).disabled = False

        except Exception as exc:
            status_lbl.update(f"[bold red]Deployment Failed:[/] {exc}")
            log_widget.write_line(f"\n[bold red]❌ Deployment Error:[/] {exc}")
            self.notify(f"Deployment failed: {exc}", severity="error", timeout=10)
            self.query_one("#btn-cancel", Button).disabled = True
            self.query_one("#btn-done", Button).disabled = False

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button events."""
        if event.button.id == "btn-cancel":
            if self._deploy_worker and not self._deploy_worker.is_finished:
                self._deploy_worker.cancel()
                self.query_one("#deploy-tf-log", TerraformLog).write_line("[yellow]Deployment cancelled by user.[/yellow]")
                self.query_one("#deploy-status", Static).update("[yellow]Deployment Cancelled[/yellow]")
                self.query_one("#btn-cancel", Button).disabled = True
                self.query_one("#btn-done", Button).disabled = False
                self.notify("Deployment worker cancelled.", severity="warning")

        elif event.button.id == "btn-done":
            self._return_to_dashboard()

    def _return_to_dashboard(self) -> None:
        """Pop wizard screens back to the WorkstationDashboard or RoleSelector."""
        from installer.screens.role_selector import RoleSelector
        from installer.screens.workstation.dashboard import WorkstationDashboard

        # Check if WorkstationDashboard is in stack
        dashboard_screen = None
        for s in self.app.screen_stack:
            if isinstance(s, WorkstationDashboard):
                dashboard_screen = s
                break

        if dashboard_screen:
            while self.app.screen is not dashboard_screen and len(self.app.screen_stack) > 1:
                self.app.pop_screen()
            dashboard_screen.refresh_workstations()
        else:
            while len(self.app.screen_stack) > 1 and not isinstance(self.app.screen, RoleSelector):
                self.app.pop_screen()
            if not isinstance(self.app.screen, RoleSelector):
                self.app.push_screen("role_selector")
