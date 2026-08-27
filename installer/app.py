"""Main Textual application shell for My Workstation Installer."""

from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.widgets import Footer, Header

from installer.screens.admin import (
    AdminConfigure,
    AdminDeploy,
    AdminPreflight,
    AdminReview,
)
from installer.screens.cicd import (
    CICDImageTriggers,
    CICDPrerequisites,
    CICDStatus,
)
from installer.screens.foundation import (
    FoundationConfigure,
    FoundationDeploy,
    FoundationPreflight,
    FoundationReview,
)
from installer.screens.home import HomeScreen
from installer.screens.role_selector import RoleSelector
from installer.screens.workstation import (
    WorkstationConfigure,
    WorkstationCreateImage,
    WorkstationDashboard,
    WorkstationDeploy,
    WorkstationDestroy,
    WorkstationNuke,
    WorkstationReview,
)


class WorkstationInstaller(App):
    """Interactive TUI Installer for Google Cloud Workstations on Argolis."""

    CSS_PATH = "styles/app.tcss"
    TITLE = "My Workstation Installer"
    SUB_TITLE = "GCP Cloud Workstations Platform"

    BINDINGS = [
        Binding("q", "quit", "Quit", show=True),
        Binding("t", "toggle_dark", "Theme", show=True),
        Binding("?", "help", "Help", show=True),
    ]

    SCREENS = {
        "role_selector": RoleSelector,
        "home": HomeScreen,
        "admin_preflight": AdminPreflight,
        "admin_configure": AdminConfigure,
        "admin_review": AdminReview,
        "admin_deploy": AdminDeploy,
        "foundation_preflight": FoundationPreflight,
        "foundation_configure": FoundationConfigure,
        "foundation_review": FoundationReview,
        "foundation_deploy": FoundationDeploy,
        "workstation_dashboard": WorkstationDashboard,
        "workstation_create_image": WorkstationCreateImage,
        "workstation_configure": WorkstationConfigure,
        "workstation_review": WorkstationReview,
        "workstation_deploy": WorkstationDeploy,
        "workstation_destroy": WorkstationDestroy,
        "workstation_nuke": WorkstationNuke,
        "cicd_prerequisites": CICDPrerequisites,
        "cicd_image_triggers": CICDImageTriggers,
        "cicd_status": CICDStatus,
    }

    def on_mount(self) -> None:
        """Mount initial screen."""
        self.push_screen("role_selector")

    def action_toggle_dark(self) -> None:
        """Toggle dark/light theme."""
        self.theme = "textual-light" if self.theme == "textual-dark" else "textual-dark"

    def action_help(self) -> None:
        """Show basic help notification."""
        self.notify(
            "Use Tab/Shift+Tab to navigate, Enter to select, 't' to toggle theme, 'q' to quit.",
            title="Help & Shortcuts",
            severity="information",
            timeout=6,
        )


def main() -> None:
    """Run the WorkstationInstaller application."""
    app = WorkstationInstaller()
    app.run()


if __name__ == "__main__":
    main()
