"""Integration and unit tests for the CI/CD Setup flow (Phase 4 screens)."""

from pathlib import Path
from unittest.mock import AsyncMock, patch
import pytest
from textual.widgets import Button, DataTable, Input, Label, Select, Static

from installer.app import WorkstationInstaller
from installer.screens.cicd import (
    CICDConfig,
    CICDImageTriggers,
    CICDPrerequisites,
    CICDStatus,
)
from installer.screens.cicd.prerequisites import detect_git_repo_url
from installer.screens.role_selector import RoleSelector
from installer.widgets.terraform_log import TerraformLog


def test_cicd_config_defaults() -> None:
    """Test CICDConfig initialization and field defaults."""
    cfg = CICDConfig(project_id="test-proj", region="europe-west2")
    assert cfg.project_id == "test-proj"
    assert cfg.region == "europe-west2"
    assert cfg.connection_name == "workstation-github-conn"
    assert cfg.registry_name == "workstation-images"
    assert cfg.pat_version is None
    assert cfg.connection_state == "NOT_FOUND"


def test_detect_git_repo_url() -> None:
    """Test git remote origin auto-detection helper."""
    with patch("subprocess.check_output", return_value="git@github.com:cloud-gtm/argolis-workstation.git\n"):
        url = detect_git_repo_url()
        assert url == "https://github.com/cloud-gtm/argolis-workstation"

    with patch("subprocess.check_output", return_value="https://github.com/cloud-gtm/argolis-workstation.git\n"):
        url = detect_git_repo_url()
        assert url == "https://github.com/cloud-gtm/argolis-workstation"

    with patch("subprocess.check_output", side_effect=Exception("no git")):
        url = detect_git_repo_url()
        assert url == ""


@pytest.mark.asyncio
async def test_cicd_prerequisites_check_and_store_pat() -> None:
    """Test CICDPrerequisites screen status checking and storing PAT into Secret Manager."""
    cfg = CICDConfig(project_id="test-proj", region="europe-west2")

    with (
        patch("installer.screens.cicd.prerequisites.check_pat_stored", new_callable=AsyncMock) as mock_check_pat,
        patch("installer.screens.cicd.prerequisites.check_connection", new_callable=AsyncMock) as mock_check_conn,
        patch("installer.screens.cicd.prerequisites.store_pat", new_callable=AsyncMock) as mock_store_pat,
    ):
        mock_check_pat.return_value = (False, None)
        mock_check_conn.return_value = (False, "NOT_FOUND")
        mock_store_pat.return_value = "1"

        app = WorkstationInstaller()
        async with app.run_test(size=(120, 60)) as pilot:
            await app.push_screen(CICDPrerequisites(cfg))
            await pilot.pause()

            assert isinstance(app.screen, CICDPrerequisites)
            lbl_pat = app.screen.query_one("#lbl-pat-status", Label)
            lbl_conn = app.screen.query_one("#lbl-conn-status", Label)
            btn_next = app.screen.query_one("#btn-next", Button)

            # Wait for background check worker
            await pilot.pause(0.2)
            assert "No GitHub PAT stored" in str(lbl_pat.render())
            assert "does not exist" in str(lbl_conn.render())
            assert btn_next.disabled is True

            # Enter PAT and click Store PAT
            input_pat = app.screen.query_one("#input-pat", Input)
            input_pat.value = "ghp_mockSecretToken12345"

            # After storing PAT, mock check returns PAT exists
            mock_check_pat.return_value = (True, "1")

            btn_store = app.screen.query_one("#btn-store-pat", Button)
            btn_store.press()
            await pilot.pause(0.2)

            mock_store_pat.assert_awaited_once_with("test-proj", "ghp_mockSecretToken12345")
            feedback = app.screen.query_one("#msg-pat-feedback", Static)
            assert "PAT stored successfully" in str(feedback.content)


