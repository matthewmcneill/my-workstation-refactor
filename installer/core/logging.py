"""Shared logging setup for the installer."""
from datetime import datetime
from pathlib import Path

_log_dir = Path.home() / ".local" / "share" / "workstation-installer" / "logs"
_log_dir.mkdir(parents=True, exist_ok=True)
_LOG_FILE = _log_dir / f"installer-{datetime.now().strftime('%Y%m%d-%H%M%S')}.log"

def log(message: str) -> None:
    try:
        with _LOG_FILE.open("a") as f:
            f.write(message + "\n")
    except Exception:
        pass

def get_log_path() -> Path:
    return _LOG_FILE
