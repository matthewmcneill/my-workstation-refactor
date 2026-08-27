"""Comprehensive integration tests for the Admin Bootstrap (Phase 1) wizard flow."""

from unittest.mock import AsyncMock, patch
import pytest
from textual.widgets import Button, Input, Select, Static, Switch

from installer.app import WorkstationInstaller
from installer.screens.admin import (
    AdminConfig,
    AdminConfigure,
    AdminDeploy,
    AdminPreflight,
    AdminReview,
)
from installer.screens.role_selector import RoleSelector
from installer.widgets.preflight_panel import PreflightPanel
from installer.widgets.tfvars_preview import TfvarsPreview


def test_admin_config_serialization() -> None:
    """Test AdminConfig model conversion to tfvars dictionary and HCL format."""
    cfg = AdminConfig(
        project_id="test-argolis-proj",
        region="europe-west2",
        workstation_user="user@gcp.altostrat.com",
        enable_vpc_sc=False,
    )
    d = cfg.to_tfvars_dict()
    assert d["project_id"] == "test-argolis-proj"
    assert d["region"] == "europe-west2"
    assert d["workstation_user"] == "user@gcp.altostrat.com"
    assert d["enable_vpc_sc"] is False
    assert "organization_id" not in d

    hcl = cfg.to_hcl()
    assert 'project_id = "test-argolis-proj"' in hcl
    assert 'enable_vpc_sc = false' in hcl

    # With VPC-SC enabled
    cfg_vpc = AdminConfig(
        project_id="test-argolis-proj",
        region="us-central1",
        workstation_user="user@googlecloud.corp-partner.google.com",
        enable_vpc_sc=True,
        organization_id="organizations/123456789",
    )
    d_vpc = cfg_vpc.to_tfvars_dict()
    assert d_vpc["enable_vpc_sc"] is True
    assert d_vpc["organization_id"] == "organizations/123456789"

    hcl_vpc = cfg_vpc.to_hcl()
    assert 'enable_vpc_sc = true' in hcl_vpc
    assert 'organization_id = "organizations/123456789"' in hcl_vpc


@pytest.mark.asyncio
async def test_admin_preflight_flow() -> None:
    """Test AdminPreflight check execution, reactive updates, and navigation."""
    with (
        patch("installer.screens.admin.preflight.shutil.which", return_value="/usr/bin/gcloud"),
        patch("installer.screens.admin.preflight.check_terraform_installed", return_value=(True, "Terraform v1.5.7")),
        patch("installer.screens.admin.preflight.check_auth", new_callable=AsyncMock, return_value=("user@gcp.altostrat.com", True)),
        patch("installer.screens.admin.preflight.gcloud", new_callable=AsyncMock, return_value="Google Cloud SDK 450.0.0"),
        patch("installer.core.config.PhaseConfig.read_admin_config", return_value=None),
    ):
        app = WorkstationInstaller()
        async with app.run_test(size=(120, 60)) as pilot:
            await pilot.pause()
            # Push preflight screen
            await app.push_screen(AdminPreflight())
            await pilot.pause()

            assert isinstance(app.screen, AdminPreflight)
            panel = app.screen.query_one("#admin-preflight-panel", PreflightPanel)
            continue_btn = app.screen.query_one("#btn-continue", Button)

            # Wait for background worker to complete checks
            for _ in range(15):
                if not continue_btn.disabled:
                    break
                await pilot.pause(0.1)

            assert panel.all_passed()
            assert not continue_btn.disabled

            # Press Continue to proceed to Configure
            continue_btn.press()
            await pilot.pause()

            assert isinstance(app.screen, AdminConfigure)
            assert app.screen.config.workstation_user == "user@gcp.altostrat.com"


