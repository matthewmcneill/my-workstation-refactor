"""Comprehensive integration tests for the Workstation Lifecycle (Phase 3) flow screens."""

from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch
import pytest
from textual.containers import Vertical
from textual.widgets import Button, DataTable, Input, Static, Switch

from installer.app import WorkstationInstaller
from installer.core.docker_labels import ImageDefaults
from installer.screens.role_selector import RoleSelector
from installer.screens.workstation import (
    WorkstationConfig,
    WorkstationConfigure,
    WorkstationCreateImage,
    WorkstationDashboard,
    WorkstationDeploy,
    WorkstationDestroy,
    WorkstationNuke,
    WorkstationReview,
)
from installer.widgets.image_selector import ImageSelector
from installer.widgets.tfvars_preview import TfvarsPreview


def test_workstation_config_serialization() -> None:
    """Test WorkstationConfig model dictionary and HCL generation."""
    cfg = WorkstationConfig(
        project_id="test-ws-proj",
        region="europe-west2",
        workstation_name="dev-ws",
        workstation_display_name="Dev Workstation",
        workstation_user="developer@gcp.altostrat.com",
        workstation_image="us-central1-docker.pkg.dev/cloud-workstations-images/predefined/code-oss:latest",
        machine_type="e2-standard-8",
        idle_timeout=7200,
        running_timeout=28800,
        workstation_disk_size=200,
        tf_sa="terraform-provisioner-sa@test-ws-proj.iam.gserviceaccount.com",
    )

    d = cfg.to_tfvars_dict()
    assert d["project_id"] == "test-ws-proj"
    assert d["region"] == "europe-west2"
    assert d["workstation_name"] == "dev-ws"
    assert d["workstation_display_name"] == "Dev Workstation"
    assert d["workstation_user"] == "developer@gcp.altostrat.com"
    assert d["machine_type"] == "e2-standard-8"
    assert d["idle_timeout"] == 7200
    assert d["running_timeout"] == 28800
    assert d["workstation_disk_size"] == 200
    assert d["tf_sa"] == "terraform-provisioner-sa@test-ws-proj.iam.gserviceaccount.com"

    hcl = cfg.to_hcl()
    assert 'project_id = "test-ws-proj"' in hcl
    assert 'workstation_name = "dev-ws"' in hcl
    assert 'workstation_display_name = "Dev Workstation"' in hcl
    assert 'workstation_user = "developer@gcp.altostrat.com"' in hcl
    assert 'machine_type = "e2-standard-8"' in hcl
    assert 'idle_timeout = 7200' in hcl
    assert 'running_timeout = 28800' in hcl
    assert 'workstation_disk_size = 200' in hcl
    assert 'tf_sa = "terraform-provisioner-sa@test-ws-proj.iam.gserviceaccount.com"' in hcl


@pytest.mark.asyncio
async def test_dashboard_empty_state_and_navigation() -> None:
    """Test WorkstationDashboard when no workstations exist."""
    with patch("installer.core.config.PhaseConfig.list_active_workstations", return_value=[]):
        app = WorkstationInstaller()
        async with app.run_test(size=(120, 60)) as pilot:
            await app.push_screen(WorkstationDashboard())
            await pilot.pause()

            assert isinstance(app.screen, WorkstationDashboard)
            empty_container = app.screen.query_one("#empty-state-container", Vertical)
            table_container = app.screen.query_one("#table-container", Vertical)
            destroy_btn = app.screen.query_one("#btn-destroy", Button)
            create_btn = app.screen.query_one("#btn-create", Button)

            assert not empty_container.has_class("hidden")
            assert table_container.has_class("hidden")
            assert destroy_btn.disabled

            # Click Create -> pushes WorkstationCreateImage
            create_btn.press()
            await pilot.pause()
            assert isinstance(app.screen, WorkstationCreateImage)


