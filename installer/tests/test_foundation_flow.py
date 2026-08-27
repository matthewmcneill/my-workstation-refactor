"""Comprehensive integration tests for the User Foundation (Phase 2) wizard flow."""

from unittest.mock import AsyncMock, patch
import pytest
from textual.widgets import Button, Input, Select, Static

from installer.app import WorkstationInstaller
from installer.screens.foundation import (
    FoundationConfig,
    FoundationConfigure,
    FoundationDeploy,
    FoundationPreflight,
    FoundationReview,
)
from installer.screens.role_selector import RoleSelector
from installer.widgets.preflight_panel import PreflightPanel
from installer.widgets.tfvars_preview import TfvarsPreview


def test_foundation_config_serialization() -> None:
    """Test FoundationConfig model conversion to tfvars dictionary and HCL format."""
    cfg = FoundationConfig(
        project_id="test-foundation-proj",
        region="europe-west2",
        tf_sa="terraform-provisioner-sa@test-foundation-proj.iam.gserviceaccount.com",
    )
    d = cfg.to_tfvars_dict()
    assert d["project_id"] == "test-foundation-proj"
    assert d["region"] == "europe-west2"
    assert d["tf_sa"] == "terraform-provisioner-sa@test-foundation-proj.iam.gserviceaccount.com"

    hcl = cfg.to_hcl()
    assert 'project_id = "test-foundation-proj"' in hcl
    assert 'region = "europe-west2"' in hcl
    assert 'tf_sa = "terraform-provisioner-sa@test-foundation-proj.iam.gserviceaccount.com"' in hcl

    # Without tf_sa (fallback to ADC)
    cfg_no_sa = FoundationConfig(
        project_id="test-foundation-proj",
        region="us-central1",
        tf_sa="",
    )
    d_no_sa = cfg_no_sa.to_tfvars_dict()
    assert d_no_sa["project_id"] == "test-foundation-proj"
    assert d_no_sa["region"] == "us-central1"
    assert "tf_sa" not in d_no_sa

    hcl_no_sa = cfg_no_sa.to_hcl()
    assert 'project_id = "test-foundation-proj"' in hcl_no_sa
    assert "tf_sa" not in hcl_no_sa


@pytest.mark.asyncio
async def test_foundation_preflight_flow() -> None:
    """Test FoundationPreflight check execution, SA resolution, and navigation."""
    with (
        patch("installer.screens.foundation.preflight.shutil.which", return_value="/usr/bin/gcloud"),
        patch("installer.screens.foundation.preflight.check_terraform_installed", return_value=(True, "Terraform v1.5.7")),
        patch("installer.screens.foundation.preflight.check_auth", new_callable=AsyncMock, return_value=("user@gcp.altostrat.com", True)),
        patch("installer.screens.foundation.preflight.gcloud", new_callable=AsyncMock, return_value="Google Cloud SDK 450.0.0"),
        patch("installer.screens.foundation.preflight.resolve_tf_sa", new_callable=AsyncMock, return_value="terraform-provisioner-sa@test-proj.iam.gserviceaccount.com"),
        patch("installer.core.config.PhaseConfig.read_admin_config", return_value={"project_id": "test-proj", "region": "europe-west2"}),
    ):
        app = WorkstationInstaller()
        async with app.run_test(size=(120, 60)) as pilot:
            await pilot.pause()
            # Push preflight screen
            await app.push_screen(FoundationPreflight())
            await pilot.pause()

            assert isinstance(app.screen, FoundationPreflight)
            panel = app.screen.query_one("#foundation-preflight-panel", PreflightPanel)
            continue_btn = app.screen.query_one("#btn-continue", Button)

            # Wait for background worker to complete checks
            for _ in range(15):
                if not continue_btn.disabled:
                    break
                await pilot.pause(0.1)

            assert panel.all_passed()
            assert not continue_btn.disabled
            assert app.screen.resolved_tf_sa == "terraform-provisioner-sa@test-proj.iam.gserviceaccount.com"

            # Press Continue to proceed to Configure
            continue_btn.press()
            await pilot.pause()

            assert isinstance(app.screen, FoundationConfigure)
            assert app.screen.config.project_id == "test-proj"
            assert app.screen.config.tf_sa == "terraform-provisioner-sa@test-proj.iam.gserviceaccount.com"


