# Graveyard: Downloaded Binary Blockage under Santa Lockdown

## Failed Attempt
Downloading unapproved/unsigned third-party binaries (e.g., fetching `terraform` darwin_arm64 zip via `curl` to `~/.local/bin/terraform`) fails on Google corporate macOS environments.

## Root Cause
Santa security daemon operates in `Lockdown` mode with `Transitive Allowlisting` and strict signing ID rules. Unapproved downloaded CLI binaries are killed immediately upon execution with SIGKILL (exit code 1 or silent death).

## Solution / Workaround
Do not attempt to bypass Santa or run curl-installed binaries. Use Python 3.13 with `python-hcl2` in a virtual environment (`/tmp/tf_venv`) to perform local AST parsing and syntax validation of Terraform `.tf` files.