@pytest.mark.asyncio
async def test_dashboard_with_workstations_and_selection() -> None:
    """Test WorkstationDashboard populating active workstations and row selection."""
    mock_workstations = [
        {
            "_name": "test-ws-1",
            "_dir": "/tmp/terraform/active-workstations/test-ws-1",
            "workstation_name": "test-ws-1",
            "workstation_display_name": "Test WS 1",
            "workstation_image": "us-central1-docker.pkg.dev/cloud-workstations-images/predefined/code-oss:latest",
            "machine_type": "e2-standard-4",
            "workstation_disk_size": 100,
            "workstation_user": "user@gcp.altostrat.com",
        },
        {
            "_name": "test-ws-2",
            "_dir": "/tmp/terraform/active-workstations/test-ws-2",
            "workstation_name": "test-ws-2",
            "workstation_display_name": "Test WS 2",
            "workstation_image": "europe-west2-docker.pkg.dev/my-proj/workstation-images/custom-ide:latest",
            "machine_type": "n2-standard-8",
            "workstation_disk_size": 250,
            "workstation_user": "user@gcp.altostrat.com",
        },
    ]

    with patch("installer.core.config.PhaseConfig.list_active_workstations", return_value=mock_workstations):
        app = WorkstationInstaller()
        async with app.run_test(size=(120, 60)) as pilot:
            await app.push_screen(WorkstationDashboard())
            await pilot.pause()

            assert isinstance(app.screen, WorkstationDashboard)
            table = app.screen.query_one("#workstation-table", DataTable)
            destroy_btn = app.screen.query_one("#btn-destroy", Button)
            nuke_btn = app.screen.query_one("#btn-nuke", Button)

            assert table.row_count == 2
            assert not destroy_btn.disabled
            assert app.screen.selected_workstation == "test-ws-1"

            # Click Destroy -> pushes WorkstationDestroy
            destroy_btn.press()
            await pilot.pause()
            assert isinstance(app.screen, WorkstationDestroy)
            assert app.screen.workstation_name == "test-ws-1"

            # Pop back to dashboard
            app.screen.query_one("#btn-cancel", Button).press()
            await pilot.pause()
            assert isinstance(app.screen, WorkstationDashboard)

            # Click Nuke -> pushes WorkstationNuke
            nuke_btn.press()
            await pilot.pause()
            assert isinstance(app.screen, WorkstationNuke)


@pytest.mark.asyncio
async def test_create_wizard_image_selection_step() -> None:
    """Test Step 1: Image selection and default extraction."""
    mock_custom_images = [
        {"name": "custom-dev", "uri": "europe-west2-docker.pkg.dev/proj/workstation-images/custom-dev:latest", "description": "Custom: custom-dev"}
    ]
    mock_defaults = ImageDefaults(
        machine_type="e2-standard-8",
        machine_type_source="image_label",
        idle_timeout=14400,
        idle_timeout_source="image_label",
        running_timeout=28800,
        running_timeout_source="image_label",
        disk_size=200,
        disk_size_source="image_label",
        port=80,
    )

    with (
        patch("installer.screens.workstation.create.discover_custom_images", new_callable=AsyncMock, return_value=mock_custom_images),
        patch("installer.screens.workstation.create.extract_image_defaults", new_callable=AsyncMock, return_value=mock_defaults),
        patch("installer.core.config.PhaseConfig.detect_project", return_value="test-proj"),
        patch("installer.core.config.PhaseConfig.detect_region", return_value="europe-west2"),
    ):
        app = WorkstationInstaller()
        async with app.run_test(size=(120, 60)) as pilot:
            await app.push_screen(WorkstationCreateImage())
            await pilot.pause(0.2)

            assert isinstance(app.screen, WorkstationCreateImage)
            selector = app.screen.query_one("#image-selector", ImageSelector)
            next_btn = app.screen.query_one("#btn-next", Button)

            assert len(selector.custom_images) == 1
            defaults_text = str(app.screen.query_one("#defaults-details", Static).content)
            assert "e2-standard-8" in defaults_text

            # Advance to Configure step
            next_btn.press()
            await pilot.pause()

            assert isinstance(app.screen, WorkstationConfigure)
            assert app.screen.config.machine_type == "e2-standard-8"
            assert app.screen.config.workstation_disk_size == 200
            assert app.screen.config.idle_timeout == 14400


