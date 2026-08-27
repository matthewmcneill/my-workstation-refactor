"""CI/CD Prerequisites and GitHub Connection configuration screen (Phase 4, Step 1)."""

from dataclasses import dataclass
from pathlib import Path
import subprocess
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

from installer.core.cloudbuild import (
    check_connection,
    check_pat_stored,
    create_connection,
    store_pat,
)
from installer.core.config import PhaseConfig, find_repo_root
from installer.widgets.step_progress import StepProgress

REGION_OPTIONS = [
    ("europe-west2 (London)", "europe-west2"),
    ("us-central1 (Iowa)", "us-central1"),
    ("europe-west1 (Belgium)", "europe-west1"),
    ("us-east1 (S. Carolina)", "us-east1"),
    ("asia-southeast1 (Singapore)", "asia-southeast1"),
]


@dataclass
class CICDConfig:
    """Configuration state model for CI/CD setup flow."""

    project_id: str = ""
    region: str = "europe-west2"
    connection_name: str = "workstation-github-conn"
    registry_name: str = "workstation-images"
    pat_version: str | None = None
    connection_state: str = "NOT_FOUND"


def detect_git_repo_url() -> str:
    """Auto-detect origin remote URL and convert SSH URLs to HTTPS."""
    try:
        repo_root = find_repo_root()
        out = subprocess.check_output(
            ["git", "remote", "get-url", "origin"],
            cwd=str(repo_root),
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=5,
        ).strip()
        if out.startswith("git@github.com:"):
            repo_path = out.removeprefix("git@github.com:").removesuffix(".git")
            return f"https://github.com/{repo_path}"
        if out.endswith(".git") and out.startswith("https://"):
            return out.removesuffix(".git")
        return out
    except Exception:
        return ""


