"""Main entry point for workstation-installer."""

import sys
from pathlib import Path

# Ensure package can be imported if running directly from within installer directory
_current_dir = Path(__file__).resolve().parent
_parent_dir = _current_dir.parent
if str(_parent_dir) not in sys.path:
    sys.path.insert(0, str(_parent_dir))

try:
    from installer.app import WorkstationInstaller
except ImportError:
    from app import WorkstationInstaller


def main() -> None:
    app = WorkstationInstaller()
    app.run()


if __name__ == "__main__":
    main()