@pytest.mark.asyncio
async def test_admin_configure_validation_and_vpc_sc_toggle() -> None:
    """Test form input validation, error messaging, and VPC-SC toggling."""
    config = AdminConfig(
        project_id="test-proj",
        region="europe-west2",
        workstation_user="user@gcp.altostrat.com",
        enable_vpc_sc=False,
    )
    app = WorkstationInstaller()
    async with app.run_test(size=(120, 60)) as pilot:
        await app.push_screen(AdminConfigure(config))
        await pilot.pause()

        assert isinstance(app.screen, AdminConfigure)
        user_input = app.screen.query_one("#input-workstation-user", Input)
        user_msg = app.screen.query_one("#msg-user-error", Static)
        switch_vpc = app.screen.query_one("#switch-vpc-sc", Switch)
        org_container = app.screen.query_one("#container-org")

        # Initial validation message
        assert "Valid Argolis identity" in str(user_msg.content)
        assert org_container.has_class("hidden")

        # Enter invalid email
        user_input.value = "invalid-user@gmail.com"
        await pilot.pause()
        assert "not a valid Argolis identity" in str(user_msg.content)

        # Fix email
        user_input.value = "developer@gcp.altostrat.com"
        await pilot.pause()
        assert "Valid Argolis identity" in str(user_msg.content)

        # Toggle VPC-SC on
        switch_vpc.value = True
        await pilot.pause()
        assert not org_container.has_class("hidden")

        # Set manual org input
        input_org = app.screen.query_one("#input-org", Input)
        input_org.value = "123456789"
        await pilot.pause()

        # Submit form to navigate to Review
        app.screen.query_one("#btn-next", Button).press()
        await pilot.pause()

        assert isinstance(app.screen, AdminReview)
        assert app.screen.config.organization_id == "organizations/123456789"
        assert app.screen.config.enable_vpc_sc is True


@pytest.mark.asyncio
async def test_admin_review_and_copy_commands() -> None:
    """Test AdminReview screen rendering and Copy Commands functionality."""
    config = AdminConfig(
        project_id="test-proj",
        region="europe-west2",
        workstation_user="admin@gcp.altostrat.com",
        enable_vpc_sc=True,
        organization_id="organizations/987654321",
    )
    app = WorkstationInstaller()
    async with app.run_test(size=(120, 60)) as pilot:
        await app.push_screen(AdminReview(config))
        await pilot.pause()

        assert isinstance(app.screen, AdminReview)
        preview = app.screen.query_one("#admin-tfvars-preview", TfvarsPreview)
        assert "test-proj" in preview.content
        assert "organizations/987654321" in preview.content

        # Click Copy Commands
        app.screen.query_one("#btn-copy", Button).press()
        await pilot.pause()

        # Click Back
        app.screen.query_one("#btn-back", Button).press()
        await pilot.pause()
        assert not isinstance(app.screen, AdminReview)


@pytest.mark.asyncio
async def test_admin_deploy_mock_execution() -> None:
    """Test AdminDeploy execution flow with mocked gcloud and terraform calls."""
    config = AdminConfig(
        project_id="test-deploy-proj",
        region="europe-west2",
        workstation_user="admin@gcp.altostrat.com",
        enable_vpc_sc=False,
    )

    with (
        patch("installer.screens.admin.deploy.gcloud", new_callable=AsyncMock, return_value=""),
        patch("installer.screens.admin.deploy.enable_apis", new_callable=AsyncMock),
        patch("installer.screens.admin.deploy.create_state_bucket", new_callable=AsyncMock, return_value=True),
        patch("installer.screens.admin.deploy.ensure_adc_or_token", new_callable=AsyncMock, return_value={}),
        patch("installer.screens.admin.deploy.terraform_stream", new_callable=AsyncMock, return_value=0),
        patch("installer.core.config.PhaseConfig.write_tfvars", return_value=""),
    ):
        app = WorkstationInstaller()
        async with app.run_test(size=(120, 60)) as pilot:
            await app.push_screen(AdminDeploy(config))
            await pilot.pause()

            assert isinstance(app.screen, AdminDeploy)
            done_btn = app.screen.query_one("#btn-done", Button)

            # Wait for deployment worker to finish
            for _ in range(15):
                if not done_btn.disabled:
                    break
                await pilot.pause(0.1)

            assert not done_btn.disabled
            summary = app.screen.query_one("#summary-details", Static)
            assert "test-deploy-proj" in str(summary.content)

            # Press Done to return home
            done_btn.press()
            await pilot.pause()
            assert isinstance(app.screen, RoleSelector)