@pytest.mark.asyncio
async def test_foundation_configure_validation_and_submission() -> None:
    """Test FoundationConfigure input validation and submission to Review."""
    config = FoundationConfig(
        project_id="test-proj",
        region="europe-west2",
        tf_sa="terraform-provisioner-sa@test-proj.iam.gserviceaccount.com",
    )
    app = WorkstationInstaller()
    async with app.run_test(size=(120, 60)) as pilot:
        await app.push_screen(FoundationConfigure(config))
        await pilot.pause()

        assert isinstance(app.screen, FoundationConfigure)
        proj_input = app.screen.query_one("#input-project-id", Input)
        proj_msg = app.screen.query_one("#msg-project-id", Static)
        sa_info = app.screen.query_one("#label-tf-sa-info", Static)

        assert "terraform-provisioner-sa" in str(sa_info.content)

        # Clear project ID and test validation
        proj_input.value = ""
        await pilot.pause()
        assert "Project ID is required" in str(proj_msg.content)

        # Set valid project ID and select region
        proj_input.value = "my-validated-proj"
        await pilot.pause()
        assert str(proj_msg.content) == ""

        select_region = app.screen.query_one("#select-region", Select)
        select_region.value = "us-central1"
        await pilot.pause()

        # Submit form
        app.screen.query_one("#btn-next", Button).press()
        await pilot.pause()

        assert isinstance(app.screen, FoundationReview)
        assert app.screen.config.project_id == "my-validated-proj"
        assert app.screen.config.region == "us-central1"
        assert app.screen.config.tf_sa == "terraform-provisioner-sa@test-proj.iam.gserviceaccount.com"


@pytest.mark.asyncio
async def test_foundation_review_and_copy_commands() -> None:
    """Test FoundationReview screen rendering and Copy Commands action."""
    config = FoundationConfig(
        project_id="test-review-proj",
        region="europe-west2",
        tf_sa="terraform-provisioner-sa@test-review-proj.iam.gserviceaccount.com",
    )
    app = WorkstationInstaller()
    async with app.run_test(size=(120, 60)) as pilot:
        await app.push_screen(FoundationReview(config))
        await pilot.pause()

        assert isinstance(app.screen, FoundationReview)
        preview = app.screen.query_one("#foundation-tfvars-preview", TfvarsPreview)
        assert "test-review-proj" in preview.content
        assert "terraform-provisioner-sa" in preview.content

        # Click Copy Commands
        app.screen.query_one("#btn-copy", Button).press()
        await pilot.pause()

        # Click Back
        app.screen.query_one("#btn-back", Button).press()
        await pilot.pause()
        assert not isinstance(app.screen, FoundationReview)


@pytest.mark.asyncio
async def test_foundation_deploy_mock_execution() -> None:
    """Test FoundationDeploy execution flow with mocked gcloud and terraform calls."""
    config = FoundationConfig(
        project_id="test-deploy-proj",
        region="europe-west2",
        tf_sa="terraform-provisioner-sa@test-deploy-proj.iam.gserviceaccount.com",
    )

    with (
        patch("installer.screens.foundation.deploy.gcloud", new_callable=AsyncMock, return_value=""),
        patch("installer.screens.foundation.deploy.enable_apis", new_callable=AsyncMock),
        patch("installer.screens.foundation.deploy.create_state_bucket", new_callable=AsyncMock, return_value=True),
        patch("installer.screens.foundation.deploy.ensure_adc_or_token", new_callable=AsyncMock, return_value={}),
        patch("installer.screens.foundation.deploy.terraform_stream", new_callable=AsyncMock, return_value=0),
        patch("installer.core.config.PhaseConfig.write_tfvars", return_value=""),
    ):
        app = WorkstationInstaller()
        async with app.run_test(size=(120, 60)) as pilot:
            await app.push_screen(FoundationDeploy(config))
            await pilot.pause()

            assert isinstance(app.screen, FoundationDeploy)
            done_btn = app.screen.query_one("#btn-done", Button)

            # Wait for deployment worker to finish
            for _ in range(15):
                if not done_btn.disabled:
                    break
                await pilot.pause(0.1)

            assert not done_btn.disabled
            summary = app.screen.query_one("#summary-details", Static)
            assert "test-deploy-proj" in str(summary.content)
            assert "workstation-vpc" in str(summary.content)
            assert "my-workstation-cluster" in str(summary.content)

            # Press Done to return home
            done_btn.press()
            await pilot.pause()
            assert isinstance(app.screen, RoleSelector)