@pytest.mark.asyncio
async def test_create_wizard_configure_step_validation() -> None:
    """Test Step 2: Configure workstation form inputs, ID derivation, and validation."""
    config = WorkstationConfig(
        project_id="test-proj",
        region="europe-west2",
        workstation_user="user@gcp.altostrat.com",
        workstation_image="us-central1-docker.pkg.dev/cloud-workstations-images/predefined/code-oss:latest",
    )
    defaults = ImageDefaults(machine_type="e2-standard-4", disk_size=100, idle_timeout=21600, running_timeout=43200)

    app = WorkstationInstaller()
    async with app.run_test(size=(120, 60)) as pilot:
        await app.push_screen(WorkstationConfigure(config, defaults=defaults))
        await pilot.pause()

        assert isinstance(app.screen, WorkstationConfigure)
        name_input = app.screen.query_one("#input-display-name", Input)
        id_input = app.screen.query_one("#input-workstation-name", Input)
        user_input = app.screen.query_one("#input-workstation-user", Input)
        next_btn = app.screen.query_one("#btn-next", Button)

        # Type display name and check auto-derivation
        name_input.value = "My Python Lab 1"
        await pilot.pause()
        assert id_input.value == "my-python-lab-1"

        # Change user to invalid email
        user_input.value = "invalid@gmail.com"
        await pilot.pause()
        user_msg = str(app.screen.query_one("#msg-workstation-user", Static).content)
        assert "not a valid Argolis identity" in user_msg

        # Fix user email
        user_input.value = "engineer@gcp.altostrat.com"
        await pilot.pause()

        # Submit to advance to Review
        next_btn.press()
        await pilot.pause()

        assert isinstance(app.screen, WorkstationReview)
        assert app.screen.config.workstation_display_name == "My Python Lab 1"
        assert app.screen.config.workstation_name == "my-python-lab-1"
        assert app.screen.config.workstation_user == "engineer@gcp.altostrat.com"


@pytest.mark.asyncio
async def test_create_wizard_review_and_copy_commands() -> None:
    """Test Step 3: Review configuration and copy commands."""
    config = WorkstationConfig(
        project_id="test-review-proj",
        region="europe-west2",
        workstation_name="ce-dev",
        workstation_display_name="CE Dev",
        workstation_user="user@gcp.altostrat.com",
        workstation_image="us-central1-docker.pkg.dev/cloud-workstations-images/predefined/code-oss:latest",
        machine_type="e2-standard-4",
        idle_timeout=21600,
        running_timeout=43200,
        workstation_disk_size=100,
    )

    app = WorkstationInstaller()
    async with app.run_test(size=(120, 60)) as pilot:
        await app.push_screen(WorkstationReview(config))
        await pilot.pause()

        assert isinstance(app.screen, WorkstationReview)
        preview = app.screen.query_one("#ws-tfvars-preview", TfvarsPreview)
        assert "test-review-proj" in preview.content
        assert "ce-dev" in preview.content

        # Test Copy Commands
        app.screen.query_one("#btn-copy", Button).press()
        await pilot.pause()

        # Test Deploy Now
        app.screen.query_one("#btn-deploy", Button).press()
        await pilot.pause()
        assert isinstance(app.screen, WorkstationDeploy)


@pytest.mark.asyncio
async def test_create_wizard_deploy_mock_execution() -> None:
    """Test Step 4: Deploy execution with mock terraform and gcloud."""
    config = WorkstationConfig(
        project_id="test-deploy-proj",
        region="europe-west2",
        workstation_name="deploy-ws",
        workstation_display_name="Deploy WS",
        workstation_user="user@gcp.altostrat.com",
        workstation_image="us-central1-docker.pkg.dev/cloud-workstations-images/predefined/code-oss:latest",
    )

    with (
        patch("installer.screens.workstation.create.generate_workstation_tf_files", return_value={}),
        patch("installer.core.config.PhaseConfig.write_tfvars", return_value=""),
        patch("installer.screens.workstation.create.create_state_bucket", new_callable=AsyncMock, return_value=True),
        patch("installer.screens.workstation.create.ensure_adc_or_token", new_callable=AsyncMock, return_value={}),
        patch("installer.screens.workstation.create.terraform_stream", new_callable=AsyncMock, return_value=0),
    ):
        app = WorkstationInstaller()
        async with app.run_test(size=(120, 60)) as pilot:
            await app.push_screen(WorkstationDeploy(config))
            await pilot.pause()

            assert isinstance(app.screen, WorkstationDeploy)
            done_btn = app.screen.query_one("#btn-done", Button)

            # Wait for deploy worker to finish
            for _ in range(15):
                if not done_btn.disabled:
                    break
                await pilot.pause(0.1)

            assert not done_btn.disabled
            summary = app.screen.query_one("#summary-details", Static)
            assert "deploy-ws" in str(summary.content)
            assert "Deploy WS" in str(summary.content)


