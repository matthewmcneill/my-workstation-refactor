---
title: Relocated Image Directory
distilled_at: 2026-07-21T09:53:50Z
original_plan_id: pr-ce-workstation-canonical-image-wo1
artifacts:
  - context_artifacts/adr_relocate_image.md
  - context_artifacts/state_image_folder.md
---

### Executive Summary
Relocated the root `image/` directory to its new canonical path at `custom-images/ce-workstation/image/`, moving the Dockerfile, cloudbuild.yaml, and scripts without altering Terraform configurations.

### Next Steps
- Implement the subsequent work orders in the `pr-ce-workstation-canonical-image` plan.

### Deep Context Menu
> [!WARNING]
> Do NOT read the detailed artifacts below unless your current task explicitly requires the deep context. If needed, use your read tool on `context_artifacts/[filename]`.

- `context_artifacts/adr_relocate_image.md` - Context and reason for moving the image directory.
- `context_artifacts/state_image_folder.md` - The current canonical path of the workstation image files.