@pytest.mark.asyncio
async def test_cicd_prerequisites_create_connection() -> None:
    """Test CICDPrerequisites creating GitHub connection."""
    cfg = CICDConfig(project_id="test-proj", region="europe-west2")

    with (
        patch("installer.screens.cicd.prerequisites.check_pat_stored", new_callable=AsyncMock, return_value=(True, "1")),
        patch("installer.screens.cicd.prerequisites.check_connection", new_callable=AsyncMock) as mock_check_conn,
        patch("installer.screens.cicd.prerequisites.create_connection", new_callable=AsyncMock) as mock_create_conn,
    ):
        mock_check_conn.side_effect = [
            (False, "NOT_FOUND"),  # initial check
            (True, "COMPLETE"),    # check after create
        ]

        app = WorkstationInstaller()
        async with app.run_test(size=(120, 60)) as pilot:
            await app.push_screen(CICDPrerequisites(cfg))
            await pilot.pause()

            # Wait for initial check
            await pilot.pause(0.2)
            btn_next = app.screen.query_one("#btn-next", Button)
            assert btn_next.disabled is True

            # Enter App ID and submit
            input_app = app.screen.query_one("#input-app-id", Input)
            input_app.value = "98765432"

            btn_conn = app.screen.query_one("#btn-create-conn", Button)
            btn_conn.press()
            await pilot.pause(0.2)

            mock_create_conn.assert_awaited_once_with(
                "test-proj",
                "europe-west2",
                "98765432",
                "workstation-github-conn",
            )
            feedback = app.screen.query_one("#msg-conn-feedback", Static)
            assert "created successfully" in str(feedback.content)
            assert btn_next.disabled is False

            # Click Next to navigate to Image Triggers
            btn_next.press()
            await pilot.pause()
            assert isinstance(app.screen, CICDImageTriggers)


@pytest.mark.asyncio
async def test_cicd_image_triggers_list_and_setup() -> None:
    """Test CICDImageTriggers screen table population, single setup, batch setup, and manual build."""
    cfg = CICDConfig(project_id="test-proj", region="europe-west2")

    mock_statuses = [
        {
            "image_name": "ce-workstation",
            "trigger_name": "ce-workstation-build",
            "trigger_exists": True,
            "scheduler_name": "ce-workstation-weekly-build",
            "scheduler_exists": True,
        },
        {
            "image_name": "antigravity-workstation",
            "trigger_name": "antigravity-workstation-build",
            "trigger_exists": False,
            "scheduler_name": "antigravity-workstation-weekly-build",
            "scheduler_exists": False,
        },
    ]

    with (
        patch("installer.screens.cicd.image_triggers.list_image_trigger_status", new_callable=AsyncMock, return_value=mock_statuses),
        patch("installer.screens.cicd.image_triggers.setup_image_trigger", new_callable=AsyncMock) as mock_setup,
        patch("installer.screens.cicd.image_triggers.gcloud", new_callable=AsyncMock) as mock_gcloud,
    ):
        mock_setup.return_value = {
            "repo_link": "antigravity-workstation-repo",
            "trigger": "antigravity-workstation-build",
            "scheduler": "antigravity-workstation-weekly-build",
        }

        app = WorkstationInstaller()
        async with app.run_test(size=(120, 60)) as pilot:
            await app.push_screen(CICDImageTriggers(cfg))
            await pilot.pause()

            assert isinstance(app.screen, CICDImageTriggers)
            table = app.screen.query_one("#table-image-triggers", DataTable)

            # Wait for table to load
            await pilot.pause(0.2)
            assert table.row_count == 2
            assert app.screen.selected_image == "ce-workstation"

            # Select the unconfigured image
            app.screen.selected_image = "antigravity-workstation"
            app.screen._update_selected_image_ui()
            await pilot.pause()

            # Set repo URL
            app.screen.query_one("#input-repo-url", Input).value = "https://github.com/cloud-gtm/argolis-workstation"

            # Setup trigger for single image
            btn_setup = app.screen.query_one("#btn-setup-trigger", Button)
            btn_setup.press()
            await pilot.pause(0.2)

            mock_setup.assert_awaited_once_with(
                project_id="test-proj",
                region="europe-west2",
                image_name="antigravity-workstation",
                repo_url="https://github.com/cloud-gtm/argolis-workstation",
                branch="main",
                connection_name="workstation-github-conn",
                registry_name="workstation-images",
            )

            # Test Manual Build
            app.screen.selected_image = "ce-workstation"
            app.screen._update_selected_image_ui()
            await pilot.pause()

            btn_manual = app.screen.query_one("#btn-manual-build", Button)
            assert btn_manual.disabled is False
            btn_manual.press()
            await pilot.pause(0.2)

            mock_gcloud.assert_awaited_once_with(
                "builds",
                "triggers",
                "run",
                "ce-workstation-build",
                "--region=europe-west2",
                "--branch=main",
                project="test-proj",
            )

            # Click Next: Status
            app.screen.query_one("#btn-next-status", Button).press()
            await pilot.pause()
            assert isinstance(app.screen, CICDStatus)


