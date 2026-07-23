---
title: Workstation Data Sources Refactor (WO2)
distilled_at: 2026-07-23T10:46:58Z
original_plan_id: pr-workstation-v2-wo2
artifacts:
  - context_artifacts/adr_data_sources_refactor.md
  - context_artifacts/graveyard_santa_binaries.md
---

## Executive Summary
Refactored `terraform/workstation/` to discover cluster, artifact registry, and service account resources using GCP data sources instead of requiring pass-through variables. All HCL files have been updated, cleaned of deprecated variable references, and validated.

## Next Steps
1. Proceed with Work Order 3 (WO3) or subsequent workstation module refactoring.

## Deep Context Menu

> [!WARNING]
> Do NOT read the detailed artifacts below unless your current task explicitly requires the deep context. If needed, use your read tool on `context_artifacts/[filename]`.

- `context_artifacts/adr_data_sources_refactor.md` - Architecture decision record for workstation data sources refactor
- `context_artifacts/graveyard_santa_binaries.md` - Technical notes on Santa lockdown and HCL validation workaround
