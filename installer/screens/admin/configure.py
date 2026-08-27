"""Admin Bootstrap configuration form screen (Step 2 of Phase 1)."""

from dataclasses import dataclass
import shutil
from typing import Any

from textual.app import ComposeResult
from textual.containers import Container, Horizontal, Vertical, VerticalScroll
from textual.screen import Screen
from textual.widgets import (
    Button,
    Footer,
    Header,
    Input,
    Label,
    Select,
    Static,
    Switch,
)

from installer.core.config import PhaseConfig
from installer.core.gcloud import gcloud_json
from installer.core.validation import validate_argolis_email
from installer.widgets.step_progress import StepProgress


@dataclass
class AdminConfig:
    """Configuration model for Phase 1 Admin Bootstrap flow."""

    project_id: str = ""
    region: str = "europe-west2"
    workstation_user: str = ""
    enable_vpc_sc: bool = False
    organization_id: str = ""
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
        return f"{self.project_id}-tfstate"

    def state_prefix(self, phase: str = "admin-bootstrap") -> str:
        """Prefix inside the bucket."""
        return phase

    def to_tfvars_dict(self) -> dict[str, Any]:
        """Convert configuration to dictionary suitable for terraform.tfvars."""
        data: dict[str, Any] = {
            "project_id": self.project_id,
            "region": self.region,
            "workstation_user": self.workstation_user,
            "enable_vpc_sc": self.enable_vpc_sc,
        }
        if self.tfstate_project:
            data["tfstate_project"] = self.tfstate_project
        if self.enable_vpc_sc and self.organization_id:
            data["organization_id"] = self.organization_id
        return data

    def to_hcl(self) -> str:
        """Format configuration as terraform.tfvars HCL string."""
        lines = [
            f'project_id = "{self.project_id}"',
            f'region = "{self.region}"',
            f'workstation_user = "{self.workstation_user}"',
            f'enable_vpc_sc = {"true" if self.enable_vpc_sc else "false"}',
        ]
        if self.tfstate_project:
            lines.append(f'tfstate_project = "{self.tfstate_project}"')
        if self.enable_vpc_sc and self.organization_id:
            lines.append(f'organization_id = "{self.organization_id}"')
        return "\n".join(lines) + "\n"


REGION_OPTIONS = [
    ("europe-west2 (London)", "europe-west2"),
    ("us-central1 (Iowa)", "us-central1"),
    ("europe-west1 (Belgium)", "europe-west1"),
    ("us-east1 (S. Carolina)", "us-east1"),
    ("asia-southeast1 (Singapore)", "asia-southeast1"),
]


