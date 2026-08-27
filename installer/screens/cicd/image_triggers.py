"""CI/CD Custom Image Triggers and Schedulers management screen (Phase 4, Step 2)."""

from typing import Any

from textual.app import ComposeResult
from textual.containers import Container, Horizontal, Vertical, VerticalScroll
from textual.screen import Screen
from textual.widgets import Button, DataTable, Footer, Header, Input, Label, Static

from installer.core.cloudbuild import list_image_trigger_status, setup_image_trigger
from installer.core.gcloud import gcloud
from installer.screens.cicd.prerequisites import CICDConfig, detect_git_repo_url
from installer.widgets.step_progress import StepProgress
from installer.widgets.terraform_log import TerraformLog


class CICDImageTriggers(Screen):
    """Custom image build triggers and weekly scheduler management screen."""

    DEFAULT_CSS = """
    CICDImageTriggers {
        align: center top;
        background: $background;
    }
    #triggers-container {
        width: 96;
        max-width: 98%;
        height: 1fr;
        margin: 1 1;
        padding: 1 2;
        background: $surface;
        border: solid $primary;
    }
    #triggers-scroll {
        height: 1fr;
    }
    #triggers-title {
        text-style: bold;
        color: $primary;
        text-align: center;
        margin-bottom: 0;
    }
    #triggers-subtitle {
        color: $text-muted;
        text-align: center;
        margin-bottom: 1;
    }
    #triggers-header-info {
        border: round $secondary;
        background: $panel;
        padding: 0 1;
        margin-bottom: 1;
        text-align: center;
    }
    #table-container {
        width: 100%;
        height: auto;
        min-height: 6;
        max-height: 12;
        margin-bottom: 1;
    }
    #table-image-triggers {
        width: 100%;
        height: 100%;
        border: solid $secondary;
    }
    #action-box {
        border: round $secondary;
        background: $panel;
        padding: 1 2;
        margin-bottom: 1;
        height: auto;
    }
    .section-heading {
        text-style: bold;
        color: $accent;
        margin-bottom: 1;
    }
    .form-row {
        layout: horizontal;
        height: auto;
        margin-bottom: 1;
    }
    .form-col-left {
        width: 65%;
        margin-right: 1;
    }
    .form-col-right {
        width: 35%;
    }
    .trigger-actions-row {
        layout: horizontal;
        align: right middle;
        height: auto;
        margin-top: 1;
    }
    #triggers-log-container {
        width: 100%;
        height: auto;
        min-height: 10;
        max-height: 16;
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

    def __init__(self, config: CICDConfig, id: str | None = None) -> None:
        super().__init__(id=id)
        self.config = config
        self.selected_image: str | None = None
        self.image_statuses: list[dict[str, Any]] = []
        self.detected_repo: str = detect_git_repo_url()

    def compose(self) -> ComposeResult:
        yield Header()
        yield StepProgress(
            steps=["Prerequisites", "Image Triggers", "Status"],
            current_step=1,
            id="cicd-step-progress",
        )
        with Vertical(id="triggers-container"):
            yield Label("🚀 Image Build Triggers & Schedulers", id="triggers-title")
            yield Static(
                "Manage automated Cloud Build push triggers and weekly rebuild schedulers for custom workstation images.",
                id="triggers-subtitle",
            )
            yield Static(
                f"Project: [cyan]{self.config.project_id}[/] | "
                f"Region: [cyan]{self.config.region}[/] | "
                f"Connection: [cyan]{self.config.connection_name}[/]",
                id="triggers-header-info",
            )

            with VerticalScroll(id="triggers-scroll"):
                # Data Table showing images and trigger/scheduler state
                with Vertical(id="table-container"):
                    yield DataTable(id="table-image-triggers", cursor_type="row")

                # Selected Image Setup Box
                with Vertical(id="action-box"):
                    yield Label("Selected Image: None", id="lbl-selected-img", classes="section-heading")
                    with Horizontal(classes="form-row"):
                        with Vertical(classes="form-col-left"):
                            yield Label("GitHub Repository URL:")
                            yield Input(
                                value=self.detected_repo,
                                placeholder="https://github.com/organization/repo",
                                id="input-repo-url",
                            )
                        with Vertical(classes="form-col-right"):
                            yield Label("Git Branch:")
                            yield Input(
                                value="main",
                                placeholder="main",
                                id="input-branch",
                            )

                    with Horizontal(classes="trigger-actions-row"):
                        yield Button("Setup Trigger", id="btn-setup-trigger", variant="primary", disabled=True)
                        yield Button("Setup All Missing", id="btn-setup-all", variant="default")
                        yield Button("Manual Build", id="btn-manual-build", variant="default", disabled=True)
                        yield Button("Refresh", id="btn-refresh-triggers", variant="default")

                # Streaming log output widget
                with Vertical(id="triggers-log-container"):
                    yield TerraformLog(id="triggers-log")

            # Navigation Button Bar
            with Horizontal(classes="button-bar"):
                yield Button("Back", id="btn-back", variant="default")
                yield Button("Next: Status", id="btn-next-status", variant="primary")

        yield Footer()

    def on_mount(self) -> None:
        """Initialize table columns and trigger status query."""
        table = self.query_one("#table-image-triggers", DataTable)
        table.add_columns("IMAGE", "TRIGGER", "SCHEDULER", "LAST BUILD")
        self.refresh_triggers()

    def refresh_triggers(self) -> None:
        """Trigger background worker to query custom images trigger status."""
        self.run_worker(self._load_triggers_worker(), exclusive=True, name="cicd_load_triggers")

    async def _load_triggers_worker(self) -> None:
        """Query image triggers and populate DataTable."""
        table = self.query_one("#table-image-triggers", DataTable)
        log_widget = self.query_one("#triggers-log", TerraformLog)

        log_widget.write_line("[dim]Scanning custom images and querying Cloud Build triggers...[/dim]")
        try:
            statuses = await list_image_trigger_status(self.config.project_id, self.config.region)
            self.image_statuses = statuses

            table.clear()
            for item in statuses:
                img_name = item["image_name"]
                trig_str = "[green]✅ configured[/green]" if item["trigger_exists"] else "[red]❌ not set up[/red]"
                sched_str = "[green]✅ weekly[/green]" if item["scheduler_exists"] else "[dim]❌ none[/dim]"
                last_build = "-"
                table.add_row(img_name, trig_str, sched_str, last_build, key=img_name)

            if statuses:
                # Default selection to first image if none selected
                if not self.selected_image or self.selected_image not in [s["image_name"] for s in statuses]:
                    self.selected_image = statuses[0]["image_name"]
                self._update_selected_image_ui()
            else:
                self.selected_image = None
                self._update_selected_image_ui()

            log_widget.write_line(f"[green]✓ Discovered {len(statuses)} custom image(s).[/green]")
        except Exception as exc:
            log_widget.write_line(f"[bold red]❌ Error querying image triggers:[/] {exc}")
            self.notify(f"Error querying triggers: {exc}", severity="error")

    def _update_selected_image_ui(self) -> None:
        """Update selected image label and enable/disable contextual buttons."""
        lbl = self.query_one("#lbl-selected-img", Label)
        btn_setup = self.query_one("#btn-setup-trigger", Button)
        btn_manual = self.query_one("#btn-manual-build", Button)

        if self.selected_image:
            lbl.update(f"Selected Image: [bold cyan]{self.selected_image}[/bold cyan]")
            btn_setup.disabled = False

            # Check if trigger exists for manual build
            selected_stat = next((s for s in self.image_statuses if s["image_name"] == self.selected_image), None)
            if selected_stat and selected_stat.get("trigger_exists"):
                btn_manual.disabled = False
            else:
                btn_manual.disabled = True
        else:
            lbl.update("Selected Image: [dim]None[/dim]")
            btn_setup.disabled = True
            btn_manual.disabled = True

    def on_data_table_row_selected(self, event: DataTable.RowSelected) -> None:
        """Handle row selection via Enter/click."""
        if event.row_key and event.row_key.value:
            self.selected_image = str(event.row_key.value)
            self._update_selected_image_ui()

    def on_data_table_row_highlighted(self, event: DataTable.RowHighlighted) -> None:
        """Handle row cursor movement."""
        if event.row_key and event.row_key.value:
            self.selected_image = str(event.row_key.value)
            self._update_selected_image_ui()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle screen button clicks."""
        if event.button.id == "btn-back":
            if len(self.app.screen_stack) > 1:
                self.app.pop_screen()
            else:
                from installer.screens.cicd.prerequisites import CICDPrerequisites

                self.app.push_screen(CICDPrerequisites(self.config))
        elif event.button.id == "btn-refresh-triggers":
            self.refresh_triggers()
        elif event.button.id == "btn-setup-trigger":
            self._start_setup_single_trigger()
        elif event.button.id == "btn-setup-all":
            self._start_setup_all_missing()
        elif event.button.id == "btn-manual-build":
            self._start_manual_build()
        elif event.button.id == "btn-next-status":
            from installer.screens.cicd.status import CICDStatus

            self.app.push_screen(CICDStatus(self.config))

    def _get_form_inputs(self) -> tuple[str, str]:
        """Read and validate repo URL and branch from form inputs."""
        repo_url = self.query_one("#input-repo-url", Input).value.strip()
        branch = self.query_one("#input-branch", Input).value.strip() or "main"
        return repo_url, branch

    def _start_setup_single_trigger(self) -> None:
        """Initiate setup for currently selected image."""
        if not self.selected_image:
            self.notify("Please select an image first.", severity="warning")
            return

        repo_url, branch = self._get_form_inputs()
        if not repo_url:
            self.notify("GitHub Repository URL is required.", severity="error")
            self.query_one("#input-repo-url", Input).focus()
            return

        self.run_worker(
            self._setup_single_worker(self.selected_image, repo_url, branch),
            exclusive=True,
            name="cicd_setup_single",
        )

    async def _setup_single_worker(self, image_name: str, repo_url: str, branch: str) -> None:
        """Worker executing setup_image_trigger for a single image."""
        log_widget = self.query_one("#triggers-log", TerraformLog)
        log_widget.write_line("\n[bold cyan]========================================[/bold cyan]")
        log_widget.write_line(f"[bold cyan]Setting up CI/CD pipeline for: {image_name}[/bold cyan]")
        log_widget.write_line(f"Repository: {repo_url} (branch: {branch})")
        log_widget.write_line("[bold cyan]========================================[/bold cyan]")

        try:
            result = await setup_image_trigger(
                project_id=self.config.project_id,
                region=self.config.region,
                image_name=image_name,
                repo_url=repo_url,
                branch=branch,
                connection_name=self.config.connection_name,
                registry_name=self.config.registry_name,
            )
            log_widget.write_line(f"[green]✓ Repository Link created: {result.get('repo_link')}[/green]")
            log_widget.write_line(f"[green]✓ Cloud Build Trigger created: {result.get('trigger')}[/green]")
            log_widget.write_line(f"[green]✓ Weekly Scheduler Job created: {result.get('scheduler')}[/green]")
            log_widget.write_line(f"[bold green]✅ CI/CD Setup Complete for {image_name}![/bold green]")
            self.notify(f"CI/CD configured for {image_name}!", severity="information")
            await self._load_triggers_worker()
        except Exception as exc:
            log_widget.write_line(f"[bold red]❌ Setup failed for {image_name}:[/] {exc}")
            self.notify(f"Setup failed: {exc}", severity="error")

    def _start_setup_all_missing(self) -> None:
        """Initiate batch setup for all unconfigured images."""
        repo_url, branch = self._get_form_inputs()
        if not repo_url:
            self.notify("GitHub Repository URL is required for batch setup.", severity="error")
            self.query_one("#input-repo-url", Input).focus()
            return

        self.run_worker(
            self._setup_all_worker(repo_url, branch),
            exclusive=True,
            name="cicd_setup_all",
        )

    async def _setup_all_worker(self, repo_url: str, branch: str) -> None:
        """Worker executing setup_image_trigger sequentially for all unconfigured images."""
        log_widget = self.query_one("#triggers-log", TerraformLog)
        missing_images = [
            item["image_name"]
            for item in self.image_statuses
            if not item.get("trigger_exists") or not item.get("scheduler_exists")
        ]

        if not missing_images:
            log_widget.write_line("[yellow]All custom images already have triggers and schedulers configured.[/yellow]")
            self.notify("All images already configured.", severity="information")
            return

        log_widget.write_line("\n[bold cyan]========================================[/bold cyan]")
        log_widget.write_line(f"[bold cyan]Batch Configuring CI/CD for {len(missing_images)} Images...[/bold cyan]")
        log_widget.write_line("[bold cyan]========================================[/bold cyan]")

        success_count = 0
        for img in missing_images:
            log_widget.write_line(f"\n[cyan]Configuring CI/CD for {img}...[/cyan]")
            try:
                await setup_image_trigger(
                    project_id=self.config.project_id,
                    region=self.config.region,
                    image_name=img,
                    repo_url=repo_url,
                    branch=branch,
                    connection_name=self.config.connection_name,
                    registry_name=self.config.registry_name,
                )
                log_widget.write_line(f"[green]✓ {img} configured successfully.[/green]")
                success_count += 1
            except Exception as exc:
                log_widget.write_line(f"[bold red]❌ Failed to configure {img}:[/] {exc}")

        log_widget.write_line(f"\n[bold green]✅ Batch setup completed ({success_count}/{len(missing_images)} successful).[/bold green]")
        self.notify(f"Batch setup completed ({success_count}/{len(missing_images)}).", severity="information")
        await self._load_triggers_worker()

    def _start_manual_build(self) -> None:
        """Trigger a manual build for the selected image."""
        if not self.selected_image:
            self.notify("Please select an image first.", severity="warning")
            return

        _, branch = self._get_form_inputs()
        self.run_worker(
            self._manual_build_worker(self.selected_image, branch),
            exclusive=True,
            name="cicd_manual_build",
        )

    async def _manual_build_worker(self, image_name: str, branch: str) -> None:
        """Worker triggering gcloud builds triggers run."""
        log_widget = self.query_one("#triggers-log", TerraformLog)
        trigger_name = f"{image_name}-build"

        log_widget.write_line("\n[bold cyan]========================================[/bold cyan]")
        log_widget.write_line(f"[bold cyan]Triggering Manual Build for {trigger_name} (branch: {branch})...[/bold cyan]")
        log_widget.write_line("[bold cyan]========================================[/bold cyan]")

        try:
            await gcloud(
                "builds",
                "triggers",
                "run",
                trigger_name,
                f"--region={self.config.region}",
                f"--branch={branch}",
                project=self.config.project_id,
            )
            log_widget.write_line(f"[bold green]✅ Build run successfully initiated for trigger '{trigger_name}'![/bold green]")
            log_widget.write_line("[dim]Check Google Cloud Build console for live build progress and streaming logs.[/dim]")
            self.notify(f"Manual build triggered for {image_name}!", severity="information")
        except Exception as exc:
            log_widget.write_line(f"[bold red]❌ Failed to trigger manual build:[/] {exc}")
            self.notify(f"Failed to trigger build: {exc}", severity="error")
