"""User Foundation preflight check screen (Step 1 of Phase 2)."""

import shutil
from typing import Any

from textual.app import ComposeResult
from textual.containers import Container, Horizontal, Vertical, VerticalScroll
from textual.screen import Screen
from textual.widgets import Button, Footer, Header, Label, Static

from installer.core.config import PhaseConfig
from installer.core.gcloud import check_auth, gcloud, resolve_tf_sa
from installer.core.terraform import check_terraform_installed
from installer.widgets.preflight_panel import PreflightPanel
from installer.widgets.step_progress import StepProgress


class FoundationPreflight(Screen):
    """Preflight validation screen checking CLI tools, auth, admin bootstrap state, and SA resolution."""

    DEFAULT_CSS = """
    FoundationPreflight {
        align: center top;
        background: $background;
    }
    #preflight-container {
        width: 86;
        max-width: 95%;
        height: 1fr;
        margin: 1 2;
        padding: 1 2;
        background: $surface;
        border: solid $primary;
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
    #preflight-sa-explanation {
        color: $text-muted;
        margin-top: 1;
        padding: 0 1;
        border-left: solid $accent;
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
        self.panel = PreflightPanel(title="Phase 2: User Foundation Prerequisites", id="foundation-preflight-panel")
        self.detected_email: str = ""
        self.detected_project: str = ""
        self.detected_region: str = "europe-west2"
        self.detected_tfstate_project: str = ""
        self.resolved_tf_sa: str = ""

    def compose(self) -> ComposeResult:
        yield Header()
        yield StepProgress(
            steps=["Preflight", "Configure", "Review", "Deploy"],
            current_step=0,
            id="foundation-step-progress",
        )
        with Vertical(id="preflight-container"):
            yield Label("🔍 User Foundation Preflight Checks", id="preflight-title")
            yield Static(
                "Verifying Google Cloud SDK, Terraform CLI, authentication credentials, "
                "Admin Bootstrap prerequisites, and provisioning identity before setting up network and cluster resources.",
                id="preflight-description",
            )
            with VerticalScroll(id="preflight-scroll"):
                yield self.panel
                yield Static(
                    "💡 [dim]Terraform can't resolve its own service account because the provider needs the SA to initialise, "
                    "but the SA comes from remote state which needs the provider. Resolving via gcloud.[/dim]",
                    id="preflight-sa-explanation",
                )
            with Horizontal(classes="button-bar"):
                yield Button("Cancel", id="btn-cancel", variant="default")
                yield Button("Re-run Checks", id="btn-rerun", variant="default")
                yield Button("Continue", id="btn-continue", variant="primary", disabled=True)

        yield Footer()

    def on_mount(self) -> None:
        """Initialize checklist items and trigger background verification worker."""
        self._init_checks()
        self.run_worker(self._run_all_checks(), exclusive=True, name="run_foundation_preflight_checks")

    def _init_checks(self) -> None:
        """Set up initial pending check items in the PreflightPanel."""
        self.panel.set_checks([
            {"key": "gcloud", "label": "Google Cloud SDK (gcloud) installed", "status": "pending"},
            {"key": "terraform", "label": "Terraform CLI installed", "status": "pending"},
            {"key": "auth", "label": "Google Cloud authentication active", "status": "pending"},
            {"key": "admin_bootstrap", "label": "Admin Bootstrap state bucket exists", "status": "pending"},
            {"key": "tf_sa", "label": "Terraform Provisioner SA resolvable", "status": "pending"},
            {"key": "foundation_terraform", "label": "Foundation .terraform/ state status", "status": "pending"},
        ])

    async def _run_all_checks(self) -> None:
        """Execute all 6 preflight verification checks sequentially."""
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

        # Detect Target Project ID & Region
        detected_proj = ""
        admin_tfvars = cfg.read_admin_config()
        if admin_tfvars and admin_tfvars.get("project_id"):
            detected_proj = str(admin_tfvars["project_id"])
            if admin_tfvars.get("region"):
                self.detected_region = str(admin_tfvars["region"])
            if admin_tfvars.get("tfstate_project"):
                self.detected_tfstate_project = str(admin_tfvars["tfstate_project"])

        if not detected_proj:
            detected_proj = cfg.detect_project() or ""

        if not detected_proj and email:
            user_prefix = email.split("@")[0].replace(".", "-")
            detected_proj = f"{user_prefix}-workstations"

        if not self.detected_region:
            self.detected_region = cfg.detect_region()

        self.detected_project = detected_proj

        # 4. Check Admin Bootstrap Complete (State Bucket)
        self.panel.update_check("admin_bootstrap", "running", "Checking Admin Bootstrap state bucket...")
        admin_bucket = f"tfstate-{detected_proj}" if self.detected_tfstate_project else (f"{detected_proj}-tfstate" if detected_proj else "")
        if detected_proj and gcloud_bin:
            try:
                await gcloud("storage", "buckets", "describe", f"gs://{admin_bucket}")
                self.panel.update_check("admin_bootstrap", "pass", f"gs://{admin_bucket} exists")
            except Exception:
                self.panel.update_check(
                    "admin_bootstrap",
                    "warn",
                    f"gs://{admin_bucket} not found (Admin Bootstrap may not be deployed)",
                )
        else:
            self.panel.update_check("admin_bootstrap", "warn", "Project not identified; cannot check state bucket")

        # 5. Check Terraform SA Resolvable
        self.panel.update_check("tf_sa", "running", "Resolving Terraform provisioning service account...")
        resolved_sa = None
        if detected_proj and gcloud_bin:
            try:
                resolved_sa = await resolve_tf_sa(detected_proj)
            except Exception:
                resolved_sa = None

        if resolved_sa:
            self.resolved_tf_sa = resolved_sa
            self.panel.update_check("tf_sa", "pass", f"Resolved: {resolved_sa}")
        else:
            self.resolved_tf_sa = ""
            self.panel.update_check("tf_sa", "warn", "Using user ADC credentials fallback")

        # 6. Foundation .terraform/ Status
        self.panel.update_check("foundation_terraform", "running", "Checking user-foundation local state...")
        foundation_tf_dir = cfg.repo_root / "terraform" / "user-foundation" / ".terraform"
        foundation_state_bucket = f"tfstate-{detected_proj}" if self.detected_tfstate_project else (f"{detected_proj}-foundation-tfstate" if detected_proj else "")

        if foundation_tf_dir.exists():
            self.panel.update_check("foundation_terraform", "pass", "Initialized (.terraform/ exists)")
        else:
            # Check if GCS bucket already exists
            gcs_exists = False
            if detected_proj and gcloud_bin:
                try:
                    await gcloud("storage", "buckets", "describe", f"gs://{foundation_state_bucket}")
                    gcs_exists = True
                except Exception:
                    gcs_exists = False

            if gcs_exists:
                self.panel.update_check("foundation_terraform", "warn", "Will re-sync from GCS")
            else:
                self.panel.update_check("foundation_terraform", "pass", "Ready for initial deployment")

        # Enable/Disable Continue button based on check results
        continue_btn = self.query_one("#btn-continue", Button)
        if self.panel.all_passed():
            continue_btn.disabled = False
        else:
            continue_btn.disabled = True

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle Foundation Preflight screen button clicks."""
        if event.button.id == "btn-cancel":
            self.app.pop_screen()
        elif event.button.id == "btn-rerun":
            self._init_checks()
            self.query_one("#btn-continue", Button).disabled = True
            self.run_worker(self._run_all_checks(), exclusive=True, name="run_foundation_preflight_checks")
        elif event.button.id == "btn-continue":
            self._proceed_to_configure()

    def _proceed_to_configure(self) -> None:
        """Build initial configuration model and push FoundationConfigure screen."""
        from installer.screens.foundation.configure import FoundationConfig, FoundationConfigure

        config = FoundationConfig(
            project_id=self.detected_project,
            region=self.detected_region,
            tf_sa=self.resolved_tf_sa,
            tfstate_project=self.detected_tfstate_project,
        )

        self.app.push_screen(FoundationConfigure(config))
