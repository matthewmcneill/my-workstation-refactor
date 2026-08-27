"""Workstation management dashboard displaying active workstations (Step 1 of Phase 3)."""

from typing import Any

from textual.app import ComposeResult
from textual.containers import Container, Horizontal, Vertical, VerticalScroll
from textual.screen import Screen
from textual.widgets import Button, DataTable, Footer, Header, Label, Static

from installer.core.config import PhaseConfig


class WorkstationDashboard(Screen):
    """Dashboard screen listing active Cloud Workstations with create, destroy, and nuke actions."""

    DEFAULT_CSS = """
    WorkstationDashboard {
        align: center top;
        background: $background;
    }
    #dashboard-container {
        width: 96;
        max-width: 98%;
        height: 1fr;
        margin: 1 1;
        padding: 1 2;
        background: $surface;
        border: solid $primary;
    }
    #dashboard-scroll {
        height: 1fr;
    }
    #dashboard-title {
        text-style: bold;
        color: $primary;
        text-align: center;
        margin-bottom: 1;
    }
    #dashboard-subtitle {
        color: $text-muted;
        margin-bottom: 1;
    }
    #table-container {
        width: 100%;
        height: auto;
        min-height: 8;
        max-height: 16;
        margin: 1 0;
    }
    #workstation-table {
        width: 100%;
        height: 100%;
        border: solid $secondary;
    }
    #empty-state-container {
        border: round $secondary;
        background: $panel;
        padding: 2;
        margin: 1 0;
        align: center middle;
        text-align: center;
        height: auto;
    }
    .empty-msg {
        text-align: center;
        color: $text-muted;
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
        self.selected_workstation: str | None = None
        self.workstations: list[dict[str, Any]] = []

    def compose(self) -> ComposeResult:
        yield Header()
        with Vertical(id="dashboard-container"):
            yield Label("🖥️ Active Workstations Dashboard", id="dashboard-title")
            yield Static(
                "Manage provisioned Cloud Workstations. Select an existing workstation to destroy "
                "or launch a new workstation with intelligent presets.",
                id="dashboard-subtitle",
            )

            with VerticalScroll(id="dashboard-scroll"):
                # Active Workstations Table Container
                with Vertical(id="table-container"):
                    yield DataTable(id="workstation-table", cursor_type="row")

                # Empty State (shown when no active workstations exist)
                with Vertical(id="empty-state-container", classes="hidden"):
                    yield Label("No workstations found.", classes="empty-msg")
                    yield Static(
                        "You have no active Cloud Workstations deployed in [dim]terraform/active-workstations/[/dim].\n"
                        "Click [bold cyan]+ Create[/bold cyan] below to launch your first workstation!",
                        classes="empty-msg",
                    )

            # Button Bar
            with Horizontal(classes="button-bar"):
                yield Button("Back", id="btn-back", variant="default")
                yield Button("☢ Nuke All", id="btn-nuke", variant="error")
                yield Button("Destroy", id="btn-destroy", variant="error", disabled=True)
                yield Button("+ Create", id="btn-create", variant="primary")

        yield Footer()

    def on_mount(self) -> None:
        """Initialize data table columns and load active workstations."""
        table = self.query_one("#workstation-table", DataTable)
        table.add_columns("NAME", "IMAGE", "MACHINE TYPE", "DISK SIZE")
        self.refresh_workstations()

    def on_screen_resume(self) -> None:
        """Refresh workstation list whenever returning to this dashboard."""
        self.refresh_workstations()

    def refresh_workstations(self) -> None:
        """Discover active workstations from disk and populate DataTable."""
        cfg = PhaseConfig()
        self.workstations = cfg.list_active_workstations()

        table = self.query_one("#workstation-table", DataTable)
        empty_container = self.query_one("#empty-state-container", Vertical)
        table_container = self.query_one("#table-container", Vertical)
        destroy_btn = self.query_one("#btn-destroy", Button)

        table.clear()
        self.selected_workstation = None
        destroy_btn.disabled = True

        if not self.workstations:
            empty_container.remove_class("hidden")
            table_container.add_class("hidden")
        else:
            empty_container.add_class("hidden")
            table_container.remove_class("hidden")

            for ws in self.workstations:
                name = str(ws.get("workstation_name") or ws.get("_name") or "unknown")
                raw_image = str(ws.get("workstation_image") or "default")
                # Format friendly image label
                image_label = raw_image.split("/")[-1] if "/" in raw_image else raw_image
                machine = str(ws.get("machine_type") or "e2-standard-4")
                disk = f"{ws.get('workstation_disk_size', 100)} GB"

                table.add_row(name, image_label, machine, disk, key=name)

            # If rows exist, default selection to the first row
            if self.workstations:
                first_name = str(self.workstations[0].get("workstation_name") or self.workstations[0].get("_name"))
                self.selected_workstation = first_name
                destroy_btn.disabled = False

    def on_data_table_row_selected(self, event: DataTable.RowSelected) -> None:
        """Handle row selection via Enter/Click."""
        if event.row_key and event.row_key.value:
            self.selected_workstation = str(event.row_key.value)
            self.query_one("#btn-destroy", Button).disabled = False

    def on_data_table_row_highlighted(self, event: DataTable.RowHighlighted) -> None:
        """Handle row cursor highlight."""
        if event.row_key and event.row_key.value:
            self.selected_workstation = str(event.row_key.value)
            self.query_one("#btn-destroy", Button).disabled = False

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button navigation actions."""
        if event.button.id == "btn-back":
            from installer.screens.home import HomeScreen

            # Pop back or navigate home
            if len(self.app.screen_stack) > 1:
                self.app.pop_screen()
            else:
                self.app.push_screen(HomeScreen())

        elif event.button.id == "btn-create":
            from installer.screens.workstation.create import WorkstationCreateImage

            self.app.push_screen(WorkstationCreateImage())

        elif event.button.id == "btn-destroy":
            if self.selected_workstation:
                from installer.screens.workstation.destroy import WorkstationDestroy

                self.app.push_screen(WorkstationDestroy(self.selected_workstation))
            else:
                self.notify("Please select a workstation to destroy.", severity="warning")

        elif event.button.id == "btn-nuke":
            from installer.screens.workstation.nuke import WorkstationNuke

            self.app.push_screen(WorkstationNuke())
