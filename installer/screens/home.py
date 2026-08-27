"""Home screen with live environment detection, phase status, and flow navigation."""

import asyncio
from typing import Any

from textual import events
from textual.app import ComposeResult
from textual.containers import Container, Horizontal, Vertical, VerticalScroll
from textual.screen import Screen
from textual.widgets import Button, Footer, Header, Label, Static

from installer.core.config import PhaseConfig
from installer.core.gcloud import check_auth, gcloud


class HomeScreen(Screen):
    """Main landing screen displaying live environment info, deployment status, and navigation."""

    DEFAULT_CSS = """
    HomeScreen {
        align: center middle;
        background: $background;
    }
    #home-container {
        width: 100%;
        height: 1fr;
        align: center middle;
        padding: 1 2;
    }
    #home-content {
        width: 90;
        max-width: 96%;
        height: 1fr;
        border: double $primary;
        background: $surface;
        padding: 1 2;
    }
    #home-scroll {
        height: 1fr;
    }
    #home-title {
        width: 100%;
        text-align: center;
        text-style: bold;
        color: $primary;
        margin-bottom: 1;
    }
    .home-info-row {
        layout: horizontal;
        width: 100%;
        height: auto;
        margin-bottom: 1;
    }
    .home-card {
        width: 1fr;
        height: auto;
        border: round $secondary;
        background: $panel;
        padding: 1;
        margin: 0 1;
    }
    .home-card-header {
        text-style: bold;
        color: $accent;
        border-bottom: dashed $secondary;
        padding-bottom: 1;
        margin-bottom: 1;
    }
    .home-info-label {
        width: 100%;
        height: auto;
        margin-bottom: 0;
    }
    .home-nav-section {
        width: 100%;
        height: auto;
        margin-top: 1;
        padding-top: 1;
        border-top: solid $secondary;
    }
    .home-nav-title {
        text-style: bold;
        color: $primary;
        margin-bottom: 1;
        text-align: center;
    }
    .flow-btn {
        width: 100%;
        margin-bottom: 1;
        text-align: left;
    }
    .flow-btn-danger {
        margin-top: 1;
    }
    """

    def __init__(self, id: str | None = None) -> None:
        super().__init__(id=id)
        self.detected_project: str | None = None
        self.detected_user: str | None = None
        self.detected_region: str = "europe-west2"

    def compose(self) -> ComposeResult:
        yield Header()
        with Container(id="home-container"):
            with Vertical(id="home-content"):
                yield Label(
                    "╔══════════════════════════════════════════════════════════════╗\n"
                    "║                 My Workstation Installer                     ║\n"
                    "╚══════════════════════════════════════════════════════════════╝",
                    id="home-title",
                )

                with VerticalScroll(id="home-scroll"):
                    with Horizontal(classes="home-info-row"):
                        # Environment Section
                        with Vertical(classes="home-card", id="env-card"):
                            yield Label("🌐 Environment", classes="home-card-header")
                            yield Label("Project: ⏳ Checking...", id="env-project", classes="home-info-label")
                            yield Label("User:    ⏳ Checking...", id="env-user", classes="home-info-label")
                            yield Label("Region:  ⏳ Checking...", id="env-region", classes="home-info-label")

                        # Status Section
                        with Vertical(classes="home-card", id="status-card"):
                            yield Label("📊 Phase Status", classes="home-card-header")
                            yield Label("Admin Bootstrap:     ⏳ Checking...", id="status-admin", classes="home-info-label")
                            yield Label("User Foundation:     ⏳ Checking...", id="status-foundation", classes="home-info-label")
                            yield Label("Active Workstations: ⏳ Checking...", id="status-workstations", classes="home-info-label")
                            yield Label("CI/CD Connection:    ⏳ Checking...", id="status-cicd", classes="home-info-label")

                with Vertical(classes="home-nav-section"):
                    yield Label("🚀 Platform Flows", classes="home-nav-title")
                    yield Button(
                        "1. Admin Bootstrap  │  IAM, Service Accounts, APIs",
                        id="btn-admin-bootstrap",
                        variant="primary",
                        classes="flow-btn",
                    )
                    yield Button(
                        "2. User Foundation  │  VPC, Cluster, Registry",
                        id="btn-user-foundation",
                        variant="primary",
                        classes="flow-btn",
                    )
                    yield Button(
                        "3. Workstations     │  Create, manage, destroy",
                        id="btn-workstation",
                        variant="primary",
                        classes="flow-btn",
                    )
                    yield Button(
                        "4. CI/CD Setup      │  GitHub triggers, image builds",
                        id="btn-cicd",
                        variant="primary",
                        classes="flow-btn",
                    )
                    yield Button(
                        "☢ Teardown          │  Destroy everything",
                        id="btn-teardown",
                        variant="error",
                        classes="flow-btn flow-btn-danger",
                    )
                    yield Button(
                        "Quit",
                        id="btn-quit",
                        variant="default",
                        classes="flow-btn",
                    )
        yield Footer()

    def on_mount(self) -> None:
        """Trigger background status detection on initial mount."""
        self.refresh_status()

    def on_screen_resume(self, event: events.ScreenResume | None = None) -> None:
        """Re-run environment and status checks when returning to the home screen."""
        self.refresh_status()

    def refresh_status(self) -> None:
        """Run status and environment detection as a background worker."""
        self.run_worker(self._detect_and_refresh(), exclusive=True, name="home_status_worker")

    def _update_label(self, selector: str, text: str) -> None:
        """Safely update a Label's content if the widget is mounted."""
        try:
            lbl = self.query_one(selector, Label)
            lbl.update(text)
        except Exception:
            pass

    async def _detect_and_refresh(self) -> None:
        """Detect environment parameters and run live deployment checks."""
        # 1. Environment Detection
        cfg = PhaseConfig()
        admin_cfg = cfg.read_admin_config() or {}

        project = admin_cfg.get("project_id") or cfg.detect_project()
        self.detected_project = project

        user = ""
        try:
            email, _ = await check_auth()
            user = email
        except Exception:
            pass
        if not user:
            try:
                val = await gcloud("config", "get-value", "account")
                val = val.strip()
                if val and "(unset)" not in val:
                    user = val
            except Exception:
                pass
        self.detected_user = user or None

        region = admin_cfg.get("region") or cfg.detect_region()
        self.detected_region = region
        tfstate_project = admin_cfg.get("tfstate_project")

        # Update environment labels
        if project:
            self._update_label("#env-project", f"Project: [bold cyan]{project}[/bold cyan]")
        else:
            self._update_label("#env-project", "Project: [dim]Not configured[/dim]")

        if user:
            self._update_label("#env-user", f"User:    [bold cyan]{user}[/bold cyan]")
        else:
            self._update_label("#env-user", "User:    [dim]Not configured[/dim]")

        if region:
            self._update_label("#env-region", f"Region:  [bold cyan]{region}[/bold cyan]")
        else:
            self._update_label("#env-region", "Region:  [dim]Not configured[/dim]")

        # 2. Live Status Checks concurrently
        await asyncio.gather(
            self._check_admin_bootstrap(project, tfstate_project),
            self._check_user_foundation(project, tfstate_project),
            self._check_active_workstations(cfg),
            self._check_cicd_connection(project, region),
            return_exceptions=True,
        )

    async def _check_admin_bootstrap(self, project: str | None, tfstate_project: str | None = None) -> None:
        """Check if Admin Bootstrap GCS state bucket exists."""
        if not project:
            self._update_label("#status-admin", "Admin Bootstrap:     [bold red]❌ Not deployed[/bold red]")
            return

        state_bucket = f"tfstate-{project}" if tfstate_project else f"{project}-tfstate"
        effective_project = tfstate_project or project
        try:
            await gcloud("storage", "buckets", "describe", f"gs://{state_bucket}", project=effective_project)
            self._update_label("#status-admin", "Admin Bootstrap:     [bold green]✅ Deployed[/bold green]")
        except Exception:
            self._update_label("#status-admin", "Admin Bootstrap:     [bold red]❌ Not deployed[/bold red]")

    async def _check_user_foundation(self, project: str | None, tfstate_project: str | None = None) -> None:
        """Check if User Foundation GCS state bucket exists."""
        if not project:
            self._update_label("#status-foundation", "User Foundation:     [bold red]❌ Not deployed[/bold red]")
            return

        state_bucket = f"tfstate-{project}" if tfstate_project else f"{project}-foundation-tfstate"
        effective_project = tfstate_project or project
        try:
            await gcloud("storage", "buckets", "describe", f"gs://{state_bucket}", project=effective_project)
            self._update_label("#status-foundation", "User Foundation:     [bold green]✅ Deployed[/bold green]")
        except Exception:
            self._update_label("#status-foundation", "User Foundation:     [bold red]❌ Not deployed[/bold red]")

    async def _check_active_workstations(self, cfg: PhaseConfig) -> None:
        """Check count of active workstations in terraform/active-workstations."""
        try:
            active = cfg.list_active_workstations()
            count = len(active)
            if count > 0:
                self._update_label(
                    "#status-workstations",
                    f"Active Workstations: [bold green]{count} active[/bold green]",
                )
            else:
                self._update_label(
                    "#status-workstations",
                    "Active Workstations: [dim]None[/dim]",
                )
        except Exception:
            self._update_label(
                "#status-workstations",
                "Active Workstations: [dim]None[/dim]",
            )

    async def _check_cicd_connection(self, project: str | None, region: str) -> None:
        """Check Cloud Build GitHub connection authorization status."""
        if not project:
            self._update_label("#status-cicd", "CI/CD Connection:    [bold red]❌ Not configured[/bold red]")
            return

        try:
            from installer.core.cloudbuild import check_connection

            exists, stage = await check_connection(project, region)
            if exists and (stage == "COMPLETE" or not stage):
                self._update_label("#status-cicd", "CI/CD Connection:    [bold green]✅ Authorized[/bold green]")
            elif exists:
                self._update_label("#status-cicd", f"CI/CD Connection:    [bold yellow]⚠️ {stage}[/bold yellow]")
            else:
                self._update_label("#status-cicd", "CI/CD Connection:    [bold red]❌ Not configured[/bold red]")
        except Exception:
            self._update_label("#status-cicd", "CI/CD Connection:    [bold red]❌ Not configured[/bold red]")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle flow selection and navigation."""
        if event.button.id == "btn-admin-bootstrap":
            from installer.screens.admin.preflight import AdminPreflight

            self.app.push_screen(AdminPreflight())
        elif event.button.id == "btn-user-foundation":
            from installer.screens.foundation.preflight import FoundationPreflight

            self.app.push_screen(FoundationPreflight())
        elif event.button.id == "btn-workstation":
            from installer.screens.workstation.dashboard import WorkstationDashboard

            self.app.push_screen(WorkstationDashboard())
        elif event.button.id == "btn-cicd":
            from installer.screens.cicd.prerequisites import CICDPrerequisites

            self.app.push_screen(CICDPrerequisites())
        elif event.button.id == "btn-teardown":
            from installer.screens.workstation.nuke import WorkstationNuke

            self.app.push_screen(WorkstationNuke())
        elif event.button.id == "btn-quit":
            self.app.exit()
