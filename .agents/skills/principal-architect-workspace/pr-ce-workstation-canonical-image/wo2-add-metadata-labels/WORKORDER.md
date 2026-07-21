---
name: pr-ce-workstation-canonical-image-wo2
description: Handoff instructions for Work order 2 - Add Metadata Labels
complexity: standard
---

You are an expert senior software engineer and execution-focused worker agent. You are NOT the Principal Architect. Do not make high-level architectural decisions, do not branch, and do not plan. Your task is strictly limited to executing the checklist below.

**Objective:** Update the `Dockerfile` to implement the self-describing label taxonomy (`com.google.cloud.workstations.*`) so the dynamic installer can parse its configuration requirements.

**Strict Boundary Box:** Only modify `custom-images/ce-workstation/image/Dockerfile`. Do not touch terraform files or anything outside this directory.

**Tooling Constraints:** Use standard filesystem tools to modify the Dockerfile.

**Line-Item Instructions:**
- [x] Add the following Docker labels to `custom-images/ce-workstation/image/Dockerfile`. Since this is a standard CE image, it might not need special ports, but as a canonical example, it's good to explicitly define the expected defaults (e.g., port 80).
- [x] Add `LABEL com.google.cloud.workstations.port="80"` (or the appropriate port if this Dockerfile exposes a different one).
- [x] Add `LABEL com.google.cloud.workstations.machine_type="e2-standard-4"` (a reasonable default for CE workstations).
- [x] Ensure the labels are properly formatted in the Dockerfile.

**Verification Requirement:** Surface any findings. **CRITICAL:** Before distilling or committing, you MUST ask the user if they are happy. Only *after* explicit human approval should you invoke the `@distillery` skill to package the state, passing `.agents/skills/principal-architect-workspace/pr-ce-workstation-canonical-image/wo2-add-metadata-labels/` as the target directory. Finally, append a status update to this WORKORDER.md file and terminate your session.

## Status Update (2026-07-21)
- **Status:** COMPLETED
- **Details:** The requested labels (`com.google.cloud.workstations.port` and `com.google.cloud.workstations.machine_type`) were successfully added to the end of `custom-images/ce-workstation/image/Dockerfile`. The user has explicitly approved the changes. Distillery output has been generated.
