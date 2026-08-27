"""Integration and pilot tests for HomeScreen with live status and flow navigation."""

from unittest.mock import AsyncMock, patch
import pytest
from textual.widgets import Button, Label

from installer.app import WorkstationInstaller
from installer.core.gcloud import GcloudError
from installer.screens.admin import AdminPreflight
from installer.screens.cicd import CICDPrerequisites
from installer.screens.foundation import FoundationPreflight
from installer.screens.home import HomeScreen
from installer.screens.workstation import WorkstationDashboard, WorkstationNuke


async def _go_home(app, pilot):
    """Push the HomeScreen and wait for it to mount."""
    await app.push_screen("home")
    await pilot.pause()


@pytest.mark.asyncio
async def test_home_screen_structure_and_buttons() -> None:
    """Verify that HomeScreen renders all expected title, cards, and flow buttons."""
    app = WorkstationInstaller()
    async with app.run_test() as pilot:
        await pilot.pause()
        await _go_home(app, pilot)
        assert isinstance(app.screen, HomeScreen)

        # Header Title
        title = app.screen.query_one("#home-title", Label)
        assert "My Workstation Installer" in str(title.render())

        # Environment & Status Cards
        assert app.screen.query_one("#env-card") is not None
        assert app.screen.query_one("#status-card") is not None
        assert app.screen.query_one("#env-project", Label) is not None
        assert app.screen.query_one("#env-user", Label) is not None
        assert app.screen.query_one("#env-region", Label) is not None
        assert app.screen.query_one("#status-admin", Label) is not None
        assert app.screen.query_one("#status-foundation", Label) is not None
        assert app.screen.query_one("#status-workstations", Label) is not None
        assert app.screen.query_one("#status-cicd", Label) is not None

        # Flow navigation buttons
        assert app.screen.query_one("#btn-admin-bootstrap", Button) is not None
        assert app.screen.query_one("#btn-user-foundation", Button) is not None
        assert app.screen.query_one("#btn-workstation", Button) is not None
        assert app.screen.query_one("#btn-cicd", Button) is not None
        assert app.screen.query_one("#btn-teardown", Button) is not None
        assert app.screen.query_one("#btn-quit", Button) is not None


@pytest.mark.asyncio
async def test_home_screen_initial_checking_labels() -> None:
    """Verify that status labels contain 'Checking...' before worker updates them."""
    with patch("installer.screens.home.HomeScreen.refresh_status"):
        app = WorkstationInstaller()
        async with app.run_test() as pilot:
            await pilot.pause()
            await _go_home(app, pilot)
            assert "Checking..." in str(app.screen.query_one("#env-project", Label).render())
            assert "Checking..." in str(app.screen.query_one("#env-user", Label).render())
            assert "Checking..." in str(app.screen.query_one("#env-region", Label).render())
            assert "Checking..." in str(app.screen.query_one("#status-admin", Label).render())
            assert "Checking..." in str(app.screen.query_one("#status-foundation", Label).render())
            assert "Checking..." in str(app.screen.query_one("#status-workstations", Label).render())
            assert "Checking..." in str(app.screen.query_one("#status-cicd", Label).render())


