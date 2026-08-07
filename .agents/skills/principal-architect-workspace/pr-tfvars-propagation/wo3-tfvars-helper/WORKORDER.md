---
name: tfvars-propagation-wo3
description: Handoff instructions for Work Order 3 — tfvars helper utility
complexity: standard
---

# Role Definition

You are an expert senior software engineer and execution-focused worker agent. You are NOT the Principal Architect. Do not make high-level architectural decisions, do not branch, and do not plan. Your task is strictly limited to executing the checklist below.

# Objective

Create a shared `tfvars_read()` / `tfvars_has()` helper library and refactor ALL scripts to use it, consolidating ~23 scattered `grep/cut` patterns into one place. Additionally, further simplify `user-foundation-install.sh` to skip writing `terraform.tfvars` entirely when `terraform.auto.tfvars` provides everything and no CLI overrides are given — eliminating the 2 remaining `sed -i.bak` patterns.

# Strict Boundary Box

- ✅ You MAY create `scripts/lib/tfvars.sh`
- ✅ You MAY modify any script in `scripts/`
- ❌ Do NOT modify any Terraform files (`.tf`, `.tpl`)
- ❌ Do NOT modify documentation
- ❌ Do NOT modify `.gitignore`

# Line-Item Instructions

- [ ] **1. Create helper library** `scripts/lib/tfvars.sh`:
  ```bash
  #!/bin/bash
  # Consolidated tfvars reader — single place to fix parsing logic.
  # Source this: source "$(dirname "$0")/lib/tfvars.sh"

  # Read a value from a .tfvars file.
  # Usage: tfvars_read <key> <file>
  # Returns: unquoted value, or empty string if key/file not found.
  tfvars_read() {
      local key="$1" file="$2"
      [ -f "$file" ] || { echo ""; return; }
      local line
      line=$(grep "^${key}[[:space:]]*=" "$file" 2>/dev/null | head -1) || { echo ""; return; }
      if echo "$line" | grep -q '"'; then
          echo "$line" | cut -d '"' -f 2
      else
          echo "$line" | cut -d '=' -f 2 | tr -d ' '
      fi
  }

  # Check if a key exists in a .tfvars file.
  # Usage: tfvars_has <key> <file>
  # Returns: 0 (true) if found, 1 (false) if not.
  tfvars_has() {
      local key="$1" file="$2"
      [ -f "$file" ] && grep -q "^${key}[[:space:]]*=" "$file" 2>/dev/null
  }
  ```
  Make the file executable: `chmod +x scripts/lib/tfvars.sh`

- [ ] **2. Refactor `scripts/user-foundation-install.sh`**:
  - Add `source "$(dirname "$0")/lib/tfvars.sh"` near the top (after `terraform-prereq.sh` is sourced).
  - Replace ALL `grep '^key' file | cut -d '"' -f 2 | tr -d ' '` with `tfvars_read "key" "file"`.
  - **Eliminate the terraform.tfvars creation when auto-tfvars has everything:**
    - If `terraform.auto.tfvars` exists AND no `--project`/`--region` CLI flags, the script should NOT create or modify `terraform.tfvars`. All needed values are in auto-tfvars already.
    - If CLI flags ARE provided, write a minimal `terraform.tfvars` with only the overridden values (terraform.tfvars takes precedence over .auto.tfvars).
    - This eliminates both `sed -i.bak` patterns.
  - For the gcloud commands that need `project_id` and `region` (API enablement, state bucket), read them from `terraform.auto.tfvars` directly using `tfvars_read` instead of writing them to `terraform.tfvars` and then re-reading.
  - The overall flow should be:
    ```
    1. Determine project_id: CLI flag > auto-tfvars > gcloud config > prompt
    2. Determine region: CLI flag > auto-tfvars > "europe-west2" > prompt
    3. If auto-tfvars exists AND no CLI overrides → no terraform.tfvars needed
    4. If CLI overrides → write minimal terraform.tfvars with overrides only
    5. If no auto-tfvars → write terraform.tfvars with project_id + region (as today)
    6. Use determined project_id/region for gcloud commands
    7. terraform init/validate/apply
    ```

