"""User Foundation review and plan verification screen (Step 3 of Phase 2)."""

from rich.syntax import Syntax
from textual.app import ComposeResult
from textual.containers import Container, Horizontal, Vertical, VerticalScroll
from textual.screen import Screen
from textual.widgets import Button, Footer, Header, Label, Static

# Compatibility shim for upstream TfvarsPreview widget bug in WO1
if not hasattr(Syntax, "get_theme_names"):
    Syntax.get_theme_names = staticmethod(lambda: ["terraform", "hcl", "github-dark"])  # type: ignore

from installer.screens.foundation.configure import FoundationConfig
from installer.widgets.step_progress import StepProgress
from installer.widgets.tfvars_preview import TfvarsPreview


class FoundationReview(Screen):
    """Review screen displaying generated tfvars, gcloud pre-actions, and Terraform resource summary."""

    DEFAULT_CSS = """
    FoundationReview {
        align: center top;
        background: $background;
    }
    #review-container {
        width: 86;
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

    def __init__(self, config: FoundationConfig, id: str | None = None) -> None:
        super().__init__(id=id)
        self.config = config

    def compose(self) -> ComposeResult:
        yield Header()
        yield StepProgress(
            steps=["Preflight", "Configure", "Review", "Deploy"],
            current_step=2,
            id="foundation-step-progress",
        )
        with Vertical(id="review-container"):
            yield Label("📋 Review Foundation Configuration", id="review-title")
            yield Static(
                "Verify the Terraform variable definitions, pre-provisioning operations, "
                "and resources to be created before applying.",
                id="review-subtitle",
            )

            with VerticalScroll(id="review-scroll"):
                # 1. tfvars preview
                yield TfvarsPreview(
                    content=self.config.to_hcl(),
                    file_path="terraform/user-foundation/terraform.tfvars",
                    id="foundation-tfvars-preview",
                )

                # 2. Pre-Terraform actions panel
                with Vertical(classes="review-panel"):
                    yield Label("⚙️ Pre-Terraform Actions (GCP / gcloud)", classes="panel-title")
                    auth_desc = (
                        f"• Impersonate SA: [cyan]{self.config.tf_sa}[/]\n"
                        if self.config.tf_sa
                        else "• Authentication: [yellow]Application Default Credentials (ADC) fallback[/yellow]\n"
                    )
                    yield Static(
                        f"• Target GCP Project: [cyan]{self.config.project_id}[/]\n"
                        f"• Set active gcloud project to [cyan]{self.config.project_id}[/]\n"
                        "• Enable required GCP APIs:\n"
                        "    [dim]iam.googleapis.com, artifactregistry.googleapis.com, workstations.googleapis.com, storage.googleapis.com, compute.googleapis.com[/dim]\n"
                        f"• Ensure Terraform state GCS bucket: [cyan]gs://{self.config.effective_tfstate_bucket}[/] ([dim]region: {self.config.region}[/dim])\n"
                        + auth_desc,
                        classes="panel-item",
                    )

                # 3. Terraform-managed resources panel
                with Vertical(classes="review-panel"):
                    yield Label("📦 Terraform-Managed Resources", classes="panel-title")
                    yield Static(
                        "• VPC Network: [cyan]workstation-vpc[/] (custom subnet mode, auto-create subnets disabled)\n"
                        "• Subnet: [cyan]workstation-subnet[/] (10.0.0.0/24, Private Google Access enabled)\n"
                        "• Cloud Router & Cloud NAT: [cyan]workstation-router[/], [cyan]workstation-nat[/] (outbound Internet egress)\n"
                        "• Artifact Registry Repository: [cyan]workstation-images[/] (Docker format, regional)\n"
                        "• Workstation Cluster: [cyan]my-workstation-cluster[/] (in workstation-subnet)\n"
                        "• VPC-SC Service Perimeter (configured if enabled in Admin Bootstrap)",
                        classes="panel-item",
                    )

            # Button bar
            with Horizontal(classes="button-bar"):
                yield Button("Back", id="btn-back", variant="default")
                yield Button("Copy Commands", id="btn-copy", variant="default")
                yield Button("Deploy Now", id="btn-deploy", variant="primary")

        yield Footer()

    def _generate_commands(self) -> str:
        """Generate bash CLI commands matching this deployment for manual execution."""
        lines = [
            "# ==========================================================================",
            "# User Foundation Deployment Commands",
            "# ==========================================================================",
            "",
            "# 1. Project and API Initialization",
            f"gcloud config set project {self.config.project_id}",
            "gcloud services enable \\",
            "  iam.googleapis.com \\",
            "  artifactregistry.googleapis.com \\",
            "  workstations.googleapis.com \\",
            "  storage.googleapis.com \\",
            "  compute.googleapis.com \\",
            f"  --project={self.config.project_id}",
            "",
            "# 2. Terraform State Storage",
            f"gcloud storage buckets create gs://{self.config.effective_tfstate_bucket} \\",
            f"  --project={self.config.effective_tfstate_project} \\",
            f"  --location={self.config.region} \\",
            "  --uniform-bucket-level-access",
            "",
            "# 3. Terraform Execution",
            "cd terraform/user-foundation",
            f'terraform init -backend-config="bucket={self.config.effective_tfstate_bucket}"',
            "terraform validate",
            "terraform apply -auto-approve",
        ]
        return "\n".join(lines)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button press events."""
        if event.button.id == "btn-back":
            self.app.pop_screen()

        elif event.button.id == "btn-copy":
            commands = self._generate_commands()
            try:
                self.app.copy_to_clipboard(commands)
                self.notify("CLI commands copied to clipboard!", severity="information")
            except Exception as exc:
                self.notify(f"Could not copy to clipboard: {exc}", severity="warning")

        elif event.button.id == "btn-deploy":
            # Lazy import to avoid circular dependencies
            from installer.screens.foundation.deploy import FoundationDeploy

            self.app.push_screen(FoundationDeploy(self.config))
