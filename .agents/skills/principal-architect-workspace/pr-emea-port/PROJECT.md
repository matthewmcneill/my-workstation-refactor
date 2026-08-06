# Project: emea-port — Port EMEA Apps Workstation Advantages

## Overview

Port all identified advantages from the [cloud-gtm/emea-apps-workstation](https://github.com/cloud-gtm/emea-apps-workstation) repository into `my-workstation-v2`, adapting each feature to fit our 4-phase persona-based architecture (which EMEA lacks). The EMEA repo was cloned to `/tmp/emea-apps-workstation` for reference.

**Source analysis:** See [comparison_analysis.md](file:///Users/mattmcneill/.gemini/antigravity/brain/a59eb6ab-93e8-4bc3-9651-bf8babaa5d85/comparison_analysis.md) for the full gap analysis.

**Base branch:** `main`

## Scope

18 features identified in the gap analysis. Decomposed into 6 sequential Work Orders that respect dependency ordering (base image changes must land before layered images can build).

## Status Log

- **2026-08-06:** Project created. Decomposition pending user approval.
- **2026-08-06 11:23:** User approved 6-WO decomposition. All open questions resolved. Producing WORKORDERs.
- **2026-08-06 11:29:** User granted blanket approval for all workers. Spawning WO1.
- **2026-08-06 11:31:** WO1 complete (commit `e616da4`). Spawning WO2.
- **2026-08-06 11:34:** WO2 complete (commit `8607611`). Spawning WO3.
- **2026-08-06 11:35:** WO3 complete (commit `765cd32`). Spawning WO4.
- **2026-08-06 11:37:** WO4 complete (commit `dd99e84`). Spawning WO5.

---

## Work Order Ledger

### Phase A: CE Workstation DX Polish (base image)
- **[x] [wo1-dx-polish](wo1-dx-polish/WORKORDER.md):** ✅ Complete — commit `e616da4`

### Phase B: Layered Image Architecture
- **[x] [wo2-layered-images](wo2-layered-images/WORKORDER.md):** ✅ Complete — commit `8607611`

### Phase C: Batteries-Included Plugin
- **[x] [wo3-batteries-plugin](wo3-batteries-plugin/WORKORDER.md):** ✅ Complete — commit `765cd32`

### Phase D: Terraform — Max Running Timeout
- **[x] [wo4-running-timeout](wo4-running-timeout/WORKORDER.md):** ✅ Complete — commit `dd99e84`

### Phase E: Terraform — VPC Service Controls (Optional)
- **[ ] [wo5-vpc-sc](wo5-vpc-sc/WORKORDER.md):** Add an optional VPC Service Controls module to `terraform/user-foundation/` protecting `aiplatform.googleapis.com`. Gate behind `enable_vpc_sc` variable (default `false`). Add required variables (`access_policy_id`, `organization_id`, `project_number`, `perimeter_name`). Enable `accesscontextmanager.googleapis.com` API in admin-bootstrap `services.tf`.

### Phase F: Documentation
- **[ ] [wo6-documentation](wo6-documentation/WORKORDER.md):** Update `README.md` with new image variants (agy-workstation, claude-workstation), layered build instructions, VPC-SC setup guide, and running timeout configuration. Update `docs/architecture/workstation_scripts_architecture.md` and the image authoring guide to cover layered image patterns and the batteries-included plugin.

---

## Dependency Graph

```
wo1-dx-polish ─── (base image improvements)
       │
       ▼
wo2-layered-images ─── (depends on wo1: layered images build on ce-workstation)
       │
       ├──▶ wo3-batteries-plugin ─── (depends on wo2: plugin lives in agy-workstation image)
       │
       ▼
wo4-running-timeout ─── (independent of images, but logically follows)
       │
       ▼
wo5-vpc-sc ─── (independent of images, but logically follows)
       │
       ▼
wo6-documentation ─── (depends on all prior WOs being complete)
```

**Concurrency analysis:** WO3 and WO4 *could* run in parallel (different files) but WO3 depends on the directory structure created by WO2. WO4 and WO5 touch different Terraform modules and could run in parallel. Recommended: serialize all for safety given the branching model.
