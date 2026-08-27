"""Home screen with phase navigation for the Workstation Installer application."""

from textual.app import ComposeResult
from textual.containers import Container, Vertical
from textual.screen import Screen
from textual.widgets import Button, Footer, Header, Label, Static


class HomeScreen(Screen):
    """Main home screen providing entry points to all installer lifecycle phases."""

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
        width: 76;
        max-width: 95%;
        height: auto;
        border: double $primary;
        background: $surface;
        padding: 2 3;
    }
    #home-title {
        width: 100%;
        text-align: center;
        text-style: bold;
        color: $primary;
        padding-bottom: 1;
        border-bottom: solid $secondary;
        margin-bottom: 1;
    }
    #home-description {
        width: 100%;
        padding: 0 0 1 0;
    }
    .home-menu {
        width: 100%;
        height: auto;
        margin-top: 1;
    }
    .menu-button {
        width: 100%;
        margin-bottom: 1;
    }
    """

    def compose(self) -> ComposeResult:
        yield Header()
        with Container(id="home-container"):
            with Vertical(id="home-content"):
                yield Label("🚀 My Workstation Installer", id="home-title")
                yield Static(
                    "[bold]Cloud Workstations Platform Installer for Argolis[/bold]\n\n"
                    "Select a lifecycle phase below to begin setup, configuration, or management:\n",
                    id="home-description",
                )
                with Vertical(classes="home-menu"):
                    yield Button(
                        "1. Admin Bootstrap (Phase 1) — IAM & Core Setup",
                        id="btn-admin-bootstrap",
                        variant="primary",
                        classes="menu-button",
                    )
                    yield Button(
                        "2. User Foundation (Phase 2) — Network & Clusters",
                        id="btn-user-foundation",
                        variant="primary",
                        classes="menu-button",
                    )
                    yield Button(
                        "3. Workstation Lifecycle (Phase 3) — Create & Manage",
                        id="btn-workstation",
                        variant="primary",
                        classes="menu-button",
                    )
                    yield Button(
                        "4. CI/CD Pipeline Automation (Phase 4) — Cloud Build Triggers",
                        id="btn-cicd",
                        variant="primary",
                        classes="menu-button",
                    )
                    yield Button(
                        "Quit",
                        id="btn-quit",
                        variant="default",
                        classes="menu-button",
                    )
        yield Footer()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle navigation button selections."""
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
        elif event.button.id == "btn-quit":
            self.app.exit()
