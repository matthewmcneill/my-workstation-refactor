"""Unit tests for PhaseConfig tfvars parsing, writing, and environmental detection."""

from pathlib import Path
import pytest
from installer.core.config import PhaseConfig


@pytest.fixture
def phase_config(tmp_path: Path) -> PhaseConfig:
    return PhaseConfig(repo_root=tmp_path)


class TestTfvarsParsingAndWriting:
    """Tests for reading and writing terraform.tfvars."""

    def test_read_nonexistent_file(self, phase_config: PhaseConfig, tmp_path: Path) -> None:
        result = phase_config.read_tfvars(tmp_path / "does_not_exist.tfvars")
        assert result == {}

    def test_read_standard_tfvars(self, phase_config: PhaseConfig, tmp_path: Path) -> None:
        tfvars_file = tmp_path / "sample.tfvars"
        tfvars_file.write_text(
            """# Configuration file
project_id                = "my-argolis-project"
region                    = "europe-west2"
workstation_name          = "test-ws"
workstation_display_name  = "Test Workstation"
workstation_user          = "user@gcp.altostrat.com"
workstation_image         = "us-central1-docker.pkg.dev/cloud-workstations-images/predefined/code-oss:latest"
machine_type              = "e2-standard-4"
idle_timeout              = 21600
running_timeout           = 43200
workstation_disk_size     = 100
enable_gpu                = false
auto_start                = true
// Inline comment test
tf_sa                     = "sa@project.iam.gserviceaccount.com" # trailing comment
""",
            encoding="utf-8",
        )

        parsed = phase_config.read_tfvars(tfvars_file)
        assert parsed["project_id"] == "my-argolis-project"
        assert parsed["region"] == "europe-west2"
        assert parsed["workstation_name"] == "test-ws"
        assert parsed["machine_type"] == "e2-standard-4"
        assert parsed["idle_timeout"] == 21600
        assert parsed["running_timeout"] == 43200
        assert parsed["workstation_disk_size"] == 100
        assert parsed["enable_gpu"] is False
        assert parsed["auto_start"] is True
        assert parsed["tf_sa"] == "sa@project.iam.gserviceaccount.com"

    def test_write_and_read_roundtrip(self, phase_config: PhaseConfig, tmp_path: Path) -> None:
        target_file = tmp_path / "output.tfvars"
        original_data = {
            "project_id": "test-proj-123",
            "region": "europe-west2",
            "disk_size": 200,
            "is_custom": True,
            "disabled_flag": False,
        }

        content = phase_config.write_tfvars(target_file, original_data)
        assert 'project_id = "test-proj-123"' in content
        assert 'disk_size = 200' in content
        assert 'is_custom = true' in content
        assert 'disabled_flag = false' in content

        read_back = phase_config.read_tfvars(target_file)
        assert read_back == original_data


class TestConfigDetection:
    """Tests for project/region/active-workstations detection."""

    def test_detect_project_from_env(self, phase_config: PhaseConfig, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("DEVSHELL_PROJECT_ID", "argolis-devshell-proj")
        assert phase_config.detect_project() == "argolis-devshell-proj"

        monkeypatch.delenv("DEVSHELL_PROJECT_ID", raising=False)
        monkeypatch.setenv("GOOGLE_CLOUD_PROJECT", "argolis-gcp-proj")
        assert phase_config.detect_project() == "argolis-gcp-proj"

    def test_detect_region_defaults(self, phase_config: PhaseConfig) -> None:
        region = phase_config.detect_region()
        assert region == "europe-west2"

    def test_list_active_workstations(self, phase_config: PhaseConfig, tmp_path: Path) -> None:
        ws_root = tmp_path / "terraform" / "active-workstations"
        ws1 = ws_root / "ws-alice"
        ws2 = ws_root / "ws-bob"
        ws1.mkdir(parents=True)
        ws2.mkdir(parents=True)

        phase_config.write_tfvars(ws1 / "terraform.tfvars", {
            "workstation_name": "ws-alice",
            "workstation_user": "alice@gcp.altostrat.com",
        })
        phase_config.write_tfvars(ws2 / "terraform.tfvars", {
            "workstation_name": "ws-bob",
            "workstation_user": "bob@gcp.altostrat.com",
        })

        active = phase_config.list_active_workstations()
        assert len(active) == 2
        names = [w["workstation_name"] for w in active]
        assert "ws-alice" in names
        assert "ws-bob" in names
        assert all("_dir" in w for w in active)
