"""Admin Bootstrap review and plan verification screen (Step 3 of Phase 1)."""

from rich.syntax import Syntax
from textual.app import ComposeResult
from textual.containers import Container, Horizontal, Vertical, VerticalScroll
from textual.screen import Screen
from textual.widgets import Button, Footer, Header, Label, Static

# Compatibility shim for upstream TfvarsPreview widget bug in WO1
if not hasattr(Syntax, "get_theme_names"):
    Syntax.get_theme_names = staticmethod(lambda: ["terraform", "hcl", "github-dark"])  # type: ignore

from installer.screens.admin.configure import AdminConfig
from installer.widgets.step_progress import StepProgress
from installer.widgets.tfvars_preview import TfvarsPreview


class AdminReview(Screen):
    """Review screen displaying generated tfvars, gcloud pre-actions, and Terraform plan summary."""

    DEFAULT_CSS = """
    AdminReview {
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
        border: solid $error;
        background: $error 8%;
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
    #admin-step-progress {
        color: $error;
    }
    """

    def __init__(self, config: AdminConfig, id: str | None = None) -> None:
        super().__init__(id=id)
        self.config = config

    def compose(self) -> ComposeResult:
        yield Header()
        yield StepProgress(
            steps=["Preflight", "Configure", "Review", "Deploy"],
            current_step=2,
            id="admin-step-progress",
        )
        with Vertical(id="review-container"):
            yield Label("📋 Review Deployment Configuration", id="review-title")
            yield Static(
                "Verify the Terraform variable definitions, pre-provisioning operations, "
                "and resources to be created before applying.",
                id="review-subtitle",
            )

            with VerticalScroll(id="review-scroll"):
                # 1. tfvars preview
                yield TfvarsPreview(
                    content=self.config.to_hcl(),
                    file_path="terraform/admin-bootstrap/terraform.tfvars",
                    id="admin-tfvars-preview",
                )

                # 2. Pre-Terraform actions panel
                with Vertical(classes="review-panel"):
                    yield Label("⚙️ Pre-Terraform Actions (GCP / gcloud)", classes="panel-title")
                    yield Static(
                        f"• Target GCP Project: [cyan]{self.config.project_id}[/] (verify or create)\n"
                        f"• Set active gcloud project to [cyan]{self.config.project_id}[/]\n"
                        "• Enable core GCP APIs:\n"
                        "    [dim]serviceusage, cloudresourcemanager, storage, secretmanager, cloudbuild, accesscontextmanager[/dim]\n"
                        f"• Ensure Terraform state GCS bucket: [cyan]gs://{self.config.effective_tfstate_bucket}[/] ([dim]region: {self.config.region}[/dim])\n"
                        "• Verify Application Default Credentials (ADC) or configure OAuth access token fallback\n"
                        + (
                            f"• Grant org-level [cyan]roles/accesscontextmanager.policyAdmin[/] on [cyan]{self.config.organization_id}[/]\n"
                            if self.config.enable_vpc_sc
                            else ""
                        ),
                        classes="panel-item",
                    )

                # 3. Terraform-managed resources panel
                with Vertical(classes="review-panel"):
                    yield Label("📦 Terraform-Managed Resources", classes="panel-title")
                    yield Static(
                        "• Service Accounts (4):\n"
                        "    - [cyan]my-workstation-sa[/] (workstation host runtime identity)\n"
                        "    - [cyan]my-workstation-cloudbuild-sa[/] (custom image builder identity)\n"
                        "    - [cyan]terraform-provisioner-sa[/] (least-privilege Terraform runner identity)\n"
                        "    - [cyan]my-workstation-scheduler-sa[/] (workstation schedule auto-stop/start)\n"
                        f"• IAM Role Bindings granted to tenant user: [cyan]{self.config.workstation_user}[/]\n"
                        "• Secret Manager Secret: [cyan]github-pat-secret[/] (empty placeholder for CI/CD)\n"
                        "• Additional required GCP Service APIs\n"
                        + (
                            f"• Access Context Manager access policy & perimeter configuration ([cyan]{self.config.organization_id}[/])\n"
                            if self.config.enable_vpc_sc
                            else ""
                        ),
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
            "# Admin Bootstrap Deployment Commands",
            "# ==========================================================================",
            "",
            "# 1. Project and API Initialization",
            f"gcloud config set project {self.config.project_id}",
            "gcloud services enable \\",
            "  serviceusage.googleapis.com \\",
            "  cloudresourcemanager.googleapis.com \\",
            "  storage.googleapis.com \\",
            "  secretmanager.googleapis.com \\",
            "  cloudbuild.googleapis.com \\",
            "  accesscontextmanager.googleapis.com \\",
            f"  --project={self.config.project_id}",
            "",
            "# 2. Terraform State Storage",
            f"gcloud storage buckets create gs://{self.config.effective_tfstate_bucket} \\",
            f"  --project={self.config.effective_tfstate_project} \\",
            f"  --location={self.config.region} \\",
            "  --uniform-bucket-level-access",
        ]

        if self.config.enable_vpc_sc and self.config.organization_id:
            org_num = self.config.organization_id.replace("organizations/", "").strip()
            lines.extend([
                "",
                "# 3. VPC Service Controls Org IAM",
                f"gcloud organizations add-iam-policy-binding {org_num} \\",
                f'  --member="user:{self.config.workstation_user}" \\',
                '  --role="roles/accesscontextmanager.policyAdmin"',
            ])

        lines.extend([
            "",
            "# 4. Terraform Execution",
            "cd terraform/admin-bootstrap",
            f'terraform init -backend-config="bucket={self.config.effective_tfstate_bucket}"',
            "terraform validate",
            "terraform apply -auto-approve",
        ])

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
            from installer.screens.admin.deploy import AdminDeploy

            self.app.push_screen(AdminDeploy(self.config))
