---
name: emea-port-wo1
description: Handoff instructions for Work Order 1 — CE Workstation DX Polish
complexity: standard
---

# WO1: CE Workstation DX Polish

You are an expert senior software engineer and execution-focused worker agent. You are NOT the Principal Architect. Do not make high-level architectural decisions, do not branch, and do not plan. Your task is strictly limited to executing the checklist below.

## Objective

Add developer experience features from the EMEA Apps Workstation repo to the `ce-workstation` base image: Zsh theming (Spaceship + plugins), VS Code defaults startup script, seeded shell history, Chrome browser, additional CLI tools, Excalidraw extension, and `code` command symlink.

## Parent Project

`emea-port` — porting advantages from `cloud-gtm/emea-apps-workstation`. Human approval recorded in `.agents/skills/principal-architect-workspace/pr-emea-port/PROJECT.md`.

## Strict Boundary Box

- **ONLY** modify files under `custom-images/ce-workstation/`
- Do NOT touch any Terraform files
- Do NOT touch any shell scripts under `scripts/`
- Do NOT create new image directories (that's WO2)
- Do NOT modify README.md or docs (that's WO6)

## Reference Material

The EMEA repo is cloned at `/tmp/emea-apps-workstation`. Key reference files:
- `/tmp/emea-apps-workstation/custom-workstation-image/Dockerfile` — their base Dockerfile
- `/tmp/emea-apps-workstation/custom-workstation-image/startup-scripts/300_vscode_defaults.sh`
- `/tmp/emea-apps-workstation/custom-workstation-image/startup-scripts/301_zsh_config.sh`
- `/tmp/emea-apps-workstation/custom-workstation-image/startup-scripts/304_fake_zsh_history.sh`

## Line-Item Instructions

### 1. Modify `custom-images/ce-workstation/image/Dockerfile`

- [x] **Add Zsh plugin installation block** after the existing apt-get section. Clone these repos into `/opt/workstation/zsh/`:
  ```dockerfile
  ENV ZSH=/opt/workstation/zsh
  RUN git clone https://github.com/zsh-users/zsh-autosuggestions /opt/workstation/zsh/plugins/zsh-autosuggestions \
    && git clone https://github.com/zdharma-zmirror/fast-syntax-highlighting.git /opt/workstation/zsh/plugins/fast-syntax-highlighting \
    && git clone https://github.com/zsh-users/zsh-completions.git /opt/workstation/zsh/plugins/zsh-completions \
    && git clone https://github.com/spaceship-prompt/spaceship-prompt.git /opt/workstation/zsh/themes/spaceship
  ```
  Place this AFTER the `apt-get install` block and BEFORE the `COPY --from=` lines.

- [x] **Add Google Chrome installation** in the Dockerfile. Add a dedicated RUN step:
  ```dockerfile
  RUN apt-get update && apt-get install -y fonts-liberation libgtk-3-0 libxkbcommon0 xdg-utils \
   && wget https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb \
   && dpkg -i google-chrome*.deb \
   && rm google-chrome-stable_current_amd64.deb
  ```

- [x] **Add missing CLI tools**: Add `helm`, `ffmpeg`, and `maven` to the existing `apt-get install -y` block (the one starting around line 45). These should be added alongside the existing packages like `btop`, `curl`, etc. Note: `helm` requires its apt repo — add the Helm GPG key and repo before the apt install, similar to how EMEA does it:
  ```dockerfile
  RUN curl -fsSL https://packages.buildkite.com/helm-linux/helm-debian/gpgkey | gpg --dearmor | tee /usr/share/keyrings/helm.gpg > /dev/null \
   && echo "deb [signed-by=/usr/share/keyrings/helm.gpg] https://packages.buildkite.com/helm-linux/helm-debian/any/ any main" | tee /etc/apt/sources.list.d/helm-stable-debian.list
  ```
  Then add `helm` to the apt-get install. `ffmpeg` and `maven` can go directly in the existing apt-get install list.

- [x] **Add `code` command symlink** at the end of the Dockerfile (before the final COPY line):
  ```dockerfile
  RUN ln -s /opt/code-oss/bin/remote-cli/code-oss-cloud-workstations /opt/code-oss/bin/remote-cli/code || true
  ```

### 2. Add Excalidraw Extension

- [x] **Modify `custom-images/ce-workstation/image/scripts/120-install-extensions.sh`**: Add `--install-extension pomdtr.excalidraw-editor` to the list of extensions being installed.

### 3. Create New Startup Scripts

All scripts go in `custom-images/ce-workstation/image/scripts/` (they are already COPY'd via the existing `COPY scripts/*.sh /etc/workstation-startup.d/` line in the Dockerfile).

- [x] **Create `300-vscode-defaults.sh`** — Pre-populate Code-OSS settings on first boot:
  ```bash
  #!/bin/bash
  CODEOSS_PATH="/home/user/.codeoss-cloudworkstations"
  SETTINGS_PATH="$CODEOSS_PATH/data/Machine"
  mkdir -p $SETTINGS_PATH
  cat << EOF > $SETTINGS_PATH/settings.json
  {
      "workbench.colorTheme": "Default Dark+",
      "chat.commandCenter.enabled": false,
      "terminal.integrated.defaultProfile.linux": "zsh"
  }
  EOF
  chown -R user:user /home/user
  ```

- [x] **Create `301-zsh-config.sh`** — Generate `.zshrc` on first boot (skip if already exists):
  ```bash
  #!/bin/bash
  if [ -f "/home/user/.zshrc" ]; then
      echo "ZSH already configured"
  else
      cat << 'EOF' > /home/user/.zshrc
  export ZSH=/opt/workstation/zsh
  export HISTFILE=$HOME/.zsh_history
  export HISTSIZE=10000
  export SAVEHIST=10000
  setopt HIST_IGNORE_ALL_DUPS
  setopt HIST_FIND_NO_DUPS
  setopt SHARE_HISTORY
  source /opt/workstation/zsh/themes/spaceship/spaceship.zsh-theme
  source $ZSH/plugins/fast-syntax-highlighting/fast-syntax-highlighting.plugin.zsh
  source $ZSH/plugins/zsh-autosuggestions/zsh-autosuggestions.zsh
  fpath=($ZSH/plugins/zsh-completions/src $fpath)
  EOF
  fi
  chown -R user:user /home/user
  ```

- [x] **Create `304-fake-zsh-history.sh`** — Seed shell history with useful commands:
  ```bash
  #!/bin/bash
  set -e
  TARGET_USER="user"
  HOME_DIR="/home/$TARGET_USER"
  echo ": $(date +%s):0;gcloud auth login --update-adc" >> $HOME_DIR/.zsh_history
  chown $TARGET_USER:$TARGET_USER $HOME_DIR/.zsh_history 2>/dev/null || true
  ```

## Verification

- [x] Confirm the Dockerfile parses correctly: `docker build --check -f custom-images/ce-workstation/image/Dockerfile custom-images/ce-workstation/image/` (or at minimum, visually verify the Dockerfile syntax is valid)
- [x] Run `shellcheck custom-images/ce-workstation/image/scripts/300-vscode-defaults.sh custom-images/ce-workstation/image/scripts/301-zsh-config.sh custom-images/ce-workstation/image/scripts/304-fake-zsh-history.sh` and fix any warnings
- [x] Verify `120-install-extensions.sh` still has the trailing `&` for background execution
- [x] **STOP and ask the user if they are happy before distilling**

## Status Update

- **Status**: Completed & Approved
- **Commit**: `e616da4` (`feat(ce-workstation): add DX polish — Zsh theming, Chrome, VS Code defaults, shell history, extensions`)
- **Distillery Artifacts**: Packaged into `.agents/skills/principal-architect-workspace/pr-emea-port/wo1-dx-polish/` (`context_bridge.md`, `sessions.md`, `context_artifacts/adr_ce_workstation_dx_polish.md`, `context_artifacts/graveyard_wo1_dx_polish.md`).

