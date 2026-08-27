"""Textual pilot integration tests for WorkstationInstaller app."""

import pytest
from installer.app import WorkstationInstaller
from installer.screens.home import HomeScreen


@pytest.mark.asyncio
async def test_app_starts_and_quits() -> None:
    app = WorkstationInstaller()
    async with app.run_test() as pilot:
        await pilot.pause()
        # Verify active screen is HomeScreen
        assert isinstance(app.screen, HomeScreen)
        assert app.screen.query_one("#home-title") is not None
        # Press q to quit
        await pilot.press("q")
        await pilot.pause()
        assert app.is_running is False
