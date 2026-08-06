# Antigravity Workstation — Custom Image

A GUI-first Cloud Workstation image that provides a full desktop experience via **XFCE4 + KasmVNC**, streamed to your browser on **port 80** for seamless Cloud Console integration.

## What's Included

### Desktop Environment
- **XFCE4** — lightweight Linux desktop environment
- **KasmVNC** (open-source) — high-performance browser-based desktop streaming with H.264/H.265/AV1 codecs, clipboard sync, and audio passthrough

### Antigravity Stack
| Tool | Description |
|------|-------------|
| **AGY CLI** (`agy`) | Terminal-first agentic coding interface |
| **Antigravity 2.0** | Standalone desktop app — the "main harness" for agent orchestration |
| **VS Code Desktop** | Full Electron VS Code (ready for the upcoming Antigravity VS Code extension) |

### Development Tools (CE Superset)
- **Infrastructure**: Terraform, Packer, Pulumi, Kustomize
- **Cloud CLIs**: gcloud, Azure CLI, AWS CLI
- **Source Control**: GitHub CLI (`gh`), GitLab CLI (`glab`)
- **Languages**: Node.js LTS, Python, Bun, uv
- **Monitoring**: k9s, btop, htop
- **Utilities**: jq, yq, direnv, stow, shellcheck, yamllint, envsubst
- **AI/ML**: Ollama, Firebase Tools
- **Browsers**: Google Chrome

## Quick Start

### Build the Image (no CI/CD)
```bash
./custom-images/antigravity-workstation/install.sh --skip-cicd
```

### Build with CI/CD automation
```bash
./custom-images/antigravity-workstation/install.sh
```

### Create a Workstation Using This Image
```bash
./scripts/user-create-workstation.sh
# Select "antigravity-workstation" from the image menu
```

## Architecture

```
Cloud Console Browser Frame (port 80)
        ↓
KasmVNC HTML5 Client → XFCE4 Desktop
    ├── Antigravity 2.0 (agent orchestration)
    ├── VS Code (desktop Electron app)
    ├── Chrome
    ├── Terminal (agy CLI, terraform, etc.)
    └── Thunar File Manager
```

## Docker LABELs

| Label | Value | Description |
|-------|-------|-------------|
| `com.google.cloud.workstations.port` | `80` | Served via KasmVNC web client |
| `com.google.cloud.workstations.machine_type` | `e2-standard-4` | 4 vCPU, 16 GB RAM |
| `com.google.cloud.workstations.idle_timeout` | `21600` | 6 hours |
| `com.google.cloud.workstations.disk_size` | `100` | 100 GB persistent disk |

## Relationship to CE Workstation

This image is a **strict superset** of the [CE Workstation](../ce-workstation/README.md). It includes all CE tooling plus:
- XFCE4 desktop environment
- KasmVNC desktop streaming
- Antigravity 2.0 standalone app
- VS Code (full Electron desktop app)
- Google Chrome