@pytest.mark.asyncio
async def test_workstation_destroy_flow() -> None:
    """Test WorkstationDestroy confirmation and execution."""
    mock_tfvars = {
        "project_id": "test-destroy-proj",
        "region": "europe-west2",
        "workstation_name": "to-delete-ws",
        "workstation_display_name": "To Delete",
        "workstation_user": "user@gcp.altostrat.com",
        "machine_type": "e2-standard-4",
        "workstation_disk_size": 100,
    }

    with (
        patch("installer.core.config.PhaseConfig.read_tfvars", return_value=mock_tfvars),
        patch("pathlib.Path.is_file", return_value=True),
        patch("pathlib.Path.is_dir", return_value=True),
        patch("installer.screens.workstation.destroy.ensure_adc_or_token", new_callable=AsyncMock, return_value={}),
        patch("installer.screens.workstation.destroy.terraform_stream", new_callable=AsyncMock, return_value=0),
        patch("installer.screens.workstation.destroy.gcloud", new_callable=AsyncMock, return_value=""),
        patch("installer.screens.workstation.destroy.shutil.rmtree"),
    ):
        app = WorkstationInstaller()
        async with app.run_test(size=(120, 60)) as pilot:
            await app.push_screen(WorkstationDestroy("to-delete-ws"))
            await pilot.pause()

            assert isinstance(app.screen, WorkstationDestroy)
            details_text = str(app.screen.query_one("#ws-details-text", Static).content)
            assert "to-delete-ws" in details_text

            destroy_btn = app.screen.query_one("#btn-destroy", Button)
            destroy_btn.press()
            await pilot.pause()

            done_btn = app.screen.query_one("#btn-done", Button)
            for _ in range(15):
                if not done_btn.disabled and not done_btn.has_class("hidden"):
                    break
                await pilot.pause(0.1)

            assert not done_btn.has_class("hidden")
            summary = app.screen.query_one("#summary-details", Static)
            assert "to-delete-ws" in str(summary.content)


@pytest.mark.asyncio
async def test_workstation_nuke_flow() -> None:
    """Test WorkstationNuke safety gate unlock and reverse teardown."""
    mock_workstations = [
        {
            "_name": "ws-1",
            "_dir": "/tmp/terraform/active-workstations/ws-1",
            "workstation_name": "ws-1",
        }
    ]

    with (
        patch("installer.core.config.PhaseConfig.list_active_workstations", return_value=mock_workstations),
        patch("installer.core.config.PhaseConfig.detect_project", return_value="test-nuke-proj"),
        patch("pathlib.Path.is_dir", return_value=True),
        patch("installer.screens.workstation.nuke.ensure_adc_or_token", new_callable=AsyncMock, return_value={}),
        patch("installer.screens.workstation.nuke.terraform_stream", new_callable=AsyncMock, return_value=0),
        patch("installer.screens.workstation.nuke.gcloud", new_callable=AsyncMock, return_value=""),
        patch("installer.screens.workstation.nuke.shutil.rmtree"),
    ):
        app = WorkstationInstaller()
        async with app.run_test(size=(120, 60)) as pilot:
            await app.push_screen(WorkstationNuke())
            await pilot.pause()

            assert isinstance(app.screen, WorkstationNuke)
            proceed_btn = app.screen.query_one("#btn-proceed", Button)
            gate_input = app.screen.query_one("#input-confirm-nuke", Input)

            # Initially proceed button is disabled
            assert proceed_btn.disabled

            # Type wrong confirmation
            gate_input.value = "nuke"
            await pilot.pause()
            assert proceed_btn.disabled

            # Type exact uppercase NUKE to unlock
            gate_input.value = "NUKE"
            await pilot.pause()
            assert not proceed_btn.disabled

            # Click Proceed with NUKE
            proceed_btn.press()
            await pilot.pause()

            done_btn = app.screen.query_one("#btn-done", Button)
            for _ in range(20):
                if not done_btn.disabled and not done_btn.has_class("hidden"):
                    break
                await pilot.pause(0.1)

            assert not done_btn.has_class("hidden")
            summary = app.screen.query_one("#summary-details", Static)
            assert "Workstations:" in str(summary.content)
            assert "User Foundation:" in str(summary.content)
            assert "Admin Bootstrap:" in str(summary.content)