class AdminConfigure(Screen):
    """Admin Bootstrap form screen for project, region, user, and VPC-SC settings."""

    DEFAULT_CSS = """
    AdminConfigure {
        align: center top;
        background: $background;
    }
    #configure-container {
        width: 84;
        max-width: 95%;
        height: 1fr;
        margin: 1 2;
        padding: 1 2;
        background: $surface;
        border: solid $error;
        background: $error 8%;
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
    .vpc-sc-row {
        layout: horizontal;
        height: auto;
        align: left middle;
        margin-top: 1;
        margin-bottom: 1;
    }
    .vpc-sc-label {
        width: 1fr;
        text-style: bold;
    }
    #container-org {
        height: auto;
        border-left: solid $accent;
        padding-left: 1;
        margin-top: 1;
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
    #admin-step-progress {
        color: $error;
    }
    """

    def __init__(self, config: AdminConfig | None = None, id: str | None = None) -> None:
        super().__init__(id=id)
        self.config = config or AdminConfig()
        self._orgs_loaded = False

    def compose(self) -> ComposeResult:
        yield Header()
        yield StepProgress(
            steps=["Preflight", "Configure", "Review", "Deploy"],
            current_step=1,
            id="admin-step-progress",
        )
        with Vertical(id="configure-container"):
            yield Label("⚙️ Admin Bootstrap Configuration", id="configure-title")

            with VerticalScroll(id="configure-scroll"):
                # Project ID
                yield Label("Target GCP Project ID:", classes="form-label")
                yield Static("Select from available projects or enter manually below.", classes="form-help")
                yield Select(
                    options=[],
                    prompt="Loading projects...",
                    allow_blank=True,
                    id="select-project-id",
                )
                yield Input(
                    value=self.config.project_id,
                    placeholder="Or enter project ID manually",
                    id="input-project-id",
                )
                yield Static("", id="msg-project-id", classes="validation-msg")

                # TF State Project
                yield Label("TF State Project (optional):", classes="form-label")
                yield Static("Separate project for Terraform state buckets. Leave empty to use resource project.", classes="form-help")
                yield Select(
                    options=[],
                    prompt="Loading projects...",
                    allow_blank=True,
                    id="select-tfstate-project",
                )
                yield Input(
                    value=self.config.tfstate_project,
                    placeholder="Or enter tfstate project ID manually (optional)",
                    id="input-tfstate-project",
                )
                yield Static("", id="msg-tfstate-project", classes="validation-msg")

                # Region
                yield Label("GCP Region:", classes="form-label")
                yield Static("Primary region for Cloud Workstations clusters and state storage.", classes="form-help")
                yield Select(
                    options=REGION_OPTIONS,
                    value=self.config.region if self.config.region in [val for _, val in REGION_OPTIONS] else "europe-west2",
                    allow_blank=False,
                    id="select-region",
                )

                # Workstation User Email
                yield Label("Workstation Tenant User Email:", classes="form-label")
                yield Static("Argolis identity granted access to create and manage workstations.", classes="form-help")
                yield Input(
                    value=self.config.workstation_user,
                    placeholder="user@gcp.altostrat.com",
                    id="input-workstation-user",
                )
                yield Static("", id="msg-user-error", classes="validation-msg")

                # VPC Service Controls Toggle
                with Horizontal(classes="vpc-sc-row"):
                    yield Label("Enable VPC Service Controls (Vertex AI / Perimeter):", classes="vpc-sc-label")
                    yield Switch(value=self.config.enable_vpc_sc, id="switch-vpc-sc")

                # Organization Container (conditionally shown)
                org_classes = "" if self.config.enable_vpc_sc else "hidden"
                with Vertical(id="container-org", classes=org_classes):
                    yield Label("GCP Organization:", classes="form-label")
                    yield Static("Required for Access Context Manager org-level policies.", classes="form-help")
                    yield Select(
                        options=[],
                        prompt="Fetching organizations...",
                        id="select-org",
                        classes="hidden",
                    )
                    yield Input(
                        value=self.config.organization_id,
                        placeholder="organizations/123456789",
                        id="input-org",
                    )
                    yield Static("", id="msg-org", classes="validation-msg")

            # Button bar
            with Horizontal(classes="button-bar"):
                yield Button("Back", id="btn-back", variant="default")
                yield Button("Next: Review", id="btn-next", variant="primary")

        yield Footer()

    def on_mount(self) -> None:
        """Initialize form values and check validation status."""
        # Validate initial workstation user value if populated
        if self.config.workstation_user:
            is_valid, err = validate_argolis_email(self.config.workstation_user)
            msg_label = self.query_one("#msg-user-error", Static)
            if is_valid:
                msg_label.update("[green]✓ Valid Argolis identity[/green]")
            else:
                msg_label.update(f"[red]{err}[/red]")

        # If VPC-SC is enabled on mount, trigger org listing
        if self.config.enable_vpc_sc:
            self.run_worker(self._load_organizations(), exclusive=True, name="load_orgs")

        # Load available GCP projects
        self.run_worker(self._load_projects(), name="load_projects")

    async def _load_projects(self) -> None:
        """Fetch available GCP projects and populate the Select widgets."""
        try:
            projects = await gcloud_json("projects", "list", "--sort-by=projectId")
            if projects and isinstance(projects, list):
                options = [(f"{p.get('projectId', '')} ({p.get('name', '')})", p.get("projectId", "")) for p in projects if p.get("projectId")]

                # Populate resource project selector
                select = self.query_one("#select-project-id", Select)
                select.set_options(options)
                if self.config.project_id:
                    for _, val in options:
                        if val == self.config.project_id:
                            select.value = self.config.project_id
                            break
                select.prompt = "Select a project..."

                # Populate tfstate project selector
                tfstate_select = self.query_one("#select-tfstate-project", Select)
                tfstate_select.set_options(options)
                if self.config.tfstate_project:
                    for _, val in options:
                        if val == self.config.tfstate_project:
                            tfstate_select.value = self.config.tfstate_project
                            break
                tfstate_select.prompt = "Select a project (or leave empty)..."
            else:
                for sel_id in ("#select-project-id", "#select-tfstate-project"):
                    self.query_one(sel_id, Select).prompt = "No projects found — enter manually below"
        except Exception:
            for sel_id in ("#select-project-id", "#select-tfstate-project"):
                self.query_one(sel_id, Select).prompt = "Could not load projects — enter manually below"

    def on_select_changed(self, event: Select.Changed) -> None:
        """Sync Select dropdown changes to the manual Input field."""
        if event.select.id == "select-project-id":
            if event.value and event.value != Select.BLANK:
                self.query_one("#input-project-id", Input).value = str(event.value)
                self.query_one("#msg-project-id", Static).update(
                    f"[green]✓ Selected: {event.value}[/green]"
                )
        elif event.select.id == "select-tfstate-project":
            if event.value and event.value != Select.BLANK:
                self.query_one("#input-tfstate-project", Input).value = str(event.value)
                self.query_one("#msg-tfstate-project", Static).update(
                    f"[green]✓ TF state in: {event.value}[/green]"
                )

    def on_input_changed(self, event: Input.Changed) -> None:
        """Handle real-time input change validations."""
        if event.input.id == "input-workstation-user":
            val = event.value.strip()
            msg_label = self.query_one("#msg-user-error", Static)
            if not val:
                msg_label.update("[red]Workstation user email is required.[/red]")
            else:
                is_valid, err = validate_argolis_email(val)
                if is_valid:
                    msg_label.update("[green]✓ Valid Argolis identity[/green]")
                else:
                    msg_label.update(f"[red]{err}[/red]")

        elif event.input.id == "input-project-id":
            val = event.value.strip()
            msg_label = self.query_one("#msg-project-id", Static)
            if not val:
                msg_label.update("[red]Project ID is required.[/red]")
            else:
                msg_label.update("")

    def on_switch_changed(self, event: Switch.Changed) -> None:
        """Toggle organization container visibility when VPC-SC switch toggles."""
        if event.switch.id == "switch-vpc-sc":
            org_container = self.query_one("#container-org", Vertical)
            if event.value:
                org_container.remove_class("hidden")
                if not self._orgs_loaded:
                    self.run_worker(self._load_organizations(), exclusive=True, name="load_orgs")
            else:
                org_container.add_class("hidden")

    async def _load_organizations(self) -> None:
        """Fetch organizations via gcloud organizations list."""
        select_org = self.query_one("#select-org", Select)
        input_org = self.query_one("#input-org", Input)
        msg_org = self.query_one("#msg-org", Static)

        if not shutil.which("gcloud"):
            self._show_manual_org_input("gcloud not available; please enter Organization ID manually.")
            return

        try:
            raw_orgs = await gcloud_json("organizations", "list")
            self._orgs_loaded = True

            if isinstance(raw_orgs, list) and len(raw_orgs) > 0:
                options: list[tuple[str, str]] = []
                for item in raw_orgs:
                    name = item.get("name", "")
                    display = item.get("displayName", name)
                    options.append((f"{display} ({name})", name))

                select_org.set_options(options)
                select_org.remove_class("hidden")
                input_org.add_class("hidden")
                msg_org.update("")

                # Select default or match existing
                if self.config.organization_id:
                    for _, opt_val in options:
                        if opt_val == self.config.organization_id:
                            select_org.value = opt_val
                            break
                elif len(options) == 1:
                    select_org.value = options[0][1]
            else:
                self._show_manual_org_input("No organizations found; please enter Organization ID manually.")

        except Exception as exc:
            self._show_manual_org_input(f"Could not retrieve organizations ({exc}). Enter manually.")

    def _show_manual_org_input(self, msg: str = "") -> None:
        """Fallback to manual input for organization ID."""
        try:
            select_org = self.query_one("#select-org", Select)
            input_org = self.query_one("#input-org", Input)
            msg_org = self.query_one("#msg-org", Static)

            select_org.add_class("hidden")
            input_org.remove_class("hidden")
            if msg:
                msg_org.update(f"[dim]{msg}[/dim]")
        except Exception:
            pass

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button press events."""
        if event.button.id == "btn-back":
            self.app.pop_screen()
        elif event.button.id == "btn-next":
            self._submit()

    def _submit(self) -> None:
        """Validate form fields and push AdminReview screen."""
        # 1. Project ID
        project_id = self.query_one("#input-project-id", Input).value.strip()
        if not project_id:
            self.notify("Project ID cannot be empty.", severity="error")
            self.query_one("#input-project-id", Input).focus()
            return

        # 1b. TF State Project (optional)
        tfstate_project = self.query_one("#input-tfstate-project", Input).value.strip()

        # 2. Region
        region_val = self.query_one("#select-region", Select).value
        if not region_val or region_val is Select.BLANK:
            region_val = "europe-west2"

        # 3. Workstation User
        user_email = self.query_one("#input-workstation-user", Input).value.strip()
        is_valid, err = validate_argolis_email(user_email)
        if not is_valid:
            self.notify(f"Invalid user email: {err}", severity="error")
            self.query_one("#input-workstation-user", Input).focus()
            return

        # 4. VPC-SC & Organization
        enable_vpc_sc = self.query_one("#switch-vpc-sc", Switch).value
        organization_id = ""
        if enable_vpc_sc:
            select_org = self.query_one("#select-org", Select)
            input_org = self.query_one("#input-org", Input)

            if not select_org.has_class("hidden") and select_org.value and select_org.value is not Select.BLANK:
                organization_id = str(select_org.value).strip()
            else:
                organization_id = input_org.value.strip()

            if not organization_id:
                self.notify("Organization ID is required when VPC Service Controls is enabled.", severity="error")
                if not input_org.has_class("hidden"):
                    input_org.focus()
                else:
                    select_org.focus()
                return

            # Normalize organization_id to ensure 'organizations/' prefix
            clean_org = organization_id.replace("organizations/", "").strip()
            organization_id = f"organizations/{clean_org}"

        # Update config model
        self.config.project_id = project_id
        self.config.tfstate_project = tfstate_project
        self.config.region = str(region_val)
        self.config.workstation_user = user_email
        self.config.enable_vpc_sc = enable_vpc_sc
        self.config.organization_id = organization_id

        # Lazy import to avoid circular dependencies
        from installer.screens.admin.review import AdminReview

        self.app.push_screen(AdminReview(self.config))
