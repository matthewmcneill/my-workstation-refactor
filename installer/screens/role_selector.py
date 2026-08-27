"""Initial entry point screen allowing role selection."""

from textual.app import ComposeResult
from textual.containers import Vertical
from textual.screen import Screen
from textual.widgets import Button, Footer, Header, Label
from textual.binding import Binding

from installer.core.logging import get_log_path


class RoleSelector(Screen):
    """Initial screen for selecting Admin vs Tenant mode."""

    BINDINGS = [
        Binding("q", "quit", "Quit", show=True),
        Binding("l", "view_logs", "View Logs", show=True),
    ]

    DEFAULT_CSS = """
    RoleSelector {
        align: center middle;
        background: $background;
    }
    #role-container {
        width: 60;
        height: auto;
        padding: 2;
        background: $surface;
        border: solid $primary;
    }
    .role-title {
        text-style: bold;
        text-align: center;
        margin-bottom: 2;
        color: $text;
    }
    .role-btn {
        width: 1fr;
        height: 5;
        margin-bottom: 1;
    }
    .status-btn {
        width: 1fr;
        margin-top: 1;
    }
    """

    def compose(self) -> ComposeResult:
        yield Header()
        with Vertical(id="role-container"):
            yield Label("Select your Role", classes="role-title")
            
            yield Button(
                "🛡️ Admin Bootstrap\nSet up the GCP platform infrastructure. Requires admin@*.altostrat.com identity.",
                id="btn-admin",
                variant="error",
                classes="role-btn",
            )
            
            yield Button(
                "👤 Tenant User\nManage workstations and CI/CD. Requires user@gcp.altostrat.com identity.",
                id="btn-tenant",
                variant="primary",
                classes="role-btn",
            )
            
            yield Button("View Status", id="btn-status", variant="default", classes="status-btn")
            
        yield Footer()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "btn-admin":
            self.app.push_screen("admin_preflight")
        elif event.button.id == "btn-tenant":
            self.app.push_screen("workstation_dashboard")
        elif event.button.id == "btn-status":
            self.app.push_screen("home")

    def action_view_logs(self) -> None:
        """Show log file path notification."""
        log_path = get_log_path()
        self.notify(
            f"Logs are being written to:\n{log_path}",
            title="Log File Location",
            severity="information",
            timeout=8,
        )