@pytest.mark.asyncio
async def test_home_screen_status_detection_success() -> None:
    """Verify successful detection of environment variables and live deployment statuses."""
    with (
        patch("installer.core.config.PhaseConfig.read_admin_config", return_value={"project_id": "test-env-proj", "region": "europe-west2"}),
        patch("installer.core.config.PhaseConfig.detect_project", return_value="test-env-proj"),
        patch("installer.core.config.PhaseConfig.detect_region", return_value="europe-west2"),
        patch("installer.screens.home.check_auth", new_callable=AsyncMock, return_value=("engineer@gcp.altostrat.com", True)),
        patch("installer.screens.home.gcloud", new_callable=AsyncMock, return_value="bucket-details"),
        patch(
            "installer.core.config.PhaseConfig.list_active_workstations",
            return_value=[{"_name": "ws1"}, {"_name": "ws2"}],
        ),
        patch(
            "installer.core.cloudbuild.check_connection",
            new_callable=AsyncMock,
            return_value=(True, "COMPLETE"),
        ),
    ):
        app = WorkstationInstaller()
        async with app.run_test() as pilot:
            await pilot.pause()
            await _go_home(app, pilot)
            # Allow background worker to complete
            await pilot.pause(0.2)

            # Environment Assertions
            env_project = str(app.screen.query_one("#env-project", Label).render())
            assert "test-env-proj" in env_project

            env_user = str(app.screen.query_one("#env-user", Label).render())
            assert "engineer@gcp.altostrat.com" in env_user

            env_region = str(app.screen.query_one("#env-region", Label).render())
            assert "europe-west2" in env_region

            # Status Assertions
            status_admin = str(app.screen.query_one("#status-admin", Label).render())
            assert "✅ Deployed" in status_admin

            status_foundation = str(app.screen.query_one("#status-foundation", Label).render())
            assert "✅ Deployed" in status_foundation

            status_ws = str(app.screen.query_one("#status-workstations", Label).render())
            assert "2 active" in status_ws

            status_cicd = str(app.screen.query_one("#status-cicd", Label).render())
            assert "✅ Authorized" in status_cicd


@pytest.mark.asyncio
async def test_home_screen_status_detection_fallbacks() -> None:
    """Verify fallback text when environment is unconfigured and services are not deployed."""
    with (
        patch("installer.core.config.PhaseConfig.read_admin_config", return_value=None),
        patch("installer.core.config.PhaseConfig.detect_project", return_value=None),
        patch("installer.core.config.PhaseConfig.detect_region", return_value=""),
        patch("installer.screens.home.check_auth", new_callable=AsyncMock, side_effect=Exception("no auth")),
        patch("installer.screens.home.gcloud", new_callable=AsyncMock, side_effect=GcloudError("describe", 1, "Bucket not found")),
        patch("installer.core.config.PhaseConfig.list_active_workstations", return_value=[]),
        patch("installer.core.cloudbuild.check_connection", new_callable=AsyncMock, return_value=(False, "NOT_FOUND")),
    ):
        app = WorkstationInstaller()
        async with app.run_test() as pilot:
            await pilot.pause()
            await _go_home(app, pilot)
            await pilot.pause(0.2)

            env_project = str(app.screen.query_one("#env-project", Label).render())
            assert "Not configured" in env_project

            env_user = str(app.screen.query_one("#env-user", Label).render())
            assert "Not configured" in env_user

            status_admin = str(app.screen.query_one("#status-admin", Label).render())
            assert "❌ Not deployed" in status_admin

            status_foundation = str(app.screen.query_one("#status-foundation", Label).render())
            assert "❌ Not deployed" in status_foundation

            status_ws = str(app.screen.query_one("#status-workstations", Label).render())
            assert "None" in status_ws

            status_cicd = str(app.screen.query_one("#status-cicd", Label).render())
            assert "❌ Not configured" in status_cicd


@pytest.mark.asyncio
async def test_navigation_to_admin_bootstrap() -> None:
    """Clicking '1. Admin Bootstrap' button should navigate to AdminPreflight."""
    app = WorkstationInstaller()
    async with app.run_test() as pilot:
        await pilot.pause()
        await _go_home(app, pilot)
        app.screen.query_one("#btn-admin-bootstrap", Button).press()
        await pilot.pause()
        assert isinstance(app.screen, AdminPreflight)


@pytest.mark.asyncio
async def test_navigation_to_user_foundation() -> None:
    """Clicking '2. User Foundation' button should navigate to FoundationPreflight."""
    app = WorkstationInstaller()
    async with app.run_test() as pilot:
        await pilot.pause()
        await _go_home(app, pilot)
        app.screen.query_one("#btn-user-foundation", Button).press()
        await pilot.pause()
        assert isinstance(app.screen, FoundationPreflight)


