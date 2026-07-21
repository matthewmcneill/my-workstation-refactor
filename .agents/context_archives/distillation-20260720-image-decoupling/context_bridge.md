---
title: "Workstation Image Decoupling Architecture"
distilled_at: "2026-07-20T17:05:00Z"
original_plan_id: "pr-antigravity-workstation-image-decoupling"
artifacts:
  - context_artifacts/adr_image_decoupling.md
  - context_artifacts/state_image_decoupling.md
---

### Executive Summary
We have finalized the architectural design to decouple the Workstation image CI/CD lifecycle from the infrastructure provisioning lifecycle, moving to a decentralized "Image Factory" pattern with self-describing artifacts (Docker Labels).

### Next Steps
1. Resume the Principal Architect workflow by checking out `.agents/skills/principal-architect-workspace/pr-antigravity-workstation-image-decoupling/PROJECT.md`.
2. Formulate and execute Work Order 1 to extract the `google_artifact_registry_repository` from the user workspace terraform into the new `user-foundations` module.

### Deep Context Menu
> [!WARNING]
> Do NOT read the detailed artifacts below unless your current task explicitly requires the deep context. If needed, use your read tool on `context_artifacts/[filename]`.

- `context_artifacts/adr_image_decoupling.md` - Architecture decision for the Image Decoupling pivot and self-describing labels.
- `context_artifacts/state_image_decoupling.md` - Current branch state and execution plan.
