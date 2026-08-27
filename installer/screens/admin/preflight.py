"""Admin Bootstrap preflight check screen (Step 1 of Phase 1)."""

import shutil
from typing import Any

from textual.app import ComposeResult
from textual.containers import Container, Horizontal, Vertical
from textual.screen import Screen
from textual.widgets import Button, Footer, Header, Label, Static

from installer.core.config import PhaseConfig
from installer.core.gcloud import check_auth, gcloud
from installer.core.terraform import check_terraform_installed
from installer.core.validation import validate_argolis_email
from installer.widgets.preflight_panel import PreflightPanel
from installer.widgets.step_progress import StepProgress


class AdminPreflight(Screen):
    """Preflight validation screen checking CLI tools, auth, and Argolis requirements."""

    DEFAULT_CSS = """
    AdminPreflight {
        align: center top;
        background: $background;
    }
    #preflight-container {
        width: 84;
        max-width: 95%;
        height: auto;
        margin: 1 2;
        padding: 1 2;
        background: $surface;
        border: solid $primary;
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
    """

    def __init__(self, id: str | None = None) -> None:
        super().__init__(id=id)
        self.panel = PreflightPanel(title="Phase 1: Admin Bootstrap Prerequisites", id="admin-preflight-panel")
        self.detected_email: str = ""
        self.detected_project: str = ""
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
                "Verifying Google Cloud SDK, Terraform CLI, authentication credentials, "
                "and environment settings before provisioning admin bootstrap resources.",
                id="preflight-description",
            )
            yield self.panel
            with Horizontal(classes="button-bar"):
                yield Button("Cancel", id="btn-cancel", variant="default")
                yield Button("Re-run Checks", id="btn-rerun", variant="default")
                yield Button("Continue", id="btn-continue", variant="primary", disabled=True)

        yield Footer()

    def on_mount(self) -> None:
        """Initialize checklist items and trigger background verification worker."""
        self._init_checks()
        self.run_worker(self._run_all_checks(), exclusive=True, name="run_preflight_checks")

    def _init_checks(self) -> None:
        """Set up initial pending check items in the PreflightPanel."""
        self.panel.set_checks([
            {"key": "gcloud", "label": "Google Cloud SDK (gcloud) installed", "status": "pending"},
            {"key": "terraform", "label": "Terraform CLI installed", "status": "pending"},
            {"key": "auth", "label": "Google Cloud authentication active", "status": "pending"},
            {"key": "argolis", "label": "Argolis identity validated", "status": "pending"},
            {"key": "project", "label": "Target GCP project detected / accessible", "status": "pending"},
        ])

    async def _run_all_checks(self) -> None:
        """Execute all 5 preflight verification checks sequentially."""
        cfg = PhaseConfig()

        # 1. Check gcloud installed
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

        # 2. Check Terraform installed
        self.panel.update_check("terraform", "running", "Checking terraform binary...")
        tf_installed, tf_version = check_terraform_installed()
        if tf_installed:
            self.panel.update_check("terraform", "pass", tf_version or "Installed")
        else:
            self.panel.update_check("terraform", "fail", "terraform not found in PATH")

        # 3. Check Google Cloud Authentication
        self.panel.update_check("auth", "running", "Checking active gcloud credentials...")
        email, is_argolis = await check_auth()
        if email:
            self.detected_email = email
            self.panel.update_check("auth", "pass", email)
        else:
            self.panel.update_check("auth", "fail", "Not logged in (run 'gcloud auth login')")

        # 4. Check Argolis Identity
        self.panel.update_check("argolis", "running", "Validating Argolis domain...")
        if email:
            is_valid, msg = validate_argolis_email(email)
            if is_valid:
                domain = email.split("@")[-1]
                self.panel.update_check("argolis", "pass", f"Valid domain (@{domain})")
            else:
                self.panel.update_check("argolis", "fail", msg)
        else:
            self.panel.update_check("argolis", "fail", "No active gcloud identity to validate")

        # 5. Check Project Exists / Detected
        self.panel.update_check("project", "running", "Detecting target GCP project...")
        detected_proj = cfg.detect_project()

        # Fallback to existing admin-bootstrap tfvars
        if not detected_proj:
            admin_tfvars = cfg.read_admin_config()
            if admin_tfvars and admin_tfvars.get("project_id"):
                detected_proj = str(admin_tfvars["project_id"])

        # Fallback to derived username-workstations
        if not detected_proj and email:
            user_prefix = email.split("@")[0].replace(".", "-")
            detected_proj = f"{user_prefix}-workstations"

        self.detected_region = cfg.detect_region()

        if detected_proj:
            self.detected_project = detected_proj
            if gcloud_bin:
                try:
                    await gcloud("projects", "describe", detected_proj)
                    self.panel.update_check("project", "pass", f"Project '{detected_proj}' accessible")
                except Exception:
                    self.panel.update_check(
                        "project",
                        "warn",
                        f"Project '{detected_proj}' not found (will offer to create during deploy)",
                    )
            else:
                self.panel.update_check("project", "warn", f"Project '{detected_proj}' detected")
        else:
            self.panel.update_check("project", "warn", "No project detected (can specify in Configure)")

        # Enable/Disable Continue button based on check results
        continue_btn = self.query_one("#btn-continue", Button)
        if self.panel.all_passed():
            continue_btn.disabled = False
        else:
            continue_btn.disabled = True

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle Preflight screen button clicks."""
        if event.button.id == "btn-cancel":
            self.app.pop_screen()
        elif event.button.id == "btn-rerun":
            self._init_checks()
            self.query_one("#btn-continue", Button).disabled = True
            self.run_worker(self._run_all_checks(), exclusive=True, name="run_preflight_checks")
        elif event.button.id == "btn-continue":
            self._proceed_to_configure()

    def _proceed_to_configure(self) -> None:
        """Build initial configuration model and push AdminConfigure screen."""
        from installer.screens.admin.configure import AdminConfig, AdminConfigure

        cfg = PhaseConfig()
        admin_tfvars = cfg.read_admin_config() or {}

        project_id = admin_tfvars.get("project_id", self.detected_project)
        region = admin_tfvars.get("region", self.detected_region)
        workstation_user = admin_tfvars.get("workstation_user", self.detected_email)
        enable_vpc_sc = bool(admin_tfvars.get("enable_vpc_sc", False))
        organization_id = admin_tfvars.get("organization_id", "")
        tfstate_project = admin_tfvars.get("tfstate_project", "")

        config = AdminConfig(
            project_id=str(project_id or ""),
            region=str(region or "europe-west2"),
            workstation_user=str(workstation_user or ""),
            enable_vpc_sc=enable_vpc_sc,
            organization_id=str(organization_id or ""),
            tfstate_project=str(tfstate_project or ""),
        )

        self.app.push_screen(AdminConfigure(config))
