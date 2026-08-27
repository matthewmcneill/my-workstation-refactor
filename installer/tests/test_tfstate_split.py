"""Unit tests for split tfstate project functionality and backward compatibility."""

import pytest
from pathlib import Path
from installer.screens.admin.configure import AdminConfig
from installer.screens.foundation.configure import FoundationConfig
from installer.screens.workstation.create import WorkstationConfig
from installer.core.terraform import generate_workstation_tf_files


def test_admin_config_split_tfstate() -> None:
    """Test AdminConfig properties and serialization with tfstate_project set."""
    cfg = AdminConfig(
        project_id="matt-workstations",
        region="europe-west2",
        workstation_user="matt@gcp.altostrat.com",
        tfstate_project="matt-tfstate",
    )
    assert cfg.effective_tfstate_project == "matt-tfstate"
    assert cfg.effective_tfstate_bucket == "tfstate-matt-workstations"
    assert cfg.state_prefix("admin-bootstrap") == "admin-bootstrap"

    tfvars_dict = cfg.to_tfvars_dict()
    assert tfvars_dict["tfstate_project"] == "matt-tfstate"

    hcl = cfg.to_hcl()
    assert 'tfstate_project = "matt-tfstate"' in hcl


def test_admin_config_legacy_tfstate() -> None:
    """Test AdminConfig properties and serialization without tfstate_project (legacy mode)."""
    cfg = AdminConfig(
        project_id="matt-workstations",
        region="europe-west2",
        workstation_user="matt@gcp.altostrat.com",
    )
    assert cfg.effective_tfstate_project == "matt-workstations"
    assert cfg.effective_tfstate_bucket == "matt-workstations-tfstate"
    assert cfg.state_prefix("admin-bootstrap") == "admin-bootstrap"

    tfvars_dict = cfg.to_tfvars_dict()
    assert "tfstate_project" not in tfvars_dict

    hcl = cfg.to_hcl()
    assert "tfstate_project" not in hcl


def test_foundation_config_split_and_legacy() -> None:
    """Test FoundationConfig properties under split and legacy configurations."""
    # Split
    split_cfg = FoundationConfig(
        project_id="matt-workstations",
        region="europe-west2",
        tfstate_project="matt-tfstate",
    )
    assert split_cfg.effective_tfstate_project == "matt-tfstate"
    assert split_cfg.effective_tfstate_bucket == "tfstate-matt-workstations"
    assert split_cfg.state_prefix("user-foundation") == "user-foundation"

    # Legacy
    legacy_cfg = FoundationConfig(
        project_id="matt-workstations",
        region="europe-west2",
    )
    assert legacy_cfg.effective_tfstate_project == "matt-workstations"
    assert legacy_cfg.effective_tfstate_bucket == "matt-workstations-foundation-tfstate"


def test_workstation_config_split_and_legacy() -> None:
    """Test WorkstationConfig properties under split and legacy configurations."""
    # Split
    split_cfg = WorkstationConfig(
        project_id="matt-workstations",
        workstation_name="dev-ws",
        tfstate_project="matt-tfstate",
    )
    assert split_cfg.effective_tfstate_project == "matt-tfstate"
    assert split_cfg.effective_tfstate_bucket == "tfstate-matt-workstations"
    assert split_cfg.state_prefix() == "ws-dev-ws"

    # Legacy
    legacy_cfg = WorkstationConfig(
        project_id="matt-workstations",
        workstation_name="dev-ws",
    )
    assert legacy_cfg.effective_tfstate_project == "matt-workstations"
    assert legacy_cfg.effective_tfstate_bucket == "matt-workstations-ws-dev-ws-tfstate"
    assert legacy_cfg.state_prefix() == "ws-dev-ws"


def test_generate_workstation_tf_files_remote_state(tmp_path: Path) -> None:
    """Test generate_workstation_tf_files generates correct remote state bucket."""
    split_dir = tmp_path / "split_ws"
    generate_workstation_tf_files(
        split_dir,
        project_id="matt-workstations",
        tf_sa="sa@matt-workstations.iam.gserviceaccount.com",
        tfstate_project="matt-tfstate",
    )
    main_tf_split = (split_dir / "main.tf").read_text()
    assert 'bucket = "tfstate-matt-workstations"' in main_tf_split
    assert 'prefix = "user-foundation"' in main_tf_split

    legacy_dir = tmp_path / "legacy_ws"
    generate_workstation_tf_files(
        legacy_dir,
        project_id="matt-workstations",
        tf_sa="sa@matt-workstations.iam.gserviceaccount.com",
    )
    main_tf_legacy = (legacy_dir / "main.tf").read_text()
    assert 'bucket = "${var.project_id}-foundation-tfstate"' in main_tf_legacy
