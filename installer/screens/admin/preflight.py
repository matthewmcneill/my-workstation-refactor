"""Admin Bootstrap preflight check screen (Step 1 of Phase 1)."""

import shutil

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import Screen
from textual.widgets import Button, Footer, Header, Label, Static

from installer.core.config import PhaseConfig
from installer.core.gcloud import check_auth, gcloud
from installer.core.terraform import check_terraform_installed
from installer.core.validation import validate_argolis_email
from installer.widgets.preflight_panel import PreflightPanel
from installer.widgets.step_progress import StepProgress


class AdminPreflight(Screen):
    """Preflight screen — checks CLI tools and auth only, not configuration."""

    DEFAULT_CSS = """
    AdminPreflight {
        align: center top;
        background: $background;
    }
    #preflight-container {
        width: 84;
        max-width: 95%;
        height: 1fr;
        margin: 1 2;
        padding: 1 2;
        background: $surface;
        border: solid $error;
        background: $error 8%;
    }
    #preflight-scroll {
        height: 1fr;
    }
    #preflight-title {
        text-style: bold;
        color: $primary;
        text-align: center;
        margin-bottom: 1;
    }
    #preflight-description {
        color: $text-muted;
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
    #admin-step-progress {
        color: $error;
    }
    """

    def __init__(self, id: str | None = None) -> None:
        super().__init__(id=id)
        self.panel = PreflightPanel(title="Phase 1: Admin Bootstrap Prerequisites", id="admin-preflight-panel")
        self.detected_email: str = ""
        self.detected_region: str = "europe-west2"

    def compose(self) -> ComposeResult:
        yield Header()
        yield StepProgress(
            steps=["Preflight", "Configure", "Review", "Deploy"],
            current_step=0,
            id="admin-step-progress",
        )
        with Vertical(id="preflight-container"):
            yield Label("🔍 Admin Bootstrap Preflight Checks", id="preflight-title")
            yield Static(
                "Checking that the required CLI tools and an active Argolis identity "
                "are present before proceeding to configuration.",
                id="preflight-description",
            )
            with VerticalScroll(id="preflight-scroll"):
                yield self.panel
            with Horizontal(classes="button-bar"):
                yield Button("Cancel", id="btn-cancel", variant="default")
                yield Button("Re-run Checks", id="btn-rerun", variant="default")
                yield Button("Continue to Configure →", id="btn-continue", variant="primary", disabled=True)

        yield Footer()

    def on_mount(self) -> None:
        """Initialize checklist items and trigger background verification worker."""
        self._init_checks()
        self.run_worker(self._run_all_checks(), exclusive=True, name="run_preflight_checks")

    def _init_checks(self) -> None:
        """Set up initial pending check items — CLI tools and auth only."""
        self.panel.set_checks([
            {"key": "gcloud",    "label": "Google Cloud SDK (gcloud) installed", "status": "pending"},
            {"key": "terraform", "label": "Terraform CLI installed",              "status": "pending"},
            {"key": "auth",      "label": "Google Cloud authentication active",   "status": "pending"},
            {"key": "argolis",   "label": "Argolis identity validated",           "status": "pending"},
        ])

    async def _run_all_checks(self) -> None:
        """Run the 4 prerequisite checks: gcloud, terraform, auth, argolis domain."""
        cfg = PhaseConfig()

        # 1. gcloud
        self.panel.update_check("gcloud", "running", "Checking gcloud binary in PATH...")
        gcloud_bin = shutil.which("gcloud")
        if not gcloud_bin:
            self.panel.update_check("gcloud", "fail", "gcloud not found in PATH")
        else:
            try:
                ver_raw = await gcloud("version")
                ver_line = ver_raw.splitlines()[0] if ver_raw else "Installed"
                self.panel.update_check("gcloud", "pass", ver_line)
            except Exception:
                self.panel.update_check("gcloud", "pass", "Installed")

        # 2. Terraform
        self.panel.update_check("terraform", "running", "Checking terraform binary...")
        tf_installed, tf_version = check_terraform_installed()
        if tf_installed:
            self.panel.update_check("terraform", "pass", tf_version or "Installed")
        else:
            self.panel.update_check("terraform", "fail", "terraform not found in PATH")

        # 3. Auth
        self.panel.update_check("auth", "running", "Checking active gcloud credentials...")
        email, _ = await check_auth()
        if email:
            self.detected_email = email
            self.panel.update_check("auth", "pass", email)
        else:
            self.panel.update_check("auth", "fail", "Not logged in — run: gcloud auth login")

        # 4. Argolis domain
        self.panel.update_check("argolis", "running", "Validating Argolis domain...")
        if email:
            is_valid, msg = validate_argolis_email(email)
            if is_valid:
                domain = email.split("@")[-1]
                self.panel.update_check("argolis", "pass", f"Valid domain (@{domain})")
            else:
                self.panel.update_check("argolis", "fail", msg)
        else:
            self.panel.update_check("argolis", "fail", "No active identity to validate")

        # Capture region hint for Configure
        self.detected_region = cfg.detect_region()

        # Unlock Continue unless there are hard failures
        self.query_one("#btn-continue", Button).disabled = self.panel.has_failures()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "btn-cancel":
            self.app.pop_screen()
        elif event.button.id == "btn-rerun":
            self._init_checks()
            self.query_one("#btn-continue", Button).disabled = True
            self.run_worker(self._run_all_checks(), exclusive=True, name="run_preflight_checks")
        elif event.button.id == "btn-continue":
            self._proceed_to_configure()

    def _proceed_to_configure(self) -> None:
        """Push AdminConfigure, seeding from saved tfvars if they exist."""
        from installer.screens.admin.configure import AdminConfig, AdminConfigure

        cfg = PhaseConfig()
        saved = cfg.read_admin_config() or {}

        config = AdminConfig(
            # Leave project blank if not saved — user picks from dropdown
            project_id=str(saved.get("project_id", "")),
            region=str(saved.get("region", self.detected_region)),
            # Pre-fill workstation user from the authenticated identity
            workstation_user=str(saved.get("workstation_user", self.detected_email)),
            enable_vpc_sc=bool(saved.get("enable_vpc_sc", False)),
            organization_id=str(saved.get("organization_id", "")),
            tfstate_project=str(saved.get("tfstate_project", "")),
        )

        self.app.push_screen(AdminConfigure(config))
