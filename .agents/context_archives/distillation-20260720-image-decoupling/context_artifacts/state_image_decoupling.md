# State: Image Decoupling Refactor

## Branch State
*   **Active Branch:** `pr-antigravity-workstation/image-decoupling`
*   **Base:** Based off `fork/admin-bootstrap-refactor/wo2-helper-scripts` to inherit the latest successful admin bootstrap changes.

## Documentation State
*   **Detailed Architecture:** Fully drafted in `docs/multiple-workstations.md`. Contains the three-script lifecycle, the Docker label extraction mechanism, and the multi-workstation state isolation strategy.
*   **Principal Architect Tracking:** Tracked in `.agents/skills/principal-architect-workspace/pr-antigravity-workstation-image-decoupling/PROJECT.md`.

## Execution Plan (Pending)
We are about to start Phase 1 of the implementation plan (Structural Reorganization).
1.  **Work Order 1:** Shift `google_artifact_registry_repository` from user-workspace to a new `user-foundations` module.
2.  **Work Order 2:** Gut all CI/CD logic (Cloud Build triggers, connections, GitHub vars) from the remaining `workstation-core` module.
3.  **Work Order 3:** Rewrite the scripting layer (`user-install.sh` and `user-create-workstation.sh`) to implement the Docker label discovery and isolated terraform directories.
