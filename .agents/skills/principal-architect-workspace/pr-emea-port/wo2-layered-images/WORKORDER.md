---
name: emea-port-wo2
description: Handoff instructions for Work Order 2 — Layered Image Architecture
complexity: architect
---

# WO2: Layered Image Architecture

You are an expert senior software engineer and execution-focused worker agent. You are NOT the Principal Architect. Do not make high-level architectural decisions, do not branch, and do not plan. Your task is strictly limited to executing the checklist below.

## Objective

Create two new layered container images (`agy-workstation` and `claude-workstation`) that extend `ce-workstation` as a base image using Docker's `ARG BASE_IMAGE` pattern. Each image gets its own directory structure with Dockerfile, Cloud Build config, startup scripts, and install script.

## Parent Project

`emea-port` — porting advantages from `cloud-gtm/emea-apps-workstation`. Human approval recorded in `.agents/skills/principal-architect-workspace/pr-emea-port/PROJECT.md`.

## Strict Boundary Box

- **ONLY** create/modify files under `custom-images/agy-workstation/` and `custom-images/claude-workstation/`
- Do NOT modify `custom-images/ce-workstation/` (that was WO1)
- Do NOT touch Terraform files
- Do NOT touch scripts under `scripts/`
- Do NOT modify README.md or docs (that's WO6)

## Reference Material

The EMEA repo is cloned at `/tmp/emea-apps-workstation`. Key reference files:
- `/tmp/emea-apps-workstation/platform-demo/agy-image/Dockerfile`
- `/tmp/emea-apps-workstation/platform-demo/agy-image/cloudbuild.yaml`
- `/tmp/emea-apps-workstation/platform-demo/agy-image/startup-scripts/302_init_agy.sh`
- `/tmp/emea-apps-workstation/platform-demo/agy-image/startup-scripts/303_fix_zsh_config.sh`
- `/tmp/emea-apps-workstation/platform-demo/agy-image/startup-scripts/304_fake_zsh_history.sh`
- `/tmp/emea-apps-workstation/platform-demo/claude-image/Dockerfile`
- `/tmp/emea-apps-workstation/platform-demo/claude-image/cloudbuild.yaml`
- `/tmp/emea-apps-workstation/platform-demo/claude-image/startup-scripts/303_zsh_offline_config.sh`
- `/tmp/emea-apps-workstation/platform-demo/claude-image/startup-scripts/304_fake_zsh_history.sh`

Also review the existing install.sh pattern at:
- `/Users/mattmcneill/Documents/my-workstation-v2/custom-images/ce-workstation/install.sh`

## Line-Item Instructions

### 1. Create `custom-images/agy-workstation/` Directory Structure

- [ ] **Create `image/Dockerfile`**:
  ```dockerfile
  # Layered Cloud Workstation image extending ce-workstation with Antigravity tools
  ARG BASE_IMAGE=us-central1-docker.pkg.dev/cloud-workstations-images/predefined/code-oss:latest
  FROM ${BASE_IMAGE}

  LABEL com.google.cloud.workstations.port="80"
  LABEL com.google.cloud.workstations.machine_type="e2-standard-4"
  LABEL com.google.cloud.workstations.idle_timeout="21600"
  LABEL com.google.cloud.workstations.disk_size="100"
  LABEL com.google.cloud.workstations.running_timeout="43200"

  # Copy pre-baked Antigravity plugins
  RUN mkdir -p /opt/gemini-config
  COPY plugins/ /opt/gemini-config/plugins/

  # Copy runtime startup scripts
  COPY startup-scripts/ /etc/workstation-startup.d/
  RUN chmod +x /etc/workstation-startup.d/*

  # Remove Gemini Code Assist extension (conflicts with AGY)
  RUN rm -rf /opt/code-oss/extensions/google.geminicodeassist
  ```

- [ ] **Create `image/cloudbuild.yaml`** following the EMEA pattern with `_BASE_IMAGE` substitution:
  ```yaml
  steps:
  - name: 'gcr.io/cloud-builders/docker'
    args: ['build', '-t', '$_IMAGE_URL', '--build-arg', 'BASE_IMAGE=$_BASE_IMAGE', '-f', '$_CONTEXT/Dockerfile', '$_CONTEXT']
  - name: 'gcr.io/cloud-builders/docker'
    args: ['push', '$_IMAGE_URL']
  options:
    dynamicSubstitutions: true
    logging: CLOUD_LOGGING_ONLY
  images:
    - '$_IMAGE_URL'
  substitutions:
    _IMAGE_URL: '${_REGION}-docker.pkg.dev/${PROJECT_ID}/${_REPO}/agy-workstation:latest'
    _BASE_IMAGE: '${_REGION}-docker.pkg.dev/${PROJECT_ID}/${_REPO}/ce-workstation:latest'
    _CONTEXT: '.'
    _REGION: 'europe-west2'
    _REPO: 'workstation-images'
  ```

- [ ] **Create `image/startup-scripts/302-init-agy.sh`** — Adapted from EMEA's `302_init_agy.sh`. Bootstraps `$HOME/.gemini` directory, copies bundled plugins from `/opt/gemini-config/plugins/`, creates default settings.json, and configures AGY CLI with project ID from GCE metadata:
  ```bash
  #!/bin/bash
  set -e
  TARGET_USER="user"
  HOME_DIR="/home/$TARGET_USER"
  GEMINI_DIR="$HOME_DIR/.gemini"
  PLUGINS_DIR="$GEMINI_DIR/config/plugins"
  mkdir -p "$PLUGINS_DIR"
  if [ -d "/opt/gemini-config/plugins" ]; then
      cp -rn /opt/gemini-config/plugins/* "$PLUGINS_DIR/" 2>/dev/null || true
  fi
  SETTINGS_FILE="$GEMINI_DIR/settings.json"
  if [ ! -f "$SETTINGS_FILE" ]; then
      cat << 'EOF' > "$SETTINGS_FILE"
  {
    "version": "1.0",
    "configured": true
  }
  EOF
  fi
  GCP_PROJECT=$(curl -s -H "Metadata-Flavor: Google" "http://metadata.google.internal/computeMetadata/v1/project/project-id" 2>/dev/null || true)
  if [ -z "$GCP_PROJECT" ]; then
      GCP_PROJECT="failed-to-set"
  fi
  CLI_DIR="$GEMINI_DIR/antigravity-cli"
  mkdir -p "$CLI_DIR"
  CLI_SETTINGS_FILE="$CLI_DIR/settings.json"
  if [ ! -f "$CLI_SETTINGS_FILE" ]; then
      cat << EOF > "$CLI_SETTINGS_FILE"
  {
    "editor": "code",
    "gcp": {
      "project": "${GCP_PROJECT}",
      "location": "global"
    }
  }
  EOF
  fi
  chown -R $TARGET_USER:$TARGET_USER "$GEMINI_DIR"
  chmod -R 755 "$GEMINI_DIR"
  echo "Initialized $GEMINI_DIR for user."
  ```

- [ ] **Create `image/startup-scripts/303-fix-zsh-config.sh`** — Tailored `.zshrc` for AGY (without Spaceship prompt overlay to avoid subshell issues):
  ```bash
  #!/bin/bash
  set -e
  TARGET_USER="user"
  HOME_DIR="/home/$TARGET_USER"
  ZSHRC_FILE="$HOME_DIR/.zshrc"
  cat << 'EOF' > "$ZSHRC_FILE"
  export ZSH=/opt/workstation/zsh
  export HISTFILE=$HOME/.zsh_history
  export HISTSIZE=10000
  export SAVEHIST=10000
  setopt HIST_IGNORE_ALL_DUPS
  setopt HIST_FIND_NO_DUPS
  setopt SHARE_HISTORY
  source $ZSH/plugins/fast-syntax-highlighting/fast-syntax-highlighting.plugin.zsh
  source $ZSH/plugins/zsh-autosuggestions/zsh-autosuggestions.zsh
  fpath=($ZSH/plugins/zsh-completions/src $fpath)
  EOF
  chown $TARGET_USER:$TARGET_USER "$ZSHRC_FILE" 2>/dev/null || true
  ```

- [ ] **Create `image/startup-scripts/304-fake-zsh-history.sh`** — Seed with AGY-specific commands:
  ```bash
  #!/bin/bash
  set -e
  TARGET_USER="user"
  HOME_DIR="/home/$TARGET_USER"
  echo ": $(date +%s):0;gcloud auth login --update-adc" >> $HOME_DIR/.zsh_history
  echo ": $(date +%s):0;gcloud auth application-default login" >> $HOME_DIR/.zsh_history
  echo ": $(date +%s):0;gh auth login" >> $HOME_DIR/.zsh_history
  chown $TARGET_USER:$TARGET_USER $HOME_DIR/.zsh_history 2>/dev/null || true
  ```

- [ ] **Create `image/plugins/.gitkeep`** — Placeholder for the plugins directory (WO3 will populate it).

- [ ] **Create `install.sh`** — Adapt from the existing `custom-images/ce-workstation/install.sh`. The script should:
  - Accept `--skip-cicd` flag (same as ce-workstation's install.sh)
  - Accept `--base-image <IMAGE_URL>` flag to specify the ce-workstation base image URL
  - Default the base image to `${REGION}-docker.pkg.dev/${PROJECT_ID}/${REPO}/ce-workstation:latest`
  - Use `gcloud builds submit` with `--substitutions _BASE_IMAGE=...,_IMAGE_URL=...`
  - Support both Cloud Build and local Docker build modes

- [ ] **Create `README.md`** — Brief instructions explaining this is a layered image extending ce-workstation, how to build it, and how the plugin/startup-script mechanism works.

### 2. Create `custom-images/claude-workstation/` Directory Structure

- [ ] **Create `image/Dockerfile`**:
  ```dockerfile
  # Layered Cloud Workstation image extending ce-workstation with Claude Code
  ARG BASE_IMAGE=us-central1-docker.pkg.dev/cloud-workstations-images/predefined/code-oss:latest
  FROM ${BASE_IMAGE}

  LABEL com.google.cloud.workstations.port="80"
  LABEL com.google.cloud.workstations.machine_type="e2-standard-4"
  LABEL com.google.cloud.workstations.idle_timeout="21600"
  LABEL com.google.cloud.workstations.disk_size="100"
  LABEL com.google.cloud.workstations.running_timeout="43200"

  # Install Claude Code globally via npm
  RUN npm install -g @anthropic-ai/claude-code

  # Copy runtime startup scripts
  COPY startup-scripts/ /etc/workstation-startup.d/
  RUN chmod +x /etc/workstation-startup.d/*

  # Remove Gemini Code Assist extension
  RUN rm -rf /opt/code-oss/extensions/google.geminicodeassist
  ```

- [ ] **Create `image/cloudbuild.yaml`** — Same pattern as agy-workstation but for `claude-workstation`:
  ```yaml
  substitutions:
    _IMAGE_URL: '${_REGION}-docker.pkg.dev/${PROJECT_ID}/${_REPO}/claude-workstation:latest'
    _BASE_IMAGE: '${_REGION}-docker.pkg.dev/${PROJECT_ID}/${_REPO}/ce-workstation:latest'
  ```

- [ ] **Create `image/startup-scripts/303-zsh-offline-config.sh`** — Claude-specific `.zshrc` (no Spaceship prompt):
  ```bash
  #!/bin/bash
  set -e
  TARGET_USER="user"
  HOME_DIR="/home/$TARGET_USER"
  ZSHRC_FILE="$HOME_DIR/.zshrc"
  cat << 'EOF' > "$ZSHRC_FILE"
  export ZSH=/opt/workstation/zsh
  export HISTFILE=$HOME/.zsh_history
  export HISTSIZE=10000
  export SAVEHIST=10000
  setopt HIST_IGNORE_ALL_DUPS
  setopt HIST_FIND_NO_DUPS
  setopt SHARE_HISTORY
  source $ZSH/plugins/fast-syntax-highlighting/fast-syntax-highlighting.plugin.zsh
  source $ZSH/plugins/zsh-autosuggestions/zsh-autosuggestions.zsh
  fpath=($ZSH/plugins/zsh-completions/src $fpath)
  EOF
  chown $TARGET_USER:$TARGET_USER "$ZSHRC_FILE" 2>/dev/null || true
  ```

- [ ] **Create `image/startup-scripts/304-fake-zsh-history.sh`** — Seed with Claude-specific commands:
  ```bash
  #!/bin/bash
  set -e
  TARGET_USER="user"
  HOME_DIR="/home/$TARGET_USER"
  echo ": $(date +%s):0;gcloud auth login --update-adc" >> $HOME_DIR/.zsh_history
  echo ": $(date +%s):0;claude" >> $HOME_DIR/.zsh_history
  chown $TARGET_USER:$TARGET_USER $HOME_DIR/.zsh_history 2>/dev/null || true
  ```

- [ ] **Create `install.sh`** — Same pattern as agy-workstation's install.sh but for `claude-workstation`.

- [ ] **Create `README.md`** — Brief instructions. Note that Claude Code is BYOL (Bring Your Own License) — users must supply their own Anthropic credentials.

## Verification

- [ ] Confirm both Dockerfiles parse correctly (valid syntax)
- [ ] Run `shellcheck` on all startup scripts
- [ ] Verify the install.sh scripts are executable and have correct `--base-image` flag handling
- [ ] Verify `.gitkeep` exists in `agy-workstation/image/plugins/`
- [x] **STOP and ask the user if they are happy before distilling**

## Status Update
- Work Order 2 (Layered Images) is fully executed. Code is committed and the session has been distilled.
