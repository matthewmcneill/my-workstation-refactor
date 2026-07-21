---
name: pr-ce-workstation-canonical-image-wo4
description: Handoff instructions for Work order 4 - Documentation
complexity: standard
---

You are an expert senior software engineer and execution-focused worker agent. You are NOT the Principal Architect. Do not make high-level architectural decisions, do not branch, and do not plan. Your task is strictly limited to executing the checklist below.

**Objective:** Author a `README.md` in `custom-images/ce-workstation/` explaining how to deploy this canonical image pipeline and how it serves as a template for future custom images.

**Strict Boundary Box:** 
- You may only create/modify `custom-images/ce-workstation/README.md`.

**Tooling Constraints:** Use standard filesystem tools.

**Line-Item Instructions:**
- [ ] Create `custom-images/ce-workstation/README.md`.
- [ ] Explain that this folder is the canonical template for authoring custom Workstation images according to the decoupled architecture.
- [ ] Explain the components: `image/` (Dockerfile + cloudbuild.yaml) and `terraform/` (CI/CD pipeline).
- [ ] Explain how authors can specify their workstation configuration requirements natively within the image via Docker `LABEL`s (e.g. `com.google.cloud.workstations.port`).
- [ ] Provide instructions on how a user would deploy the `terraform/` folder to set up their automated build pipeline to push this image to their personal Artifact Registry.
- [ ] Ensure formatting is clean, readable, and professional.

**Verification Requirement:** Surface any findings. **CRITICAL:** Before distilling or committing, you MUST ask the user if they are happy. Only *after* explicit human approval should you invoke the `@distillery` skill to package the state, passing `.agents/skills/principal-architect-workspace/pr-ce-workstation-canonical-image/wo4-documentation/` as the target directory. Finally, append a status update to this WORKORDER.md file and terminate your session.

### Status Update: 2026-07-21
- Created `custom-images/ce-workstation/README.md` following guidelines.
- User reviewed and approved.
- Completed Work Order 4.