@pytest.mark.asyncio
async def test_navigation_to_workstations() -> None:
    """Clicking '3. Workstations' button should navigate to WorkstationDashboard."""
    app = WorkstationInstaller()
    async with app.run_test() as pilot:
        await pilot.pause()
        await _go_home(app, pilot)
        app.screen.query_one("#btn-workstation", Button).press()
        await pilot.pause()
        assert isinstance(app.screen, WorkstationDashboard)


@pytest.mark.asyncio
async def test_navigation_to_cicd() -> None:
    """Clicking '4. CI/CD Setup' button should navigate to CICDPrerequisites."""
    app = WorkstationInstaller()
    async with app.run_test() as pilot:
        await pilot.pause()
        await _go_home(app, pilot)
        app.screen.query_one("#btn-cicd", Button).press()
        await pilot.pause()
        assert isinstance(app.screen, CICDPrerequisites)


@pytest.mark.asyncio
async def test_navigation_to_teardown() -> None:
    """Clicking '☢ Teardown' button should navigate to WorkstationNuke."""
    app = WorkstationInstaller()
    async with app.run_test() as pilot:
        await pilot.pause()
        await _go_home(app, pilot)
        app.screen.query_one("#btn-teardown", Button).press()
        await pilot.pause()
        assert isinstance(app.screen, WorkstationNuke)


@pytest.mark.asyncio
async def test_home_screen_quit_button() -> None:
    """Clicking Quit button should exit the application."""
    app = WorkstationInstaller()
    async with app.run_test() as pilot:
        await pilot.pause()
        await _go_home(app, pilot)
        app.screen.query_one("#btn-quit", Button).press()
        await pilot.pause()
        assert app.is_running is False


@pytest.mark.asyncio
async def test_home_screen_shortcuts_and_theme_toggle() -> None:
    """Pressing 't' toggles theme, '?' triggers help, and 'q' exits."""
    app = WorkstationInstaller()
    async with app.run_test() as pilot:
        await pilot.pause()

        # Theme toggle
        initial_theme = app.theme
        await pilot.press("t")
        await pilot.pause()
        assert app.theme != initial_theme

        # Help action
        await pilot.press("?")
        await pilot.pause()

        # Quit action
        await pilot.press("q")
        await pilot.pause()
        assert app.is_running is False


@pytest.mark.asyncio
async def test_home_screen_on_resume_refreshes_status() -> None:
    """Navigating away and popping back triggers on_screen_resume to refresh status."""
    with (
        patch("installer.core.config.PhaseConfig.read_admin_config", return_value={"project_id": "resumed-proj", "region": "europe-west2"}),
        patch("installer.core.config.PhaseConfig.detect_project", return_value="resumed-proj"),
        patch("installer.screens.home.check_auth", new_callable=AsyncMock, return_value=("resumed@gcp.altostrat.com", True)),
        patch("installer.screens.home.gcloud", new_callable=AsyncMock, return_value=""),
        patch("installer.core.config.PhaseConfig.list_active_workstations", return_value=[]),
        patch("installer.core.cloudbuild.check_connection", new_callable=AsyncMock, return_value=(False, "NOT_FOUND")),
    ):
        app = WorkstationInstaller()
        async with app.run_test() as pilot:
            await pilot.pause()
            await _go_home(app, pilot)
            await pilot.pause(0.2)
            assert isinstance(app.screen, HomeScreen)

            # Navigate to AdminPreflight
            app.screen.query_one("#btn-admin-bootstrap", Button).press()
            await pilot.pause(0.1)
            assert isinstance(app.screen, AdminPreflight)

            # Cancel back to Home
            app.screen.query_one("#btn-cancel", Button).press()
            await pilot.pause(0.2)
            assert isinstance(app.screen, HomeScreen)

            env_project = str(app.screen.query_one("#env-project", Label).render())
            assert "resumed-proj" in env_project
