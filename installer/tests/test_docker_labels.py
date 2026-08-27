"""Unit tests for Docker label models and predefined images."""

import pytest
from installer.core.docker_labels import (
    GOOGLE_STANDARD_IMAGES,
    WORKSTATION_LABEL_KEYS,
    ImageDefaults,
    extract_image_defaults,
)


def test_google_standard_images_list() -> None:
    assert len(GOOGLE_STANDARD_IMAGES) >= 10
    uris = [img["uri"] for img in GOOGLE_STANDARD_IMAGES]
    assert any("code-oss:latest" in u for u in uris)
    assert any("intellij-ultimate:latest" in u for u in uris)
    assert all("name" in img and "uri" in img and "description" in img for img in GOOGLE_STANDARD_IMAGES)


def test_workstation_label_keys() -> None:
    assert "com.google.cloud.workstations.port" in WORKSTATION_LABEL_KEYS
    assert "com.google.cloud.workstations.machine_type" in WORKSTATION_LABEL_KEYS
    assert "com.google.cloud.workstations.idle_timeout" in WORKSTATION_LABEL_KEYS
    assert "com.google.cloud.workstations.running_timeout" in WORKSTATION_LABEL_KEYS
    assert "com.google.cloud.workstations.disk_size" in WORKSTATION_LABEL_KEYS


@pytest.mark.asyncio
async def test_extract_image_defaults_predefined() -> None:
    predefined_uri = "us-central1-docker.pkg.dev/cloud-workstations-images/predefined/code-oss:latest"
    defaults = await extract_image_defaults(predefined_uri)
    assert defaults.machine_type == "e2-standard-4"
    assert defaults.machine_type_source == "platform_default"
    assert defaults.idle_timeout == 21600
    assert defaults.disk_size == 100
    assert defaults.port == 80