@pytest.mark.asyncio
async def test_full_workstation_lifecycle_navigation() -> None:
    """Test full end-to-end wizard flow: Home -> Dashboard -> Create -> Image -> Configure -> Review -> Deploy."""
    with (
        patch("installer.core.config.PhaseConfig.list_active_workstations", return_value=[]),
        patch("installer.core.config.PhaseConfig.detect_project", return_value="e2e-ws-proj"),
        patch("installer.core.config.PhaseConfig.detect_region", return_value="europe-west2"),
        patch("installer.screens.workstation.create.discover_custom_images", new_callable=AsyncMock, return_value=[]),
        patch("installer.screens.workstation.create.extract_image_defaults", new_callable=AsyncMock, return_value=ImageDefaults()),
        patch("installer.screens.workstation.create.generate_workstation_tf_files", return_value={}),
        patch("installer.core.config.PhaseConfig.write_tfvars", return_value=""),
        patch("installer.screens.workstation.create.create_state_bucket", new_callable=AsyncMock, return_value=True),
        patch("installer.screens.workstation.create.ensure_adc_or_token", new_callable=AsyncMock, return_value={}),
        patch("installer.screens.workstation.create.terraform_stream", new_callable=AsyncMock, return_value=0),
    ):
        app = WorkstationInstaller()
        async with app.run_test(size=(120, 60)) as pilot:
            await pilot.pause()
            assert isinstance(app.screen, RoleSelector)

            # 1. Click Workstation Lifecycle on Home Screen
            app.screen.query_one("#btn-tenant", Button).press()
            await pilot.pause()
            assert isinstance(app.screen, WorkstationDashboard)

            # 2. Click + Create to enter creation wizard
            app.screen.query_one("#btn-create", Button).press()
            await pilot.pause()
            assert isinstance(app.screen, WorkstationCreateImage)

            # 3. Step 1: Image Select -> Click Next
            app.screen.query_one("#btn-next", Button).press()
            await pilot.pause()
            assert isinstance(app.screen, WorkstationConfigure)

            # 4. Step 2: Configure -> Fill Display Name and Email
            app.screen.query_one("#input-display-name", Input).value = "E2E Workstation"
            app.screen.query_one("#input-workstation-user", Input).value = "user@gcp.altostrat.com"
            await pilot.pause()
            app.screen.query_one("#btn-next", Button).press()
            await pilot.pause()
            assert isinstance(app.screen, WorkstationReview)

            # 5. Step 3: Review -> Back button test
            app.screen.query_one("#btn-back", Button).press()
            await pilot.pause()
            assert isinstance(app.screen, WorkstationConfigure)

            # Forward to Review again
            app.screen.query_one("#btn-next", Button).press()
            await pilot.pause()
            assert isinstance(app.screen, WorkstationReview)

            # 6. Step 3: Review -> Click Deploy Now
            app.screen.query_one("#btn-deploy", Button).press()
            await pilot.pause()
            assert isinstance(app.screen, WorkstationDeploy)

            # 7. Step 4: Deploy -> Wait for completion
            done_btn = app.screen.query_one("#btn-done", Button)
            for _ in range(15):
                if not done_btn.disabled:
                    break
                await pilot.pause(0.1)
            assert not done_btn.disabled

            # 8. Click Done -> returns to WorkstationDashboard
            done_btn.press()
            await pilot.pause()
            assert isinstance(app.screen, WorkstationDashboard)
