"""Placeholder Home screen for the Workstation Installer application."""

from textual.app import ComposeResult
from textual.containers import Container, Vertical
from textual.screen import Screen
from textual.widgets import Footer, Header, Label, Static


class HomeScreen(Screen):
    """Initial placeholder home screen."""

    def compose(self) -> ComposeResult:
        yield Header()
        with Container(id="home-container"):
            with Vertical(id="home-content"):
                yield Label("🚀 My Workstation Installer", id="home-title")
                yield Static(
                    "[bold]Cloud Workstations Platform Installer[/bold]\n\n"
                    "Welcome! This interactive TUI manages the complete lifecycle of "
                    "Google Cloud Workstations on Argolis.\n\n"
                    "[dim]Flows will be added in subsequent work orders:[/dim]\n"
                    "  • [cyan]Phase 1:[/] Admin Bootstrap (IAM & Core Infrastructure)\n"
                    "  • [cyan]Phase 2:[/] User Foundation (Networking & Workstation Clusters)\n"
                    "  • [cyan]Phase 3:[/] Workstation Lifecycle (Creation & Customization)\n"
                    "  • [cyan]Phase 4:[/] CI/CD Pipeline Automation (GitHub Cloud Build Triggers)\n\n"
                    "Press [bold green]q[/bold green] to quit or [bold cyan]t[/bold cyan] to toggle theme.",
                    id="home-description",
                )
        yield Footer()
