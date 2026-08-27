"""CI/CD Health and Status Dashboard screen (Phase 4, Step 3)."""

from typing import Any

from textual.app import ComposeResult
from textual.containers import Container, Horizontal, Vertical, VerticalScroll
from textual.screen import Screen
from textual.widgets import Button, DataTable, Footer, Header, Label, Static

from installer.core.cloudbuild import (
    check_connection,
    check_pat_stored,
    list_image_trigger_status,
)
from installer.core.gcloud import GcloudError, gcloud
from installer.screens.cicd.prerequisites import CICDConfig
from installer.widgets.step_progress import StepProgress


class CICDStatus(Screen):
    """Read-only health-check dashboard for CI/CD connections, secrets, triggers, and schedulers."""

    DEFAULT_CSS = """
    CICDStatus {
        align: center top;
        background: $background;
    }
    #status-container {
        width: 96;
        max-width: 98%;
        height: 1fr;
        margin: 1 1;
        padding: 1 2;
        background: $surface;
        border: solid $primary;
    }
    #status-scroll {
        height: 1fr;
    }
    #status-title {
        text-style: bold;
        color: $primary;
        text-align: center;
        margin-bottom: 0;
    }
    #status-subtitle {
        color: $text-muted;
        text-align: center;
        margin-bottom: 1;
    }
    .status-card {
        border: round $secondary;
        background: $panel;
        padding: 1 2;
        margin-bottom: 1;
        height: auto;
    }
    .card-title {
        text-style: bold;
        color: $accent;
        margin-bottom: 1;
    }
    .table-box {
        width: 100%;
        height: auto;
        min-height: 5;
        max-height: 8;
        margin-bottom: 1;
    }
    .status-table {
        width: 100%;
        height: 100%;
        border: solid $secondary;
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

    def __init__(self, config: CICDConfig, id: str | None = None) -> None:
        super().__init__(id=id)
        self.config = config

    def compose(self) -> ComposeResult:
        yield Header()
        yield StepProgress(
            steps=["Prerequisites", "Image Triggers", "Status"],
            current_step=2,
            id="cicd-step-progress",
        )
        with Vertical(id="status-container"):
            yield Label("📊 CI/CD Health & Status Dashboard", id="status-title")
            yield Static(
                "Complete operational health overview of Secret Manager PAT, GitHub connection, Cloud Build triggers, and weekly schedulers.",
                id="status-subtitle",
            )

            with VerticalScroll(id="status-scroll"):
                # Card 1: Connection & Secret Details
                with Vertical(classes="status-card"):
                    yield Label("🔗 Connection & Secret Health", classes="card-title")
                    yield Static("Loading connection and secret details...", id="lbl-conn-details")

                # Card 2: Cloud Build Triggers
                with Vertical(classes="status-card"):
                    yield Label("⚡ Cloud Build Push Triggers", classes="card-title")
                    with Vertical(classes="table-box"):
                        yield DataTable(id="table-status-triggers", cursor_type="row")

                # Card 3: Cloud Scheduler Jobs
                with Vertical(classes="status-card"):
                    yield Label("⏰ Scheduled Weekly Rebuild Jobs", classes="card-title")
                    with Vertical(classes="table-box"):
                        yield DataTable(id="table-status-schedulers", cursor_type="row")

            # Button Bar
            with Horizontal(classes="button-bar"):
                yield Button("Back", id="btn-back", variant="default")
                yield Button("Refresh", id="btn-refresh", variant="default")
                yield Button("Done", id="btn-done", variant="primary")

        yield Footer()

    def on_mount(self) -> None:
        """Initialize tables and trigger status query worker."""
        tbl_triggers = self.query_one("#table-status-triggers", DataTable)
        tbl_triggers.add_columns("TRIGGER NAME", "IMAGE", "BRANCH", "STATUS")

        tbl_sched = self.query_one("#table-status-schedulers", DataTable)
        tbl_sched.add_columns("JOB NAME", "SCHEDULE (UTC)", "TARGET TRIGGER", "STATUS")

        self.refresh_status()

    def refresh_status(self) -> None:
        """Run background worker to refresh all health status."""
        self.run_worker(self._refresh_status_worker(), exclusive=True, name="cicd_status_refresh")

    async def _refresh_status_worker(self) -> None:
        """Gather and display live status from gcloud."""
        conn_details_lbl = self.query_one("#lbl-conn-details", Static)
        tbl_triggers = self.query_one("#table-status-triggers", DataTable)
        tbl_sched = self.query_one("#table-status-schedulers", DataTable)

        # 1. Query PAT and Connection
        pat_exists, pat_version = await check_pat_stored(self.config.project_id)
        conn_exists, conn_state = await check_connection(
            self.config.project_id,
            self.config.region,
            self.config.connection_name,
        )

        pat_info = (
            f"[green]Configured[/green] (latest version: [cyan]{pat_version}[/cyan])"
            if pat_exists
            else "[red]Not Configured (github-pat-secret missing or has no active versions)[/red]"
        )

        conn_info = (
            f"[green]{conn_state}[/green]"
            if conn_exists and conn_state == "COMPLETE"
            else (
                f"[yellow]{conn_state}[/yellow] (Authorization required in Cloud Console)"
                if conn_exists
                else f"[red]Not Found ({self.config.connection_name})[/red]"
            )
        )

        details_text = (
            f"• [bold]Target GCP Project:[/] [cyan]{self.config.project_id}[/]\n"
            f"• [bold]GCP Region:[/] [cyan]{self.config.region}[/]\n"
            f"• [bold]Secret Manager (github-pat-secret):[/] {pat_info}\n"
            f"• [bold]GitHub Connection ({self.config.connection_name}):[/] {conn_info}"
        )
        conn_details_lbl.update(details_text)

        # 2. Query Image Triggers & Schedulers
        tbl_triggers.clear()
        tbl_sched.clear()

        try:
            image_statuses = await list_image_trigger_status(self.config.project_id, self.config.region)
            for item in image_statuses:
                img_name = item["image_name"]
                trig_name = item["trigger_name"]
                sched_name = item["scheduler_name"]

                trig_status = "[green]ACTIVE[/green]" if item["trigger_exists"] else "[dim]NOT_CONFIGURED[/dim]"
                sched_status = "[green]ENABLED[/green]" if item["scheduler_exists"] else "[dim]NOT_CONFIGURED[/dim]"

                tbl_triggers.add_row(trig_name, img_name, "main", trig_status, key=trig_name)
                tbl_sched.add_row(sched_name, "0 0 * * 0 (Sundays 00:00 UTC)", trig_name, sched_status, key=sched_name)
        except Exception as exc:
            self.notify(f"Error refreshing triggers/schedulers: {exc}", severity="error")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button press actions."""
        if event.button.id == "btn-back":
            if len(self.app.screen_stack) > 1:
                self.app.pop_screen()
            else:
                from installer.screens.cicd.image_triggers import CICDImageTriggers

                self.app.push_screen(CICDImageTriggers(self.config))
        elif event.button.id == "btn-refresh":
            self.refresh_status()
        elif event.button.id == "btn-done":
            self._return_home()

    def _return_home(self) -> None:
        """Pop all wizard screens back to the root RoleSelector."""
        from installer.screens.role_selector import RoleSelector

        while len(self.app.screen_stack) > 1 and not isinstance(self.app.screen, RoleSelector):
            self.app.pop_screen()
        if not isinstance(self.app.screen, RoleSelector):
            self.app.push_screen("role_selector")
