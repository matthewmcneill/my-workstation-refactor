"""Textual pilot integration tests for WorkstationInstaller app."""

import pytest
from installer.app import WorkstationInstaller
from installer.screens.role_selector import RoleSelector


@pytest.mark.asyncio
async def test_app_starts_and_quits() -> None:
    app = WorkstationInstaller()
    async with app.run_test() as pilot:
        await pilot.pause()
        # App now starts on the RoleSelector screen
        assert isinstance(app.screen, RoleSelector)
        # Press q to quit
        await pilot.press("q")
        await pilot.pause()
        assert app.is_running is False
