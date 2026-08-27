"""Unit and integration tests for custom Textual widgets."""

import pytest
from textual.app import App, ComposeResult
from installer.widgets.image_selector import ImageSelector
from installer.widgets.preflight_panel import PreflightPanel
from installer.widgets.step_progress import StepProgress
from installer.widgets.terraform_log import TerraformLog
from installer.widgets.tfvars_preview import TfvarsPreview


class WidgetTestApp(App):
    """Test harness application containing all custom widgets."""

    def compose(self) -> ComposeResult:
        yield PreflightPanel(id="test-preflight")
        yield TfvarsPreview(id="test-tfvars")
        yield TerraformLog(id="test-tflog")
        yield StepProgress(steps=["Step 1", "Step 2", "Step 3"], id="test-progress")
        yield ImageSelector(
            custom_images=[{"name": "test-img", "uri": "pkg.dev/img:latest"}],
            id="test-image-selector",
        )


@pytest.mark.asyncio
async def test_preflight_panel() -> None:
    app = WidgetTestApp()
    async with app.run_test() as pilot:
        panel = app.query_one("#test-preflight", PreflightPanel)
        panel.set_checks([
            {"key": "gcloud", "label": "GCloud CLI Installed", "status": "pending"},
            {"key": "auth", "label": "Argolis Auth", "status": "pending"},
        ])
        await pilot.pause()

        assert not panel.all_passed()
        assert not panel.has_failures()

        panel.update_check("gcloud", "pass", "Found v450.0")
        panel.update_check("auth", "pass", "user@gcp.altostrat.com")
        await pilot.pause()

        assert panel.all_passed()
        assert not panel.has_failures()

        panel.update_check("auth", "fail", "Invalid domain")
        await pilot.pause()
        assert not panel.all_passed()
        assert panel.has_failures()


@pytest.mark.asyncio
async def test_tfvars_preview() -> None:
    app = WidgetTestApp()
    async with app.run_test() as pilot:
        preview = app.query_one("#test-tfvars", TfvarsPreview)
        preview.update_content('project_id = "test-proj"\nregion = "europe-west2"\n')
        await pilot.pause()
        assert "test-proj" in preview.content


@pytest.mark.asyncio
async def test_terraform_log() -> None:
    app = WidgetTestApp()
    async with app.run_test() as pilot:
        log = app.query_one("#test-tflog", TerraformLog)
        log.write_line("Plan: 2 to add, 1 to change, 0 to destroy.")
        await pilot.pause()
        assert log.add_count == 2
        assert log.change_count == 1
        assert log.destroy_count == 0

        log.write_line("Apply complete! Resources: 2 added, 1 changed, 0 destroyed.")
        await pilot.pause()
        assert log.add_count == 2

        log.clear_log()
        await pilot.pause()
        assert log.add_count == 0


@pytest.mark.asyncio
async def test_step_progress() -> None:
    app = WidgetTestApp()
    async with app.run_test() as pilot:
        progress = app.query_one("#test-progress", StepProgress)
        assert progress.current_step == 0

        progress.next_step()
        await pilot.pause()
        assert progress.current_step == 1

        progress.next_step()
        await pilot.pause()
        assert progress.current_step == 2

        # Cannot exceed max steps
        progress.next_step()
        await pilot.pause()
        assert progress.current_step == 2

        progress.prev_step()
        await pilot.pause()
        assert progress.current_step == 1


@pytest.mark.asyncio
async def test_image_selector() -> None:
    app = WidgetTestApp()
    async with app.run_test() as pilot:
        selector = app.query_one("#test-image-selector", ImageSelector)
        assert len(selector.custom_images) == 1
        assert len(selector.standard_images) > 0
