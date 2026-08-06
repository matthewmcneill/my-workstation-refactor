# ADR: Work Order 1 - CE Workstation DX Polish

## Context
Port developer experience polish items from EMEA Apps Workstation repository to `ce-workstation` image.

## Key Decisions
1. **Zsh Plugins & Theme Structure**: Cloned `zsh-autosuggestions`, `fast-syntax-highlighting`, `zsh-completions`, and `spaceship-prompt` into `/opt/workstation/zsh` so they can be sourced by user shell configurations cleanly.
2. **Google Chrome Installation**: Installed Google Chrome dependencies (`fonts-liberation`, `libgtk-3-0`, `libxkbcommon0`, `xdg-utils`) and the official Chrome `.deb` package directly in the image Dockerfile.
3. **CLI Tools Addition**: Added Helm via buildkite key/apt repository, and added `ffmpeg` and `maven` to system apt package list.
4. **Code Command Symlink**: Added `/opt/code-oss/bin/remote-cli/code` symlink to `code-oss-cloud-workstations` binary for CLI invocation.
5. **Startup Scripts**:
   - `300-vscode-defaults.sh`: Pre-configures Code-OSS Machine settings (`Default Dark+`, disabled chat command center, default `zsh` terminal).
   - `301-zsh-config.sh`: Generates default `.zshrc` importing theme, plugins, and history options if not present.
   - `304-fake-zsh-history.sh`: Pre-populates `.zsh_history` with initial helper command (`gcloud auth login --update-adc`).