@pytest.mark.asyncio
async def test_full_admin_bootstrap_navigation() -> None:
    """Test end-to-end screen transitions: Home -> Preflight -> Configure -> Review -> Deploy -> Home."""
    with (
        patch("installer.screens.admin.preflight.shutil.which", return_value="/usr/bin/gcloud"),
        patch("installer.screens.admin.preflight.check_terraform_installed", return_value=(True, "Terraform v1.5.7")),
        patch("installer.screens.admin.preflight.check_auth", new_callable=AsyncMock, return_value=("user@gcp.altostrat.com", True)),
        patch("installer.screens.admin.preflight.gcloud", new_callable=AsyncMock, return_value="Google Cloud SDK 450.0.0"),
        patch("installer.screens.admin.deploy.gcloud", new_callable=AsyncMock, return_value=""),
        patch("installer.screens.admin.deploy.enable_apis", new_callable=AsyncMock),
        patch("installer.screens.admin.deploy.create_state_bucket", new_callable=AsyncMock, return_value=True),
        patch("installer.screens.admin.deploy.ensure_adc_or_token", new_callable=AsyncMock, return_value={}),
        patch("installer.screens.admin.deploy.terraform_stream", new_callable=AsyncMock, return_value=0),
        patch("installer.core.config.PhaseConfig.write_tfvars", return_value=""),
        patch("installer.core.config.PhaseConfig.read_admin_config", return_value=None),
    ):
        app = WorkstationInstaller()
        async with app.run_test(size=(120, 60)) as pilot:
            await pilot.pause()
            assert isinstance(app.screen, RoleSelector)

            # 1. Click Admin Bootstrap on Home screen
            app.screen.query_one("#btn-admin", Button).press()
            await pilot.pause()
            assert isinstance(app.screen, AdminPreflight)

            # 2. Wait for checks and press Continue
            continue_btn = app.screen.query_one("#btn-continue", Button)
            for _ in range(15):
                if not continue_btn.disabled:
                    break
                await pilot.pause(0.1)
            continue_btn.press()
            await pilot.pause()
            assert isinstance(app.screen, AdminConfigure)

            # 3. Enter project and submit
            app.screen.query_one("#input-project-id", Input).value = "e2e-admin-proj"
            app.screen.query_one("#input-workstation-user", Input).value = "e2e-user@gcp.altostrat.com"
            app.screen.query_one("#btn-next", Button).press()
            await pilot.pause()
            assert isinstance(app.screen, AdminReview)

            # 4. Test Back navigation from Review to Configure
            app.screen.query_one("#btn-back", Button).press()
            await pilot.pause()
            assert isinstance(app.screen, AdminConfigure)

            # 5. Forward again to Review
            app.screen.query_one("#btn-next", Button).press()
            await pilot.pause()
            assert isinstance(app.screen, AdminReview)

            # 6. Click Deploy Now
            app.screen.query_one("#btn-deploy", Button).press()
            await pilot.pause()
            assert isinstance(app.screen, AdminDeploy)

            # 7. Wait for deploy completion
            done_btn = app.screen.query_one("#btn-done", Button)
            for _ in range(15):
                if not done_btn.disabled:
                    break
                await pilot.pause(0.1)
            assert not done_btn.disabled

            # 8. Press Done to return to Home
            done_btn.press()
            await pilot.pause()
            assert isinstance(app.screen, RoleSelector)
