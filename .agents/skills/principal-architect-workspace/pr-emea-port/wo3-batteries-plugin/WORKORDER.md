---
name: emea-port-wo3
description: Handoff instructions for Work Order 3 — Batteries-Included Antigravity Plugin
complexity: mechanical
---

# WO3: Batteries-Included Antigravity Plugin

You are an expert senior software engineer and execution-focused worker agent. You are NOT the Principal Architect. Do not make high-level architectural decisions, do not branch, and do not plan. Your task is strictly limited to executing the checklist below.

## Objective

Create the `batteries-included` Antigravity plugin bundle inside the `agy-workstation` image. This plugin ships pre-baked MCP server configs, AI subagent definitions, coding rules, and development skills so that users get productive agent tooling on first boot.

## Parent Project

`emea-port` — porting advantages from `cloud-gtm/emea-apps-workstation`. Human approval recorded in `.agents/skills/principal-architect-workspace/pr-emea-port/PROJECT.md`.

## Strict Boundary Box

- **ONLY** create files under `custom-images/agy-workstation/image/plugins/batteries-included/`
- Do NOT modify any Dockerfiles
- Do NOT modify any startup scripts
- Do NOT touch Terraform files
- Do NOT modify README.md or docs

## Reference Material

The EMEA plugin bundle is at `/tmp/emea-apps-workstation/platform-demo/agy-image/plugins/batteries-included/`. Copy the structure and adapt the content.

## Line-Item Instructions

Create the following file tree under `custom-images/agy-workstation/image/plugins/batteries-included/`:

### 1. Plugin Manifest

- [ ] **Create `plugin.json`**:
  ```json
  {
    "name": "batteries-included"
  }
  ```

### 2. MCP Server Configuration

- [ ] **Create `mcp_config.json`** — Pre-configure Google Cloud observability and knowledge MCP servers:
  ```json
  {
    "mcpServers": {
      "google-cloud-logging": {
        "authProviderType": "google_credentials",
        "serverUrl": "https://logging.googleapis.com/mcp"
      },
      "google-cloud-monitoring": {
        "authProviderType": "google_credentials",
        "serverUrl": "https://monitoring.googleapis.com/mcp"
      },
      "google-developer-knowledge": {
        "authProviderType": "google_credentials",
        "serverUrl": "https://developerknowledge.googleapis.com/mcp"
      }
    }
  }
  ```

### 3. Subagent Definitions

- [ ] **Create `agents/code-reviewer/agent.md`** — Senior full-stack code reviewer subagent. Use the EMEA version at `/tmp/emea-apps-workstation/platform-demo/agy-image/plugins/batteries-included/agents/code-reviewer/agent.md` as the source. Copy it verbatim.

- [ ] **Create `agents/fullstack-architect/agent.md`** — Principal cloud-native architect subagent. Use the EMEA version at `/tmp/emea-apps-workstation/platform-demo/agy-image/plugins/batteries-included/agents/fullstack-architect/agent.md` as the source. Copy it verbatim.

### 4. Rule Definitions

- [ ] **Create `rules/git-conventions.md`** — Conventional Commits, branch naming, PR hygiene rules. Use the EMEA version at `/tmp/emea-apps-workstation/platform-demo/agy-image/plugins/batteries-included/rules/git-conventions.md` as the source. Copy it verbatim.

- [ ] **Create `rules/ui-design-system.md`** — UI consistency, design tokens, responsive layouts, a11y standards. Use the EMEA version at `/tmp/emea-apps-workstation/platform-demo/agy-image/plugins/batteries-included/rules/ui-design-system.md` as the source. Copy it verbatim.

### 5. Skill Definitions

- [ ] **Create `skills/rest-api-designer/SKILL.md`** — REST API design patterns, HTTP verbs, status codes, error schemas, pagination. Use the EMEA version at `/tmp/emea-apps-workstation/platform-demo/agy-image/plugins/batteries-included/skills/rest-api-designer/SKILL.md` as the source. Copy it verbatim.

- [ ] **Create `skills/web-accessibility/SKILL.md`** — WCAG 2.1 AA compliance checklist, semantic HTML, keyboard navigation, contrast. Use the EMEA version at `/tmp/emea-apps-workstation/platform-demo/agy-image/plugins/batteries-included/skills/web-accessibility/SKILL.md` as the source. Copy it verbatim.

## Verification

- [ ] Verify the directory tree matches:
  ```
  custom-images/agy-workstation/image/plugins/batteries-included/
  ├── plugin.json
  ├── mcp_config.json
  ├── agents/
  │   ├── code-reviewer/agent.md
  │   └── fullstack-architect/agent.md
  ├── rules/
  │   ├── git-conventions.md
  │   └── ui-design-system.md
  └── skills/
      ├── rest-api-designer/SKILL.md
      └── web-accessibility/SKILL.md
  ```
- [ ] Verify `plugin.json` is valid JSON
- [ ] Verify `mcp_config.json` is valid JSON
- [ ] Verify all `.md` files have valid YAML frontmatter where applicable (agent.md and SKILL.md files)
- [ ] Remove the `.gitkeep` from `custom-images/agy-workstation/image/plugins/` if it exists (it was a placeholder)
- [ ] **STOP and ask the user if they are happy before distilling**
## Status Update
- [x] Completed implementation of WO3.
- [x] Verified file structure and JSON validity.
- [x] Committed changes.
- [x] Distilled session context to .agents/skills/principal-architect-workspace/pr-emea-port/wo3-batteries-plugin/.