- [ ] **3. Refactor `scripts/admin-install.sh`**:
  - Add `source "$(dirname "$0")/lib/tfvars.sh"` near the top.
  - Replace all `grep '^key' terraform.tfvars | cut -d '"' -f 2 | tr -d ' '` with `tfvars_read "key" "terraform.tfvars"`.
  - Replace all `grep -q '^key' terraform.tfvars` with `tfvars_has "key" "terraform.tfvars"`.
  - **Keep the `sed -i.bak` patterns** — admin-install.sh is the top of the chain and legitimately writes its own tfvars with user inputs.

- [ ] **4. Refactor `scripts/user-create-workstation.sh`**:
  - Add `source "$(dirname "$0")/lib/tfvars.sh"` near the top.
  - Replace `grep '^project_id' "$foundation_tfvars" | cut -d '"' -f 2 | tr -d ' '` with `tfvars_read "project_id" "$foundation_tfvars"`.
  - Replace `grep '^region' "$foundation_tfvars" | cut -d '"' -f 2 | tr -d ' '` with `tfvars_read "region" "$foundation_tfvars"`.
  - Replace `grep '^tf_sa' "../../admin-bootstrap/terraform.tfvars" | cut -d '"' -f 2 | tr -d ' '` with `tfvars_read "tf_sa" "../../admin-bootstrap/terraform.tfvars"` (cross-dir reads will be eliminated in WO4, but use the helper now).
  - Replace `grep '^tf_sa' "../../user-foundation/terraform.tfvars" | cut -d '"' -f 2 | tr -d ' '` with `tfvars_read "tf_sa" "../../user-foundation/terraform.tfvars"`.

- [ ] **5. Refactor `scripts/user-foundation-uninstall.sh`**:
  - Add `source "${SCRIPT_DIR}/lib/tfvars.sh"` near the top (note this script uses `SCRIPT_DIR` variable).
  - Replace all `grep '^key' terraform.tfvars | cut -d '"' -f 2 | tr -d ' '` with `tfvars_read`.
  - Replace `grep -q '^region' terraform.tfvars` with `tfvars_has "region" "terraform.tfvars"`.

- [ ] **6. Refactor `scripts/admin-uninstall.sh`**:
  - Add `source "$(dirname "$0")/lib/tfvars.sh"` near the top.
  - Replace all grep/cut patterns with `tfvars_read`.

- [ ] **7. Refactor `scripts/user-destroy-workstation.sh`**:
  - Add `source "$(dirname "$0")/lib/tfvars.sh"` near the top.
  - Replace grep/cut pattern with `tfvars_read`.

- [ ] **8. Refactor `scripts/user-configure-github-cicd.sh`**:
  - Add `source "$(dirname "$0")/lib/tfvars.sh"` near the top.
  - Replace `grep '^region' "$foundation_tfvars" | cut -d '"' -f 2 | tr -d ' '` with `tfvars_read "region" "$foundation_tfvars"`.

- [ ] **9. Validate**:
  ```bash
  # Syntax check all scripts
  for f in scripts/*.sh scripts/lib/*.sh; do bash -n "$f" && echo "OK: $f" || echo "FAIL: $f"; done

  # Zero remaining inline grep/cut patterns for tfvars parsing
  grep -rn "grep.*tfvars.*cut\|cut.*grep.*tfvars" scripts/*.sh
  # Expected: 0 matches (all replaced by tfvars_read)

  # Helper is sourced by all scripts that parse tfvars
  grep -l 'tfvars_read\|tfvars_has' scripts/*.sh | while read f; do
      grep -q 'lib/tfvars.sh' "$f" && echo "OK: $f sources helper" || echo "FAIL: $f missing source"
  done
  ```

# Verification Requirement

After completing the checklist:
1. Run syntax checks on all scripts.
2. Verify zero remaining inline `grep/cut` tfvars patterns.
3. Verify `user-foundation-install.sh` no longer contains `sed -i.bak`.
4. **STOP and send a message back to the Principal Architect** reporting success/failure. Do not wrap up or distill until the PA explicitly approves.
