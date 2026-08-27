"""Workstation lifecycle screens and configuration models (Phase 3)."""

from installer.screens.workstation.create import (
    WorkstationConfig,
    WorkstationConfigure,
    WorkstationCreateImage,
    WorkstationDeploy,
    WorkstationReview,
)
from installer.screens.workstation.dashboard import WorkstationDashboard
from installer.screens.workstation.destroy import WorkstationDestroy
from installer.screens.workstation.nuke import WorkstationNuke

__all__ = [
    "WorkstationConfig",
    "WorkstationConfigure",
    "WorkstationCreateImage",
    "WorkstationDashboard",
    "WorkstationDeploy",
    "WorkstationDestroy",
    "WorkstationNuke",
    "WorkstationReview",
]
