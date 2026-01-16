#!/bin/sh
# Install extensions during startup

runuser user -- /opt/code-oss/bin/codeoss-cloudworkstations \
    --install-extension hashicorp.terraform \
    --install-extension vscode-icons-team.vscode-icons \
    --install-extension redhat.vscode-yaml \
    --install-extension esbenp.prettier-vscode \
    --install-extension ms-python.python \
    --install-extension Google.gemini-cli-vscode-ide-companion \
    --install-extension golang.Go \
    --install-extension GitLab.gitlab-workflow \
    --install-extension dracula-theme.theme-dracula &
