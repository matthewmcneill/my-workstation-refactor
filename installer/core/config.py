"""Configuration detection, tfvars serialization and persistence helpers."""

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from typing import Any


def find_repo_root(start_path: Path | None = None) -> Path:
    """Find the root directory of the repository starting from start_path."""
    curr = (start_path or Path(__file__).resolve().parent).resolve()
    for parent in [curr] + list(curr.parents):
        if (parent / ".git").exists() or (parent / "terraform").exists():
            return parent
    return curr


class PhaseConfig:
    """Manages reading and writing Terraform configuration and environmental detection."""

    def __init__(self, repo_root: Path | None = None) -> None:
        self.repo_root = repo_root.resolve() if repo_root else find_repo_root()

    def read_tfvars(self, path: Path | str) -> dict[str, Any]:
        """Parse a terraform.tfvars file into a Python dictionary.

        Handles strings, booleans, integers, floats, and basic lists.
        Ignores comments (# and //) and empty lines.

        Returns:
            dict[str, Any]: Parsed key-value pairs, or empty dict if file does not exist.
        """
        p = Path(path)
        if not p.is_file():
            return {}

        result: dict[str, Any] = {}
        try:
            content = p.read_text(encoding="utf-8")
        except Exception:
            return {}

        line_regex = re.compile(r"^\s*([a-zA-Z0-9_-]+)\s*=\s*(.+?)\s*$")

        for raw_line in content.splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or line.startswith("//"):
                continue

            match = line_regex.match(line)
            if not match:
                continue

            key = match.group(1)
            val_str = match.group(2).strip()

            # Remove inline comments if present (e.g. value # comment)
            if " #" in val_str:
                val_str = val_str.split(" #", 1)[0].strip()
            elif " //" in val_str:
                val_str = val_str.split(" //", 1)[0].strip()

            result[key] = self._parse_hcl_value(val_str)

        return result

    def _parse_hcl_value(self, val_str: str) -> Any:
        """Parse an individual HCL value literal."""
        # Quoted string
        if (val_str.startswith('"') and val_str.endswith('"')) or (
            val_str.startswith("'") and val_str.endswith("'")
        ):
            # Unescape and strip enclosing quotes
            raw = val_str[1:-1]
            return (
                raw.replace(r'\"', '"')
                .replace(r"\n", "\n")
                .replace(r"\t", "\t")
            )

        # Booleans
        if val_str.lower() == "true":
            return True
        if val_str.lower() == "false":
            return False

        # Numbers
        try:
            if "." in val_str:
                return float(val_str)
            return int(val_str)
        except ValueError:
            pass

        # JSON / List syntax
        if val_str.startswith("[") and val_str.endswith("]"):
            try:
                return json.loads(val_str)
            except Exception:
                pass

        # Fallback raw string
        return val_str

    def write_tfvars(self, path: Path | str, values: dict[str, Any]) -> str:
        """Write a dictionary to a terraform.tfvars file in standard HCL format.

        Creates parent directories if necessary.

        Returns:
            str: The generated HCL file content.
        """
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)

        lines: list[str] = []
        for key, value in values.items():
            hcl_val = self._format_hcl_value(value)
            lines.append(f'{key} = {hcl_val}')

        content = "\n".join(lines) + ("\n" if lines else "")
        p.write_text(content, encoding="utf-8")
        return content

    def _format_hcl_value(self, val: Any) -> str:
        """Format a Python value as an HCL literal."""
        if isinstance(val, bool):
            return "true" if val else "false"
        if isinstance(val, (int, float)):
            return str(val)
        if isinstance(val, (list, tuple)):
            items = ", ".join(self._format_hcl_value(item) for item in val)
            return f"[{items}]"
        if isinstance(val, dict):
            # Format map
            inner = ", ".join(
                f'"{k}" = {self._format_hcl_value(v)}' for k, v in val.items()
            )
            return f"{{{inner}}}"

        # String formatting with escaped quotes
        escaped = str(val).replace("\\", "\\\\").replace('"', '\\"')
        return f'"{escaped}"'

    def detect_project(self) -> str | None:
        """Detect GCP Project ID from environment variables or gcloud config.

        Checks:
          1. DEVSHELL_PROJECT_ID
          2. GOOGLE_CLOUD_PROJECT
          3. gcloud config get-value project
        """
        for env_var in ("DEVSHELL_PROJECT_ID", "GOOGLE_CLOUD_PROJECT"):
            val = os.environ.get(env_var, "").strip()
            if val:
                return val

        if shutil.which("gcloud"):
            try:
                out = subprocess.check_output(
                    ["gcloud", "config", "get-value", "project"],
                    stderr=subprocess.DEVNULL,
                    text=True,
                    timeout=5,
                ).strip()
                if out and "(unset)" not in out and "ERROR" not in out:
                    return out
            except Exception:
                pass

        return None

    def detect_region(self) -> str:
        """Detect default GCP Region from foundation tfvars, gcloud config, or default.

        Default fallback is 'europe-west2'.
        """
        # Check user-foundation tfvars first if present
        foundation_tfvars = (
            self.repo_root / "terraform" / "user-foundation" / "terraform.tfvars"
        )
        if foundation_tfvars.is_file():
            parsed = self.read_tfvars(foundation_tfvars)
            if "region" in parsed and parsed["region"]:
                return str(parsed["region"])

        # Check compute/region config
        if shutil.which("gcloud"):
            try:
                out = subprocess.check_output(
                    ["gcloud", "config", "get-value", "compute/region"],
                    stderr=subprocess.DEVNULL,
                    text=True,
                    timeout=5,
                ).strip()
                if out and "(unset)" not in out and "ERROR" not in out:
                    return out
            except Exception:
                pass

        return "europe-west2"

    def list_active_workstations(self) -> list[dict[str, Any]]:
        """Scan terraform/active-workstations/*/terraform.tfvars for all active workstations.

        Returns:
            list[dict[str, Any]]: List of parsed tfvars dictionaries with '_dir' and '_name'.
        """
        active_ws_dir = self.repo_root / "terraform" / "active-workstations"
        if not active_ws_dir.is_dir():
            return []

        workstations: list[dict[str, Any]] = []
        for tfvars_path in active_ws_dir.glob("*/terraform.tfvars"):
            parsed = self.read_tfvars(tfvars_path)
            parsed["_dir"] = str(tfvars_path.parent)
            parsed["_name"] = tfvars_path.parent.name
            workstations.append(parsed)

        return sorted(workstations, key=lambda w: str(w.get("workstation_name", w["_name"])))

    def read_admin_config(self) -> dict[str, Any] | None:
        """Read terraform/admin-bootstrap/terraform.tfvars if it exists.

        Returns:
            dict[str, Any] | None: Parsed tfvars dict or None if file doesn't exist.
        """
        admin_tfvars = (
            self.repo_root / "terraform" / "admin-bootstrap" / "terraform.tfvars"
        )
        if not admin_tfvars.is_file():
            return None
        return self.read_tfvars(admin_tfvars)
