"""User Foundation configuration form screen (Step 2 of Phase 2)."""

from dataclasses import dataclass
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
)

from installer.widgets.step_progress import StepProgress


@dataclass
class FoundationConfig:
    """Configuration model for Phase 2 User Foundation flow."""

    project_id: str = ""
    region: str = "europe-west2"
    tf_sa: str = ""  # Resolved automatically in preflight, not user input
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
        return f"{self.project_id}-foundation-tfstate"

    def state_prefix(self, phase: str = "user-foundation") -> str:
        """Prefix inside the bucket."""
        return phase

    def to_tfvars_dict(self) -> dict[str, Any]:
        """Convert configuration to dictionary suitable for terraform.tfvars."""
        data: dict[str, Any] = {
            "project_id": self.project_id,
            "region": self.region,
        }
        if self.tf_sa:
            data["tf_sa"] = self.tf_sa
        return data

    def to_hcl(self) -> str:
        """Format configuration as terraform.tfvars HCL string."""
        lines = [
            f'project_id = "{self.project_id}"',
            f'region = "{self.region}"',
        ]
        if self.tf_sa:
            lines.append(f'tf_sa = "{self.tf_sa}"')
        return "\n".join(lines) + "\n"


REGION_OPTIONS = [
    ("europe-west2 (London)", "europe-west2"),
    ("us-central1 (Iowa)", "us-central1"),
    ("europe-west1 (Belgium)", "europe-west1"),
    ("us-east1 (S. Carolina)", "us-east1"),
    ("asia-southeast1 (Singapore)", "asia-southeast1"),
]


class FoundationConfigure(Screen):
    """User Foundation form screen for project and region settings with resolved SA display."""

    DEFAULT_CSS = """
    FoundationConfigure {
        align: center top;
        background: $background;
    }
    #configure-container {
        width: 86;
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
    .info-card {
        border: round $secondary;
        background: $panel;
        padding: 1;
        margin: 1 0;
        height: auto;
    }
    .info-card-title {
        text-style: bold;
        color: $accent;
        margin-bottom: 0;
    }
    .info-card-content {
        color: $text;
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

    def __init__(self, config: FoundationConfig | None = None, id: str | None = None) -> None:
        super().__init__(id=id)
        self.config = config or FoundationConfig()
        if not self.config.tfstate_project:
            from installer.core.config import PhaseConfig

            admin_cfg = PhaseConfig().read_admin_config() or {}
            if "tfstate_project" in admin_cfg:
                self.config.tfstate_project = str(admin_cfg["tfstate_project"])

    def compose(self) -> ComposeResult:
        yield Header()
        yield StepProgress(
            steps=["Preflight", "Configure", "Review", "Deploy"],
            current_step=1,
            id="foundation-step-progress",
        )
        with Vertical(id="configure-container"):
            yield Label("⚙️ User Foundation Configuration", id="configure-title")

            with VerticalScroll(id="configure-scroll"):
                # Project ID
                yield Label("Target GCP Project ID:", classes="form-label")
                yield Static("The Google Cloud project hosting workstation network and cluster resources.", classes="form-help")
                yield Input(
                    value=self.config.project_id,
                    placeholder="e.g. user-workstations",
                    id="input-project-id",
                )
                yield Static("", id="msg-project-id", classes="validation-msg")

                # Region
                yield Label("GCP Region:", classes="form-label")
                yield Static("Primary region for Cloud Workstations cluster, VPC subnet, and Artifact Registry.", classes="form-help")
                yield Select(
                    options=REGION_OPTIONS,
                    value=self.config.region if self.config.region in [val for _, val in REGION_OPTIONS] else "europe-west2",
                    allow_blank=False,
                    id="select-region",
                )

                # Resolved Service Account Info (Read-only)
                with Vertical(classes="info-card"):
                    yield Label("🔑 Terraform Provisioning Identity", classes="info-card-title")
                    sa_display = (
                        f"• Provisioning SA: [cyan]{self.config.tf_sa}[/]\n"
                        "  [dim]Resolved automatically from Admin Bootstrap via gcloud impersonation.[/dim]"
                        if self.config.tf_sa
                        else (
                            "• Provisioning Identity: [yellow]User ADC Credentials[/yellow]\n"
                            "  [dim]Terraform Provisioner SA not found or inaccessible; falling back to active user credentials.[/dim]"
                        )
                    )
                    yield Static(sa_display, id="label-tf-sa-info", classes="info-card-content")

            # Button bar
            with Horizontal(classes="button-bar"):
                yield Button("Back", id="btn-back", variant="default")
                yield Button("Next: Review", id="btn-next", variant="primary")

        yield Footer()

    def on_input_changed(self, event: Input.Changed) -> None:
        """Handle real-time input change validations."""
        if event.input.id == "input-project-id":
            val = event.value.strip()
            msg_label = self.query_one("#msg-project-id", Static)
            if not val:
                msg_label.update("[red]Project ID is required.[/red]")
            else:
                msg_label.update("")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button press events."""
        if event.button.id == "btn-back":
            self.app.pop_screen()
        elif event.button.id == "btn-next":
            self._submit()

    def _submit(self) -> None:
        """Validate form fields and push FoundationReview screen."""
        project_id = self.query_one("#input-project-id", Input).value.strip()
        if not project_id:
            self.notify("Project ID cannot be empty.", severity="error")
            self.query_one("#input-project-id", Input).focus()
            return

        region_val = self.query_one("#select-region", Select).value
        if not region_val or region_val is Select.BLANK:
            region_val = "europe-west2"

        self.config.project_id = project_id
        self.config.region = str(region_val)

        # Lazy import to avoid circular dependencies
        from installer.screens.foundation.review import FoundationReview

        self.app.push_screen(FoundationReview(self.config))
