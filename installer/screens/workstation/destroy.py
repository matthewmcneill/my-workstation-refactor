"""Workstation teardown and destroy confirmation screen."""

import asyncio
from pathlib import Path
import shutil
from typing import Any

from textual.app import ComposeResult
from textual.containers import Container, Horizontal, Vertical, VerticalScroll
from textual.screen import Screen
from textual.widgets import Button, Footer, Header, Label, Static, Switch
from textual.worker import Worker

from installer.core.config import PhaseConfig
from installer.core.gcloud import ensure_adc_or_token, gcloud
from installer.core.terraform import terraform_stream
from installer.widgets.terraform_log import TerraformLog


class WorkstationDestroy(Screen):
    """Screen for safely destroying a single Cloud Workstation and cleaning up state."""

    DEFAULT_CSS = """
    WorkstationDestroy {
        align: center top;
        background: $background;
    }
    #destroy-container {
        width: 92;
        max-width: 98%;
        height: 1fr;
        margin: 1 1;
        padding: 1 2;
        background: $surface;
        border: solid $error;
    }
    #destroy-scroll {
        height: 1fr;
    }
    #destroy-title {
        text-style: bold;
        color: $error;
        text-align: center;
        margin-bottom: 1;
    }
    #destroy-status {
        text-style: bold;
        color: $accent;
        padding: 0 1;
        margin-bottom: 1;
    }
    .warning-panel {
        border: round $error;
        background: $panel;
        padding: 1 2;
        margin: 1 0;
        height: auto;
    }
    .warning-title {
        text-style: bold;
        color: $error;
        margin-bottom: 1;
    }
    .warning-details {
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
    #destroy-summary {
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

    def __init__(
        self,
        workstation_name: str = "",
        project_id: str | None = None,
        id: str | None = None,
    ) -> None:
        super().__init__(id=id)
        self.workstation_name = workstation_name
        self.project_id = project_id or ""
        self.ws_details: dict[str, Any] = {}
        self._destroy_worker: Worker | None = None

    def compose(self) -> ComposeResult:
        yield Header()
        with Vertical(id="destroy-container"):
            yield Label("🗑️ Destroy Cloud Workstation", id="destroy-title")
            yield Static("Review workstation details and confirm permanent teardown.", id="destroy-status")

            with VerticalScroll(id="destroy-scroll"):
                # Warning & Details Panel
                with Vertical(id="warning-panel", classes="warning-panel"):
                    yield Label("⚠️ Destruction Target", classes="warning-title")
                    yield Static(self._format_ws_details(), id="ws-details-text", classes="warning-details")

                # Options Switch
                with Horizontal(id="switch-row", classes="switch-row"):
                    yield Label(
                        "Delete Terraform GCS state bucket and remove local directory after destroy:",
                        classes="switch-label",
                    )
                    yield Switch(value=True, id="switch-delete-state")

                # Streaming log widget
                yield TerraformLog(id="destroy-tf-log")

                # Summary card (hidden until teardown complete)
                with Vertical(id="destroy-summary", classes="hidden"):
                    yield Label("🎉 Workstation Successfully Destroyed!", classes="summary-title")
                    yield Static("", id="summary-details")

            # Button bar
            with Horizontal(classes="button-bar"):
                yield Button("Cancel", id="btn-cancel", variant="default")
                yield Button("Confirm Destroy", id="btn-destroy", variant="error")
                yield Button("Done", id="btn-done", variant="primary", classes="hidden")

        yield Footer()

    def on_mount(self) -> None:
        """Load workstation configuration details from disk."""
        cfg = PhaseConfig()
        ws_dir = cfg.repo_root / "terraform" / "active-workstations" / self.workstation_name
        tfvars_path = ws_dir / "terraform.tfvars"

        if tfvars_path.is_file():
            self.ws_details = cfg.read_tfvars(tfvars_path)
            if not self.project_id and "project_id" in self.ws_details:
                self.project_id = str(self.ws_details["project_id"])

        if not self.project_id:
            self.project_id = cfg.detect_project() or "my-project"

        self.query_one("#ws-details-text", Static).update(self._format_ws_details())

    def _format_ws_details(self) -> str:
        """Format workstation configuration details for confirmation."""
        display_name = self.ws_details.get("workstation_display_name", self.workstation_name)
        image = self.ws_details.get("workstation_image", "unknown")
        user = self.ws_details.get("workstation_user", "unknown")
        machine = self.ws_details.get("machine_type", "unknown")
        disk = self.ws_details.get("workstation_disk_size", "unknown")

        return (
            f"• Workstation ID:   [bold cyan]{self.workstation_name}[/]\n"
            f"• Display Name:     [bold]{display_name}[/]\n"
            f"• User:             [cyan]{user}[/]\n"
            f"• Machine Type:     [cyan]{machine}[/] (Disk: {disk}GB)\n"
            f"• Image:            [dim]{image}[/dim]\n"
            f"• Local Directory:  [dim]terraform/active-workstations/{self.workstation_name}/[/dim]\n\n"
            "[bold red]This will permanently destroy the workstation instance, host configuration, "
            "and revoke the user's IAM access.[/bold red]"
        )

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle destroy screen actions."""
        if event.button.id == "btn-cancel":
            if self._destroy_worker and not self._destroy_worker.is_finished:
                self._destroy_worker.cancel()
                self.notify("Destroy worker cancelled.", severity="warning")
            self.app.pop_screen()

        elif event.button.id == "btn-destroy":
            # Disable confirmation controls and launch worker
            self.query_one("#btn-destroy", Button).disabled = True
            self.query_one("#btn-cancel", Button).disabled = True
            self.query_one("#switch-delete-state", Switch).disabled = True
            self._destroy_worker = self.run_worker(
                self._execute_destroy(),
                exclusive=True,
                name="ws_destroy_task",
            )

        elif event.button.id == "btn-done":
            self._return_to_dashboard()

    async def _execute_destroy(self) -> None:
        """Execute terraform destroy and state cleanup."""
        log_widget = self.query_one("#destroy-tf-log", TerraformLog)
        status_lbl = self.query_one("#destroy-status", Static)
        delete_state = self.query_one("#switch-delete-state", Switch).value

        cfg = PhaseConfig()
        admin_cfg = cfg.read_admin_config() or {}
        tfstate_project = self.ws_details.get("tfstate_project") or admin_cfg.get("tfstate_project", "")
        ws_dir = cfg.repo_root / "terraform" / "active-workstations" / self.workstation_name
        state_bucket = f"tfstate-{self.project_id}" if tfstate_project else f"{self.project_id}-ws-{self.workstation_name}-tfstate"
        state_prefix = f"ws-{self.workstation_name}"
        effective_project = tfstate_project or self.project_id

        try:
            status_lbl.update(f"Destroying workstation '{self.workstation_name}'...")
            log_widget.write_line("[bold red]========================================[/bold red]")
            log_widget.write_line(f"[bold red]Destroying Workstation: {self.workstation_name}[/bold red]")
            log_widget.write_line("[bold red]========================================[/bold red]")

            if not ws_dir.is_dir():
                raise FileNotFoundError(f"Workstation directory {ws_dir} does not exist.")

            # Auth credentials
            env_vars = await ensure_adc_or_token(self.project_id)

            # Re-init if needed
            log_widget.write_line("Initializing Terraform backend...")
            init_args = ["init", f"-backend-config=bucket={state_bucket}"]
            if tfstate_project:
                init_args.append(f"-backend-config=prefix={state_prefix}")
            init_code = await terraform_stream(
                *init_args,
                cwd=ws_dir,
                on_output=log_widget.write_line,
                env=env_vars,
            )
            if init_code != 0:
                log_widget.write_line(f"[yellow]Warning: terraform init returned code {init_code}. Continuing destroy...[/yellow]")

            # Run terraform destroy
            log_widget.write_line("\n[bold red]─── Executing terraform destroy -auto-approve ───[/bold red]")
            destroy_code = await terraform_stream(
                "destroy",
                "-auto-approve",
                cwd=ws_dir,
                on_output=log_widget.write_line,
                env=env_vars,
            )
            if destroy_code != 0:
                raise RuntimeError(f"terraform destroy failed with exit code {destroy_code}")

            # Optional State and directory cleanup
            if delete_state:
                if tfstate_project:
                    log_widget.write_line(f"\nDeleting remote state objects at gs://{state_bucket}/{state_prefix}...")
                    try:
                        await gcloud("storage", "rm", "-r", f"gs://{state_bucket}/{state_prefix}", project=effective_project)
                        log_widget.write_line(f"[green]✓ State objects at gs://{state_bucket}/{state_prefix} deleted.[/green]")
                    except Exception as b_err:
                        log_widget.write_line(f"[yellow]Warning: Could not delete state objects: {b_err}[/yellow]")
                else:
                    log_widget.write_line(f"\nDeleting remote state bucket gs://{state_bucket}...")
                    try:
                        await gcloud("storage", "rm", "-r", f"gs://{state_bucket}", project=self.project_id)
                        log_widget.write_line(f"[green]✓ State bucket gs://{state_bucket} deleted.[/green]")
                    except Exception as b_err:
                        log_widget.write_line(f"[yellow]Warning: Could not delete state bucket: {b_err}[/yellow]")

                log_widget.write_line(f"Deleting local workspace directory {ws_dir}...")
                try:
                    shutil.rmtree(ws_dir, ignore_errors=True)
                    log_widget.write_line(f"[green]✓ Local directory {ws_dir.name} deleted.[/green]")
                except Exception as d_err:
                    log_widget.write_line(f"[yellow]Warning: Could not delete local directory: {d_err}[/yellow]")

            # Teardown complete
            status_lbl.update("[green]Teardown complete! 🎉[/green]")
            log_widget.write_line("\n[bold green]========================================[/bold green]")
            log_widget.write_line(f"[bold green]✅ Workstation '{self.workstation_name}' destroyed successfully.[/bold green]")
            log_widget.write_line("[bold green]========================================[/bold green]")

            summary_text = (
                f"[bold]Workstation Name:[/] [cyan]{self.workstation_name}[/]\n"
                f"[bold]State Bucket:[/]     {'Deleted' if delete_state else 'Preserved'}\n"
                f"[bold]Local Workspace:[/]  {'Deleted' if delete_state else 'Preserved'}\n\n"
                "The workstation infrastructure has been completely removed from Google Cloud."
            )
            self.query_one("#summary-details", Static).update(summary_text)
            self.query_one("#destroy-summary", Vertical).remove_class("hidden")

            # Update buttons
            self.query_one("#btn-cancel", Button).add_class("hidden")
            self.query_one("#btn-destroy", Button).add_class("hidden")
            done_btn = self.query_one("#btn-done", Button)
            done_btn.remove_class("hidden")
            done_btn.disabled = False

        except Exception as exc:
            status_lbl.update(f"[bold red]Teardown Failed:[/] {exc}")
            log_widget.write_line(f"\n[bold red]❌ Teardown Error:[/] {exc}")
            self.notify(f"Destroy failed: {exc}", severity="error", timeout=10)
            self.query_one("#btn-destroy", Button).disabled = False
            self.query_one("#btn-cancel", Button).disabled = False
            self.query_one("#switch-delete-state", Switch).disabled = False

    def _return_to_dashboard(self) -> None:
        """Pop back to WorkstationDashboard and trigger data refresh."""
        from installer.screens.role_selector import RoleSelector
        from installer.screens.workstation.dashboard import WorkstationDashboard

        dashboard_screen = None
        for s in self.app.screen_stack:
            if isinstance(s, WorkstationDashboard):
                dashboard_screen = s
                break

        if dashboard_screen:
            while self.app.screen is not dashboard_screen and len(self.app.screen_stack) > 1:
                self.app.pop_screen()
            dashboard_screen.refresh_workstations()
        else:
            while len(self.app.screen_stack) > 1 and not isinstance(self.app.screen, RoleSelector):
                self.app.pop_screen()
            if not isinstance(self.app.screen, RoleSelector):
                self.app.push_screen("role_selector")
