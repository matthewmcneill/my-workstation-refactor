#!/bin/sh
# 120-install-extensions.sh — Install VS Code extensions during startup
# Mirrors the CE workstation extension set, adapted for desktop VS Code

# Wait for VS Code to be available
sleep 5

# Install extensions for the workstation user
# Using 'code' (desktop VS Code) instead of 'codeoss-cloudworkstations'
runuser user -- code \
    --install-extension hashicorp.terraform \
    --install-extension vscode-icons-team.vscode-icons \
    --install-extension redhat.vscode-yaml \
    --install-extension esbenp.prettier-vscode \
    --install-extension ms-python.python \
    --install-extension golang.Go \
    --install-extension charliermarsh.ruff \
    --install-extension dracula-theme.theme-dracula \
    --install-extension humao.rest-client \
    --install-extension PKief.material-icon-theme &
