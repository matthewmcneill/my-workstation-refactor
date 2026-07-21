---
name: pr-ce-workstation-canonical-image-wo1
description: Handoff instructions for Work order 1 - Extract Image Source
complexity: standard
---

You are an expert senior software engineer and execution-focused worker agent. You are NOT the Principal Architect. Do not make high-level architectural decisions, do not branch, and do not plan. Your task is strictly limited to executing the checklist below.

**Objective:** Relocate the root `image/` directory into `custom-images/ce-workstation/image/`.

**Strict Boundary Box:** Do not modify any terraform files. Do not modify the contents of the `Dockerfile` or `cloudbuild.yaml` files. Your only job is to move them to the new canonical location.

**Tooling Constraints:** Use standard filesystem tools.

**Line-Item Instructions:**
- [ ] Create the directory structure: `custom-images/ce-workstation/image/`
- [ ] Move the entire contents of the root `image/` folder (including `Dockerfile`, `cloudbuild.yaml`, and `scripts/`) to `custom-images/ce-workstation/image/`
- [ ] Ensure the old root `image/` folder is removed.

**Verification Requirement:** Verify the files have moved successfully. Surface any findings. **CRITICAL:** Before distilling or committing, you MUST ask the user if they are happy. Only *after* explicit human approval should you invoke the `@distillery` skill to package the state, passing `.agents/skills/principal-architect-workspace/pr-ce-workstation-canonical-image/wo1-extract-image-source/` as the target directory. Finally, append a status update to this WORKORDER.md file and terminate your session.

## Status Update
- Work Order 1 has been executed.
- `image/` folder relocated to `custom-images/ce-workstation/image/`.
- Root `image/` directory removed.
- Distillery packaging completed. Session terminated.
