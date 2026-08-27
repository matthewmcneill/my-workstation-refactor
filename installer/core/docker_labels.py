"""Docker image label extraction and standard/custom workstation image discovery."""

from dataclasses import dataclass
from typing import Any, Literal

from installer.core.gcloud import gcloud_json

WORKSTATION_LABEL_KEYS: dict[str, tuple[str, Any]] = {
    "com.google.cloud.workstations.port": ("port", 80),
    "com.google.cloud.workstations.machine_type": ("machine_type", "e2-standard-4"),
    "com.google.cloud.workstations.idle_timeout": ("idle_timeout", 21600),
    "com.google.cloud.workstations.running_timeout": ("running_timeout", 43200),
    "com.google.cloud.workstations.disk_size": ("disk_size", 100),
}

_GOOGLE_REPO = "us-central1-docker.pkg.dev/cloud-workstations-images/predefined"

GOOGLE_STANDARD_IMAGES: list[dict[str, str]] = [
    {
        "name": "Code OSS (VS Code)",
        "uri": f"{_GOOGLE_REPO}/code-oss:latest",
        "description": "Browser-based IDE",
    },
    {
        "name": "Base Editor",
        "uri": f"{_GOOGLE_REPO}/base-editor:latest",
        "description": "Minimal with terminal",
    },
    {
        "name": "Base",
        "uri": f"{_GOOGLE_REPO}/base:latest",
        "description": "No IDE, SSH only",
    },
    {
        "name": "Code OSS + CUDA",
        "uri": f"{_GOOGLE_REPO}/code-oss-cuda:latest",
        "description": "GPU/ML workloads",
    },
    {
        "name": "IntelliJ IDEA Ultimate",
        "uri": f"{_GOOGLE_REPO}/intellij-ultimate:latest",
        "description": "IntelliJ IDEA Ultimate",
    },
    {
        "name": "PyCharm Professional",
        "uri": f"{_GOOGLE_REPO}/pycharm:latest",
        "description": "PyCharm Professional",
    },
    {
        "name": "GoLand",
        "uri": f"{_GOOGLE_REPO}/goland:latest",
        "description": "GoLand",
    },
    {
        "name": "CLion",
        "uri": f"{_GOOGLE_REPO}/clion:latest",
        "description": "CLion",
    },
    {
        "name": "WebStorm",
        "uri": f"{_GOOGLE_REPO}/webstorm:latest",
        "description": "WebStorm",
    },
    {
        "name": "PhpStorm",
        "uri": f"{_GOOGLE_REPO}/phpstorm:latest",
        "description": "PhpStorm",
    },
    {
        "name": "Rider",
        "uri": f"{_GOOGLE_REPO}/rider:latest",
        "description": "Rider",
    },
    {
        "name": "RubyMine",
        "uri": f"{_GOOGLE_REPO}/rubymine:latest",
        "description": "RubyMine",
    },
]


@dataclass
class ImageDefaults:
    """Workstation configuration defaults extracted from Docker image metadata."""

    machine_type: str = "e2-standard-4"
    machine_type_source: Literal["image_label", "platform_default"] = "platform_default"
    idle_timeout: int = 21600
    idle_timeout_source: Literal["image_label", "platform_default"] = "platform_default"
    running_timeout: int = 43200
    running_timeout_source: Literal["image_label", "platform_default"] = "platform_default"
    disk_size: int = 100
    disk_size_source: Literal["image_label", "platform_default"] = "platform_default"
    port: int = 80
    port_source: Literal["image_label", "platform_default"] = "platform_default"


async def extract_image_defaults(image_uri: str) -> ImageDefaults:
    """Extract configuration defaults from Docker image labels or fallback to platform defaults.

    Args:
        image_uri: Fully qualified image URI.

    Returns:
        ImageDefaults: The resolved configurations with source attribution.
    """
    defaults = ImageDefaults()

    # Predefined Google images do not have workstation custom labels
    if "us-central1-docker.pkg.dev/cloud-workstations-images/predefined" in image_uri:
        return defaults

    describe_uri = image_uri
    if ":" not in describe_uri and "@" not in describe_uri:
        describe_uri = f"{describe_uri}:latest"

    try:
        data = await gcloud_json(
            "artifacts",
            "docker",
            "images",
            "describe",
            describe_uri,
            "--format=json(image_summary.labels)",
        )
    except Exception:
        return defaults

    labels: dict[str, Any] = {}
    if isinstance(data, dict):
        labels = data.get("image_summary", {}).get("labels", {}) or data.get("labels", {})

    if not isinstance(labels, dict):
        return defaults

    # Port
    if "com.google.cloud.workstations.port" in labels:
        try:
            defaults.port = int(labels["com.google.cloud.workstations.port"])
            defaults.port_source = "image_label"
        except (ValueError, TypeError):
            pass

    # Machine type
    if "com.google.cloud.workstations.machine_type" in labels:
        val = str(labels["com.google.cloud.workstations.machine_type"]).strip()
        if val:
            defaults.machine_type = val
            defaults.machine_type_source = "image_label"

    # Idle timeout
    if "com.google.cloud.workstations.idle_timeout" in labels:
        try:
            defaults.idle_timeout = int(labels["com.google.cloud.workstations.idle_timeout"])
            defaults.idle_timeout_source = "image_label"
        except (ValueError, TypeError):
            pass

    # Running timeout
    if "com.google.cloud.workstations.running_timeout" in labels:
        try:
            defaults.running_timeout = int(labels["com.google.cloud.workstations.running_timeout"])
            defaults.running_timeout_source = "image_label"
        except (ValueError, TypeError):
            pass

    # Disk size
    if "com.google.cloud.workstations.disk_size" in labels:
        try:
            defaults.disk_size = int(labels["com.google.cloud.workstations.disk_size"])
            defaults.disk_size_source = "image_label"
        except (ValueError, TypeError):
            pass

    return defaults


async def discover_custom_images(
    project_id: str,
    region: str,
    registry: str = "workstation-images",
) -> list[dict[str, str]]:
    """Discover custom workstation images in the project Artifact Registry repository.

    Returns:
        list[dict[str, str]]: List of dicts with 'name', 'uri', 'description'.
    """
    repo_path = f"{region}-docker.pkg.dev/{project_id}/{registry}"
    try:
        data = await gcloud_json(
            "artifacts",
            "docker",
            "images",
            "list",
            repo_path,
            "--format=json",
            project=project_id,
        )
    except Exception:
        return []

    images: list[dict[str, str]] = []
    if isinstance(data, list):
        for item in data:
            if not isinstance(item, dict):
                continue
            package = item.get("package") or item.get("IMAGE") or item.get("name")
            if not package:
                continue

            # Derive friendly name
            clean_pkg = str(package).rstrip("/")
            friendly_name = clean_pkg.split("/")[-1]
            uri = f"{clean_pkg}:latest" if ":" not in clean_pkg else clean_pkg

            images.append({
                "name": friendly_name,
                "uri": uri,
                "description": f"Custom: {friendly_name}",
            })

    return images