@pytest.mark.asyncio
async def test_cicd_status_dashboard() -> None:
    """Test CICDStatus read-only dashboard screen rendering and Done navigation."""
    cfg = CICDConfig(project_id="test-status-proj", region="europe-west2")

    mock_statuses = [
        {
            "image_name": "ce-workstation",
            "trigger_name": "ce-workstation-build",
            "trigger_exists": True,
            "scheduler_name": "ce-workstation-weekly-build",
            "scheduler_exists": True,
        }
    ]

    with (
        patch("installer.screens.cicd.status.check_pat_stored", new_callable=AsyncMock, return_value=(True, "3")),
        patch("installer.screens.cicd.status.check_connection", new_callable=AsyncMock, return_value=(True, "COMPLETE")),
        patch("installer.screens.cicd.status.list_image_trigger_status", new_callable=AsyncMock, return_value=mock_statuses),
    ):
        app = WorkstationInstaller()
        async with app.run_test(size=(120, 60)) as pilot:
            await app.push_screen(CICDStatus(cfg))
            await pilot.pause()

            assert isinstance(app.screen, CICDStatus)
            await pilot.pause(0.2)

            details = app.screen.query_one("#lbl-conn-details", Static)
            assert "test-status-proj" in str(details.content)
            assert "COMPLETE" in str(details.content)

            tbl_triggers = app.screen.query_one("#table-status-triggers", DataTable)
            assert tbl_triggers.row_count == 1

            tbl_sched = app.screen.query_one("#table-status-schedulers", DataTable)
            assert tbl_sched.row_count == 1

            # Click Done to return Home
            app.screen.query_one("#btn-done", Button).press()
            await pilot.pause()
            assert isinstance(app.screen, RoleSelector)


@pytest.mark.asyncio
async def test_full_cicd_flow_navigation() -> None:
    """Test end-to-end screen transitions: Home -> CI/CD Prerequisites -> Image Triggers -> Status -> Home."""
    mock_statuses = [
        {
            "image_name": "ce-workstation",
            "trigger_name": "ce-workstation-build",
            "trigger_exists": True,
            "scheduler_name": "ce-workstation-weekly-build",
            "scheduler_exists": True,
        }
    ]

    with (
        patch("installer.screens.cicd.prerequisites.check_pat_stored", new_callable=AsyncMock, return_value=(True, "1")),
        patch("installer.screens.cicd.prerequisites.check_connection", new_callable=AsyncMock, return_value=(True, "COMPLETE")),
        patch("installer.screens.cicd.image_triggers.list_image_trigger_status", new_callable=AsyncMock, return_value=mock_statuses),
        patch("installer.screens.cicd.status.check_pat_stored", new_callable=AsyncMock, return_value=(True, "1")),
        patch("installer.screens.cicd.status.check_connection", new_callable=AsyncMock, return_value=(True, "COMPLETE")),
        patch("installer.screens.cicd.status.list_image_trigger_status", new_callable=AsyncMock, return_value=mock_statuses),
        patch("installer.core.config.PhaseConfig.detect_project", return_value="test-e2e-proj"),
        patch("installer.core.config.PhaseConfig.detect_region", return_value="europe-west2"),
    ):
        app = WorkstationInstaller()
        async with app.run_test(size=(120, 60)) as pilot:
            await pilot.pause()
            assert isinstance(app.screen, RoleSelector)

            # 1. Navigate directly to CI/CD Prerequisites (entry point for cicd flow)
            from installer.screens.cicd import CICDPrerequisites as CICDP
            await app.push_screen(CICDP())
            await pilot.pause()

            # 2. Assert on Prerequisites screen
            assert isinstance(app.screen, CICDPrerequisites)
            await pilot.pause(0.2)

            btn_next = app.screen.query_one("#btn-next", Button)
            assert btn_next.disabled is False
            btn_next.press()
            await pilot.pause()

            # 3. Assert on Image Triggers screen
            assert isinstance(app.screen, CICDImageTriggers)
            await pilot.pause(0.2)

            # Test Back button from Image Triggers to Prerequisites
            app.screen.query_one("#btn-back", Button).press()
            await pilot.pause()
            assert isinstance(app.screen, CICDPrerequisites)

            # Forward again to Image Triggers
            app.screen.query_one("#btn-next", Button).press()
            await pilot.pause()
            assert isinstance(app.screen, CICDImageTriggers)
            await pilot.pause(0.2)

            # 4. Click Next: Status
            app.screen.query_one("#btn-next-status", Button).press()
            await pilot.pause()

            # 5. Assert on Status screen
            assert isinstance(app.screen, CICDStatus)
            await pilot.pause(0.2)

            # Test Back from Status to Image Triggers
            app.screen.query_one("#btn-back", Button).press()
            await pilot.pause()
            assert isinstance(app.screen, CICDImageTriggers)

            # Forward again to Status
            app.screen.query_one("#btn-next-status", Button).press()
            await pilot.pause()
            assert isinstance(app.screen, CICDStatus)
            await pilot.pause(0.2)

            # 6. Click Done to return Home
            app.screen.query_one("#btn-done", Button).press()
            await pilot.pause()
            assert isinstance(app.screen, RoleSelector)