class CICDPrerequisites(Screen):
    """Prerequisites screen for GitHub PAT Secret Manager storage and Cloud Build connection."""

    DEFAULT_CSS = """
    CICDPrerequisites {
        align: center top;
        background: $background;
    }
    #prereq-container {
        width: 90;
        max-width: 96%;
        height: 1fr;
        margin: 1 1;
        padding: 1 2;
        background: $surface;
        border: solid $primary;
    }
    #prereq-scroll {
        height: 1fr;
    }
    #prereq-title {
        text-style: bold;
        color: $primary;
        text-align: center;
        margin-bottom: 0;
    }
    #prereq-subtitle {
        color: $text-muted;
        text-align: center;
        margin-bottom: 1;
    }
    .config-box {
        border: round $secondary;
        background: $panel;
        padding: 1;
        margin-bottom: 1;
        height: auto;
    }
    .card-section {
        border: round $secondary;
        background: $panel;
        padding: 1 2;
        margin: 1 0;
        height: auto;
    }
    .card-title {
        text-style: bold;
        color: $accent;
        margin-bottom: 1;
    }
    .guidance-box {
        background: $surface;
        border-left: thick $accent;
        padding: 0 1;
        margin-bottom: 1;
    }
    .status-indicator {
        text-style: bold;
        margin-bottom: 1;
    }
    .feedback-msg {
        height: auto;
        margin-top: 1;
    }
    .button-bar {
        layout: horizontal;
        align: right middle;
        height: auto;
        margin-top: 1;
        padding-top: 1;
        border-top: solid $secondary;
    }
    .action-row {
        layout: horizontal;
        align: right middle;
        height: auto;
        margin-top: 1;
    }
    """

    def __init__(self, config: CICDConfig | None = None, id: str | None = None) -> None:
        super().__init__(id=id)
        if config is None:
            cfg = PhaseConfig()
            detected_proj = cfg.detect_project() or ""
            if not detected_proj:
                admin_vars = cfg.read_admin_config() or {}
                detected_proj = str(admin_vars.get("project_id", ""))
            detected_reg = cfg.detect_region()
            self.config = CICDConfig(project_id=detected_proj, region=detected_reg)
        else:
            self.config = config

    def compose(self) -> ComposeResult:
        yield Header()
        yield StepProgress(
            steps=["Prerequisites", "Image Triggers", "Status"],
            current_step=0,
            id="cicd-step-progress",
        )
        with Vertical(id="prereq-container"):
            yield Label("🔐 CI/CD Prerequisites & GitHub Setup", id="prereq-title")
            yield Static(
                "Configure Secret Manager credentials and Google Cloud Build 2nd-gen GitHub connection.",
                id="prereq-subtitle",
            )

            with VerticalScroll(id="prereq-scroll"):
                # Target Environment Settings
                with Vertical(classes="config-box"):
                    yield Label("Target GCP Project ID:", classes="form-label")
                    yield Input(
                        value=self.config.project_id,
                        placeholder="e.g. user-workstations",
                        id="input-project-id",
                    )
                    yield Label("GCP Region:", classes="form-label")
                    yield Select(
                        options=REGION_OPTIONS,
                        value=self.config.region if self.config.region in [val for _, val in REGION_OPTIONS] else "europe-west2",
                        allow_blank=False,
                        id="select-region",
                    )

                # Step 1: GitHub PAT
                with Vertical(classes="card-section"):
                    yield Label("Step 1: GitHub Personal Access Token (PAT)", classes="card-title")
                    yield Static(
                        "[bold yellow]⚠️  Cloud Build requires a CLASSIC Personal Access Token.[/bold yellow]\n"
                        "[dim]   Fine-grained tokens do NOT work with Cloud Build connections.[/dim]\n\n"
                        "[bold]Required scopes:[/]\n"
                        "  [green]✅ repo[/]              Source code access (read/clone for builds)\n"
                        "  [green]✅ read:user[/]         User identity verification\n"
                        "  [green]✅ admin:repo_hook[/]   Webhook management (for push triggers)\n"
                        "  [dim]○  read:org[/]           If repo is in a GitHub organization\n\n"
                        "[cyan]Create one at: https://github.com/settings/tokens/new[/cyan]",
                        classes="guidance-box",
                    )
                    yield Label("Status: Checking...", id="lbl-pat-status", classes="status-indicator")
                    yield Input(
                        placeholder="Paste Classic GitHub PAT (ghp_...)",
                        password=True,
                        id="input-pat",
                    )
                    with Horizontal(classes="action-row"):
                        yield Button("Store PAT in Secret Manager", id="btn-store-pat", variant="primary")
                    yield Static("", id="msg-pat-feedback", classes="feedback-msg")

                # Step 2: GitHub Connection
                with Vertical(classes="card-section"):
                    yield Label("Step 2: Cloud Build GitHub Connection", classes="card-title")
                    yield Static(
                        "[bold cyan]ℹ️  Find your App Installation ID at: https://github.com/settings/installations[/bold cyan]\n"
                        "[dim]   Click 'Configure' on Google Cloud Build → ID is the number in the URL:\n"
                        "   github.com/settings/installations/<ID>[/dim]",
                        classes="guidance-box",
                    )
                    yield Label("Status: Checking...", id="lbl-conn-status", classes="status-indicator")
                    yield Input(
                        placeholder="Enter GitHub App Installation ID (e.g. 12345678)",
                        id="input-app-id",
                    )
                    with Horizontal(classes="action-row"):
                        yield Button("Create GitHub Connection", id="btn-create-conn", variant="primary")
                    yield Static("", id="msg-conn-feedback", classes="feedback-msg")

            # Navigation Button Bar
            with Horizontal(classes="button-bar"):
                yield Button("Back", id="btn-back", variant="default")
                yield Button("Refresh Status", id="btn-refresh", variant="default")
                yield Button("Next: Image Triggers", id="btn-next", variant="primary", disabled=True)

        yield Footer()

    def on_mount(self) -> None:
        """Trigger background worker to check existing PAT and connection status."""
        self.run_worker(self._check_status_worker(), exclusive=True, name="cicd_prereq_check")

    def _sync_config_from_inputs(self) -> None:
        """Update config attributes from active UI inputs."""
        try:
            proj_val = self.query_one("#input-project-id", Input).value.strip()
            if proj_val:
                self.config.project_id = proj_val
            reg_val = self.query_one("#select-region", Select).value
            if reg_val and reg_val is not Select.BLANK:
                self.config.region = str(reg_val)
        except Exception:
            pass

    async def _check_status_worker(self) -> None:
        """Verify Secret Manager PAT existence and Cloud Build GitHub connection state."""
        self._sync_config_from_inputs()
        pat_status_lbl = self.query_one("#lbl-pat-status", Label)
        conn_status_lbl = self.query_one("#lbl-conn-status", Label)
        next_btn = self.query_one("#btn-next", Button)

        if not self.config.project_id:
            pat_status_lbl.update("[yellow]⚠️ Project ID is required to check status.[/yellow]")
            conn_status_lbl.update("[yellow]⚠️ Project ID is required to check status.[/yellow]")
            next_btn.disabled = True
            return

        pat_status_lbl.update("Checking Secret Manager for github-pat-secret...")
        conn_status_lbl.update(f"Checking Cloud Build connection '{self.config.connection_name}'...")

        # 1. Check PAT Secret
        pat_exists, pat_version = await check_pat_stored(self.config.project_id)
        if pat_exists and pat_version:
            self.config.pat_version = pat_version
            pat_status_lbl.update(
                f"[green]✅ GitHub PAT configured in Secret Manager[/green] (version: [cyan]{pat_version}[/cyan])"
            )
        else:
            self.config.pat_version = None
            pat_status_lbl.update(
                "[yellow]⚠️ No GitHub PAT stored yet in Secret Manager (github-pat-secret).[/yellow]"
            )

        # 2. Check Connection
        conn_exists, conn_state = await check_connection(
            self.config.project_id,
            self.config.region,
            self.config.connection_name,
        )
        self.config.connection_state = conn_state

        if conn_exists:
            if conn_state == "COMPLETE":
                conn_status_lbl.update(
                    f"[green]✅ Connection '{self.config.connection_name}' is fully authorized[/green] (stage: [cyan]COMPLETE[/cyan])"
                )
            else:
                conn_status_lbl.update(
                    f"[yellow]⚠️ Connection '{self.config.connection_name}' status: {conn_state}[/yellow]\n"
                    "  [dim]Console authorization may be needed if builds fail to fetch repositories.[/dim]"
                )
        else:
            conn_status_lbl.update(
                f"[red]❌ Connection '{self.config.connection_name}' does not exist in {self.config.region}.[/red]"
            )

        # Enable Next button if PAT is configured and connection exists
        if pat_exists and conn_exists:
            next_btn.disabled = False
        else:
            next_btn.disabled = True

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button press events."""
        if event.button.id == "btn-back":
            if len(self.app.screen_stack) > 1:
                self.app.pop_screen()
            else:
                from installer.screens.home import HomeScreen

                self.app.push_screen(HomeScreen())
        elif event.button.id == "btn-refresh":
            self.run_worker(self._check_status_worker(), exclusive=True, name="cicd_prereq_refresh")
        elif event.button.id == "btn-store-pat":
            self.run_worker(self._store_pat_worker(), exclusive=True, name="cicd_store_pat")
        elif event.button.id == "btn-create-conn":
            self.run_worker(self._create_conn_worker(), exclusive=True, name="cicd_create_conn")
        elif event.button.id == "btn-next":
            self._proceed_to_image_triggers()

    async def _store_pat_worker(self) -> None:
        """Store user PAT into Secret Manager."""
        self._sync_config_from_inputs()
        pat_input = self.query_one("#input-pat", Input)
        feedback_lbl = self.query_one("#msg-pat-feedback", Static)
        btn = self.query_one("#btn-store-pat", Button)

        pat_val = pat_input.value.strip()
        if not pat_val:
            feedback_lbl.update("[red]❌ Please enter a GitHub Personal Access Token.[/red]")
            self.notify("PAT cannot be empty.", severity="error")
            return

        if not self.config.project_id:
            feedback_lbl.update("[red]❌ Project ID is required.[/red]")
            self.notify("Project ID is required.", severity="error")
            return

        btn.disabled = True
        feedback_lbl.update("[cyan]⏳ Storing PAT into Secret Manager 'github-pat-secret' (adding new version)...[/cyan]")

        try:
            version_name = await store_pat(self.config.project_id, pat_val)
            feedback_lbl.update(
                f"[bold green]✅ PAT stored successfully as version:[/] [cyan]{version_name}[/cyan]"
            )
            self.notify(f"GitHub PAT stored as version {version_name}!", severity="information")
            pat_input.value = ""
            await self._check_status_worker()
        except Exception as exc:
            feedback_lbl.update(f"[bold red]❌ Failed to store PAT:[/] {exc}")
            self.notify(f"Failed to store PAT: {exc}", severity="error")
        finally:
            btn.disabled = False

    async def _create_conn_worker(self) -> None:
        """Create Cloud Build GitHub connection and grant secret accessor IAM binding."""
        self._sync_config_from_inputs()
        app_id_input = self.query_one("#input-app-id", Input)
        feedback_lbl = self.query_one("#msg-conn-feedback", Static)
        btn = self.query_one("#btn-create-conn", Button)

        app_id_val = app_id_input.value.strip()
        if not app_id_val:
            feedback_lbl.update("[red]❌ Please enter a GitHub App Installation ID.[/red]")
            self.notify("GitHub App Installation ID is required.", severity="error")
            return

        if not self.config.project_id:
            feedback_lbl.update("[red]❌ Project ID is required.[/red]")
            self.notify("Project ID is required.", severity="error")
            return

        btn.disabled = True
        feedback_lbl.update(
            f"[cyan]⏳ Granting Cloud Build secret access and creating connection '{self.config.connection_name}'...[/cyan]"
        )

        try:
            await create_connection(
                self.config.project_id,
                self.config.region,
                app_id_val,
                self.config.connection_name,
            )
            feedback_lbl.update(
                f"[bold green]✅ GitHub Connection '{self.config.connection_name}' created successfully![/bold green]"
            )
            self.notify("Cloud Build GitHub connection created!", severity="information")
            await self._check_status_worker()
        except Exception as exc:
            feedback_lbl.update(f"[bold red]❌ Failed to create connection:[/] {exc}")
            self.notify(f"Failed to create connection: {exc}", severity="error")
        finally:
            btn.disabled = False

    def _proceed_to_image_triggers(self) -> None:
        """Navigate to Step 2: Image Triggers."""
        self._sync_config_from_inputs()
        from installer.screens.cicd.image_triggers import CICDImageTriggers

        self.app.push_screen(CICDImageTriggers(self.config))