@pytest.mark.asyncio
async def test_full_foundation_navigation() -> None:
    """Test end-to-end screen transitions for User Foundation flow."""
    with (
        patch("installer.screens.foundation.preflight.shutil.which", return_value="/usr/bin/gcloud"),
        patch("installer.screens.foundation.preflight.check_terraform_installed", return_value=(True, "Terraform v1.5.7")),
        patch("installer.screens.foundation.preflight.check_auth", new_callable=AsyncMock, return_value=("user@gcp.altostrat.com", True)),
        patch("installer.screens.foundation.preflight.gcloud", new_callable=AsyncMock, return_value="Google Cloud SDK 450.0.0"),
        patch("installer.screens.foundation.preflight.resolve_tf_sa", new_callable=AsyncMock, return_value="terraform-provisioner-sa@e2e-foundation-proj.iam.gserviceaccount.com"),
        patch("installer.screens.foundation.deploy.gcloud", new_callable=AsyncMock, return_value=""),
        patch("installer.screens.foundation.deploy.enable_apis", new_callable=AsyncMock),
        patch("installer.screens.foundation.deploy.create_state_bucket", new_callable=AsyncMock, return_value=True),
        patch("installer.screens.foundation.deploy.ensure_adc_or_token", new_callable=AsyncMock, return_value={}),
        patch("installer.screens.foundation.deploy.terraform_stream", new_callable=AsyncMock, return_value=0),
        patch("installer.core.config.PhaseConfig.write_tfvars", return_value=""),
        patch("installer.core.config.PhaseConfig.read_admin_config", return_value=None),
    ):
        app = WorkstationInstaller()
        async with app.run_test(size=(120, 60)) as pilot:
            await pilot.pause()
            assert isinstance(app.screen, RoleSelector)

            # 1. Navigate directly to Foundation Preflight (entry point for foundation flow)
            from installer.screens.foundation import FoundationPreflight as FP
            await app.push_screen(FP())
            await pilot.pause()
            assert isinstance(app.screen, FoundationPreflight)

            # 2. Wait for checks and press Continue
            continue_btn = app.screen.query_one("#btn-continue", Button)
            for _ in range(15):
                if not continue_btn.disabled:
                    break
                await pilot.pause(0.1)
            continue_btn.press()
            await pilot.pause()
            assert isinstance(app.screen, FoundationConfigure)

            # 3. Enter project and submit
            app.screen.query_one("#input-project-id", Input).value = "e2e-foundation-proj"
            app.screen.query_one("#btn-next", Button).press()
            await pilot.pause()
            assert isinstance(app.screen, FoundationReview)

            # 4. Test Back navigation from Review to Configure
            app.screen.query_one("#btn-back", Button).press()
            await pilot.pause()
            assert isinstance(app.screen, FoundationConfigure)

            # 5. Forward again to Review
            app.screen.query_one("#btn-next", Button).press()
            await pilot.pause()
            assert isinstance(app.screen, FoundationReview)

            # 6. Click Deploy Now
            app.screen.query_one("#btn-deploy", Button).press()
            await pilot.pause()
            assert isinstance(app.screen, FoundationDeploy)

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
