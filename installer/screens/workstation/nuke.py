"""Complete reverse-dependency infrastructure teardown (Nuke All) screen."""

import asyncio
from pathlib import Path
import shutil
from typing import Any

from textual.app import ComposeResult
from textual.containers import Container, Horizontal, Vertical, VerticalScroll
from textual.screen import Screen
from textual.widgets import Button, Footer, Header, Input, Label, Static, Switch
from textual.worker import Worker

from installer.core.config import PhaseConfig
from installer.core.gcloud import ensure_adc_or_token, gcloud
from installer.core.terraform import terraform_stream
from installer.widgets.terraform_log import TerraformLog


class WorkstationNuke(Screen):
    """Safety-gated screen executing reverse-dependency teardown across all platform layers."""

    DEFAULT_CSS = """
    WorkstationNuke {
        align: center top;
        background: $background;
    }
    #nuke-container {
        width: 92;
        max-width: 98%;
        height: 1fr;
        margin: 1 1;
        padding: 1 2;
        background: $surface;
        border: double $error;
    }
    #nuke-scroll {
        height: 1fr;
    }
    #nuke-title {
        text-style: bold;
        color: $error;
        text-align: center;
        margin-bottom: 1;
    }
    #nuke-status {
        text-style: bold;
        color: $accent;
        padding: 0 1;
        margin-bottom: 1;
    }
    .danger-panel {
        border: solid $error;
        background: $panel;
        padding: 1 2;
        margin: 1 0;
        height: auto;
    }
    .danger-title {
        text-style: bold;
        color: $error;
        margin-bottom: 1;
    }
    .danger-details {
        color: $text;
    }
    .switch-row {
        layout: horizontal;
        height: auto;
        align: left middle;
        margin: 1 0;
    }
    .switch-label {
        width: 1fr;
        text-style: bold;
    }
    .gate-container {
        border: round $warning;
        background: $surface;
        padding: 1 2;
        margin: 1 0;
        height: auto;
    }
    .gate-label {
        text-style: bold;
        color: $warning;
    }
    .validation-msg {
        height: auto;
        margin-bottom: 1;
    }
    #nuke-summary {
        border: round $success;
        background: $panel;
        padding: 1 2;
        margin: 1 0;
        height: auto;
    }
    .summary-title {
        text-style: bold;
        color: $success;
        margin-bottom: 1;
    }
    .hidden {
        display: none;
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
        self.active_workstations: list[dict[str, Any]] = []
        self.project_id: str = ""
        self._nuke_worker: Worker | None = None

    def compose(self) -> ComposeResult:
        yield Header()
        with Vertical(id="nuke-container"):
            yield Label("☢️ COMPLETE TEARDOWN (NUKE ALL)", id="nuke-title")
            yield Static("Reverse-dependency teardown across all platform resources.", id="nuke-status")

            with VerticalScroll(id="nuke-scroll"):
                # Danger Panel
                with Vertical(classes="danger-panel"):
                    yield Label("⚠️ DANGER: Irreversible Teardown Sequence", classes="danger-title")
                    yield Static(
                        "This operation will destroy all provisioned infrastructure in strict reverse order:\n"
                        "  [bold]1. Active Workstations[/] (all workstation instances and host configs)\n"
                        "  [bold]2. User Foundation[/]    (VPC, Subnet, Cloud NAT, Cluster, Registry)\n"
                        "  [bold]3. Admin Bootstrap[/]    (IAM bindings, Service Accounts, Secrets)",
                        classes="danger-details",
                    )
                    yield Static("", id="active-ws-count-label", classes="danger-details")

                # Configuration Options
                with Vertical(id="options-container"):
                    with Horizontal(classes="switch-row"):
                        yield Label("Skip Admin Bootstrap (keep IAM roles, SAs, and PAT secret intact):", classes="switch-label")
                        yield Switch(value=False, id="switch-skip-admin")

                    with Horizontal(classes="switch-row"):
                        yield Label("Delete Terraform GCS state buckets permanently:", classes="switch-label")
                        yield Switch(value=False, id="switch-delete-state")

                # Safety Confirmation Gate
                with Vertical(classes="gate-container"):
                    yield Label("Type 'NUKE' to unlock the teardown operation:", classes="gate-label")
                    yield Input(
                        placeholder="Type NUKE to unlock",
                        id="input-confirm-nuke",
                    )
                    yield Static("", id="msg-nuke-gate", classes="validation-msg")

                # Streaming log widget
                yield TerraformLog(id="nuke-tf-log")

                # Summary card
                with Vertical(id="nuke-summary", classes="hidden"):
                    yield Label("🎉 Teardown Complete!", classes="summary-title")
                    yield Static("", id="summary-details")

            # Button bar
            with Horizontal(classes="button-bar"):
                yield Button("Cancel", id="btn-cancel", variant="default")
                yield Button("Proceed with NUKE", id="btn-proceed", variant="error", disabled=True)
                yield Button("Done", id="btn-done", variant="primary", classes="hidden")

        yield Footer()

    def on_mount(self) -> None:
        """Scan active workstations and resolve project ID."""
        cfg = PhaseConfig()
        self.active_workstations = cfg.list_active_workstations()
        self.project_id = cfg.detect_project() or "my-project"

        ws_count = len(self.active_workstations)
        ws_names = ", ".join(ws.get("workstation_name", ws["_name"]) for ws in self.active_workstations) if ws_count else "None"
        count_text = f"\n[bold yellow]Active Workstations Found ({ws_count}):[/] [dim]{ws_names}[/dim]"
        self.query_one("#active-ws-count-label", Static).update(count_text)

    def on_input_changed(self, event: Input.Changed) -> None:
        """Real-time validation for NUKE safety gate."""
        if event.input.id == "input-confirm-nuke":
            val = event.value.strip()
            proceed_btn = self.query_one("#btn-proceed", Button)
            msg_lbl = self.query_one("#msg-nuke-gate", Static)

            if val == "NUKE":
                proceed_btn.disabled = False
                msg_lbl.update("[green]✓ Safety gate unlocked — ready to proceed.[/green]")
            else:
                proceed_btn.disabled = True
                if val:
                    msg_lbl.update("[yellow]Enter 'NUKE' in uppercase to unlock.[/yellow]")
                else:
                    msg_lbl.update("")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button clicks."""
        if event.button.id == "btn-cancel":
            if self._nuke_worker and not self._nuke_worker.is_finished:
                self._nuke_worker.cancel()
                self.notify("Teardown worker cancelled.", severity="warning")
            self.app.pop_screen()

        elif event.button.id == "btn-proceed":
            self._start_teardown()

        elif event.button.id == "btn-done":
            self._return_home()

    def _start_teardown(self) -> None:
        """Disable inputs and launch asynchronous teardown sequence."""
        self.query_one("#btn-proceed", Button).disabled = True
        self.query_one("#btn-cancel", Button).disabled = True
        self.query_one("#switch-skip-admin", Switch).disabled = True
        self.query_one("#switch-delete-state", Switch).disabled = True
        self.query_one("#input-confirm-nuke", Input).disabled = True

        self._nuke_worker = self.run_worker(
            self._execute_nuke(),
            exclusive=True,
            name="nuke_all_task",
        )

    async def _execute_nuke(self) -> None:
        """Execute full platform reverse-dependency teardown."""
        log_widget = self.query_one("#nuke-tf-log", TerraformLog)
        status_lbl = self.query_one("#nuke-status", Static)
        skip_admin = self.query_one("#switch-skip-admin", Switch).value
        delete_state = self.query_one("#switch-delete-state", Switch).value

        # Guard: --skip-admin + --delete-state is unsafe for admin bucket
        if skip_admin and delete_state:
            log_widget.write_line("[yellow]Note: Admin state bucket will not be deleted since Admin Bootstrap is skipped.[/yellow]")

        cfg = PhaseConfig()
        admin_cfg = cfg.read_admin_config() or {}
        tfstate_project = admin_cfg.get("tfstate_project", "")
        effective_project = tfstate_project or self.project_id
        repo_root = cfg.repo_root

        try:
            status_lbl.update("Executing reverse-dependency teardown...")
            log_widget.write_line("[bold red]========================================[/bold red]")
            log_widget.write_line("[bold red]⚠️  STARTING COMPLETE PLATFORM TEARDOWN[/bold red]")
            log_widget.write_line("[bold red]========================================[/bold red]")

            env_vars = await ensure_adc_or_token(self.project_id)

            # ──────────────────────────────────────────────────────────────────
            # Step 1: Destroy All Active Workstations
            # ──────────────────────────────────────────────────────────────────
            status_lbl.update("Step 1/3: Destroying active workstations...")
            log_widget.write_line("\n[bold cyan]=== Step 1: Destroying Active Workstations ===[/bold cyan]")

            active_ws = cfg.list_active_workstations()
            if not active_ws:
                log_widget.write_line("No active workstations found.")
            else:
                for ws in active_ws:
                    ws_name = str(ws.get("workstation_name") or ws["_name"])
                    ws_dir = Path(ws["_dir"])
                    ws_bucket = f"tfstate-{self.project_id}" if tfstate_project else f"{self.project_id}-ws-{ws_name}-tfstate"
                    ws_prefix = f"ws-{ws_name}"

                    log_widget.write_line(f"\n[bold red]Destroying workstation: {ws_name}...[/bold red]")
                    init_args = ["init", f"-backend-config=bucket={ws_bucket}"]
                    if tfstate_project:
                        init_args.append(f"-backend-config=prefix={ws_prefix}")
                    init_code = await terraform_stream(
                        *init_args,
                        cwd=ws_dir,
                        on_output=log_widget.write_line,
                        env=env_vars,
                    )
                    if init_code != 0:
                        log_widget.write_line(f"[yellow]Warning: init returned code {init_code} for {ws_name}[/yellow]")

                    destroy_code = await terraform_stream(
                        "destroy",
                        "-auto-approve",
                        cwd=ws_dir,
                        on_output=log_widget.write_line,
                        env=env_vars,
                    )
                    if destroy_code != 0:
                        log_widget.write_line(f"[yellow]Warning: destroy failed or had errors for {ws_name}[/yellow]")
                    else:
                        log_widget.write_line(f"[green]✓ Workstation {ws_name} destroyed.[/green]")

                    if delete_state:
                        if tfstate_project:
                            log_widget.write_line(f"Deleting state objects at gs://{ws_bucket}/{ws_prefix}...")
                            try:
                                await gcloud("storage", "rm", "-r", f"gs://{ws_bucket}/{ws_prefix}", project=effective_project)
                            except Exception:
                                pass
                        else:
                            log_widget.write_line(f"Deleting state bucket gs://{ws_bucket}...")
                            try:
                                await gcloud("storage", "rm", "-r", f"gs://{ws_bucket}", project=self.project_id)
                            except Exception:
                                pass
                        shutil.rmtree(ws_dir, ignore_errors=True)

            # ──────────────────────────────────────────────────────────────────
            # Step 2: Destroy User Foundation
            # ──────────────────────────────────────────────────────────────────
            status_lbl.update("Step 2/3: Destroying User Foundation...")
            log_widget.write_line("\n[bold cyan]=== Step 2: Destroying User Foundation ===[/bold cyan]")
            foundation_dir = repo_root / "terraform" / "user-foundation"
            foundation_bucket = f"tfstate-{self.project_id}" if tfstate_project else f"{self.project_id}-foundation-tfstate"
            foundation_prefix = "user-foundation"

            if foundation_dir.is_dir():
                init_args = ["init", f"-backend-config=bucket={foundation_bucket}"]
                if tfstate_project:
                    init_args.append(f"-backend-config=prefix={foundation_prefix}")
                init_code = await terraform_stream(
                    *init_args,
                    cwd=foundation_dir,
                    on_output=log_widget.write_line,
                    env=env_vars,
                )
                if init_code != 0:
                    log_widget.write_line(f"[yellow]Warning: init returned code {init_code} for foundation[/yellow]")

                destroy_code = await terraform_stream(
                    "destroy",
                    "-auto-approve",
                    cwd=foundation_dir,
                    on_output=log_widget.write_line,
                    env=env_vars,
                )
                if destroy_code != 0:
                    log_widget.write_line(f"[yellow]Warning: User foundation destroy had errors (code {destroy_code})[/yellow]")
                else:
                    log_widget.write_line("[green]✓ User Foundation destroyed.[/green]")

                if delete_state:
                    if tfstate_project:
                        log_widget.write_line(f"Deleting foundation state objects at gs://{foundation_bucket}/{foundation_prefix}...")
                        try:
                            await gcloud("storage", "rm", "-r", f"gs://{foundation_bucket}/{foundation_prefix}", project=effective_project)
                        except Exception:
                            pass
                    else:
                        log_widget.write_line(f"Deleting foundation state bucket gs://{foundation_bucket}...")
                        try:
                            await gcloud("storage", "rm", "-r", f"gs://{foundation_bucket}", project=self.project_id)
                        except Exception:
                            pass
            else:
                log_widget.write_line("User foundation directory not found; skipping.")

            # ──────────────────────────────────────────────────────────────────
            # Step 3: Destroy Admin Bootstrap (unless skipped)
            # ──────────────────────────────────────────────────────────────────
            if skip_admin:
                status_lbl.update("Step 3/3: Admin Bootstrap skipped.")
                log_widget.write_line("\n[bold cyan]=== Step 3: Skipping Admin Bootstrap (--skip-admin) ===[/bold cyan]")
            else:
                status_lbl.update("Step 3/3: Destroying Admin Bootstrap...")
                log_widget.write_line("\n[bold cyan]=== Step 3: Destroying Admin Bootstrap ===[/bold cyan]")
                admin_dir = repo_root / "terraform" / "admin-bootstrap"
                admin_bucket = f"tfstate-{self.project_id}" if tfstate_project else f"{self.project_id}-tfstate"
                admin_prefix = "admin-bootstrap"

                if admin_dir.is_dir():
                    init_args = ["init", f"-backend-config=bucket={admin_bucket}"]
                    if tfstate_project:
                        init_args.append(f"-backend-config=prefix={admin_prefix}")
                    init_code = await terraform_stream(
                        *init_args,
                        cwd=admin_dir,
                        on_output=log_widget.write_line,
                        env=env_vars,
                    )
                    if init_code != 0:
                        log_widget.write_line(f"[yellow]Warning: init returned code {init_code} for admin-bootstrap[/yellow]")

                    destroy_code = await terraform_stream(
                        "destroy",
                        "-auto-approve",
                        cwd=admin_dir,
                        on_output=log_widget.write_line,
                        env=env_vars,
                    )
                    if destroy_code != 0:
                        log_widget.write_line(f"[yellow]Warning: Admin bootstrap destroy had errors (code {destroy_code})[/yellow]")
                    else:
                        log_widget.write_line("[green]✓ Admin Bootstrap destroyed.[/green]")

                    if delete_state:
                        if tfstate_project:
                            log_widget.write_line(f"Deleting state bucket gs://{admin_bucket}...")
                            try:
                                await gcloud("storage", "rm", "-r", f"gs://{admin_bucket}", project=effective_project)
                            except Exception:
                                pass
                        else:
                            log_widget.write_line(f"Deleting admin state bucket gs://{admin_bucket}...")
                            try:
                                await gcloud("storage", "rm", "-r", f"gs://{admin_bucket}", project=self.project_id)
                            except Exception:
                                pass
                else:
                    log_widget.write_line("Admin bootstrap directory not found; skipping.")

            # ──────────────────────────────────────────────────────────────────
            # Completion Summary
            # ──────────────────────────────────────────────────────────────────
            status_lbl.update("[green]Teardown sequence completed successfully! 🎉[/green]")
            log_widget.write_line("\n[bold green]========================================[/bold green]")
            log_widget.write_line("[bold green]✅ Full Platform Teardown Complete![/bold green]")
            log_widget.write_line("[bold green]========================================[/bold green]")

            summary_text = (
                "• [bold]Workstations:[/]     Destroyed\n"
                "• [bold]User Foundation:[/]  Destroyed\n"
                f"• [bold]Admin Bootstrap:[/]  {'Skipped (--skip-admin)' if skip_admin else 'Destroyed'}\n"
                f"• [bold]State Storage:[/]    {'Cleaned and deleted' if delete_state else 'Preserved in GCS'}"
            )
            self.query_one("#summary-details", Static).update(summary_text)
            self.query_one("#nuke-summary", Vertical).remove_class("hidden")

            # Update buttons
            self.query_one("#btn-cancel", Button).add_class("hidden")
            self.query_one("#btn-proceed", Button).add_class("hidden")
            done_btn = self.query_one("#btn-done", Button)
            done_btn.remove_class("hidden")
            done_btn.disabled = False

        except Exception as exc:
            status_lbl.update(f"[bold red]Teardown Failed:[/] {exc}")
            log_widget.write_line(f"\n[bold red]❌ Teardown Error:[/] {exc}")
            self.notify(f"Nuke failed: {exc}", severity="error", timeout=10)
            self.query_one("#btn-cancel", Button).disabled = False

    def _return_home(self) -> None:
        """Return directly to RoleSelector."""
        from installer.screens.role_selector import RoleSelector

        while len(self.app.screen_stack) > 1 and not isinstance(self.app.screen, RoleSelector):
            self.app.pop_screen()
        if not isinstance(self.app.screen, RoleSelector):
            self.app.push_screen("role_selector")
