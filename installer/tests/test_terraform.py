"""Unit tests for Terraform generation and streaming utilities."""

from pathlib import Path
import pytest
from installer.core.terraform import (
    check_terraform_installed,
    generate_workstation_tf_files,
    terraform_stream,
)


class TestTerraformCore:
    """Tests for terraform helpers."""

    def test_check_terraform_installed_runs(self) -> None:
        installed, version_str = check_terraform_installed()
        # Should return a tuple (bool, str | None) without error
        assert isinstance(installed, bool)
        if installed:
            assert version_str is not None
            assert "Terraform" in version_str

    def test_generate_workstation_tf_files(self, tmp_path: Path) -> None:
        ws_dir = tmp_path / "my-new-ws"
        files = generate_workstation_tf_files(
            ws_dir=ws_dir,
            project_id="test-project-123",
            tf_sa="sa@test-project-123.iam.gserviceaccount.com",
        )

        assert "main.tf" in files
        assert "variables.tf" in files
        assert "provider.tf" in files
        assert "backend.tf" in files

        # Check files were written to disk
        assert (ws_dir / "main.tf").is_file()
        assert (ws_dir / "variables.tf").is_file()
        assert (ws_dir / "provider.tf").is_file()
        assert (ws_dir / "backend.tf").is_file()

        # Check content markers
        assert "${var.project_id}-foundation-tfstate" in files["main.tf"]
        assert "workstation_cluster_name" in files["main.tf"]
        assert 'variable "workstation_name"' in files["variables.tf"]
        assert 'target_service_account = var.tf_sa' in files["provider.tf"]
        assert 'backend "gcs"' in files["backend.tf"]
