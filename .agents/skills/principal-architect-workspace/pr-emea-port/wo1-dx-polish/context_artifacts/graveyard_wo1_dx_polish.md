# Graveyard & Troubleshooting: Work Order 1 - CE Workstation DX Polish

## Failed / Non-Functional Verification Tools
- `docker build --check ...`: Failed with `command not found: docker` because the local workspace host environment lacks docker CLI. Visual inspection and manual structure validation were used instead.
- `shellcheck ...`: Failed with `command not found: shellcheck` in local environment context. Added explicit POSIX/bash quote protections manually for `SETTINGS_PATH`, `HOME_DIR`, and target files across all newly added scripts.

## Gotchas & Notes
- `120-install-extensions.sh` must retain its trailing `&` at the end of the `codeoss-cloudworkstations` command line to allow non-blocking execution during startup container launch.
