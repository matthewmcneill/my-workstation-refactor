# Graveyard: Work Order 3 - Multi-Workstation Pattern

## Failed Attempt 1: Grep/Regex for JSON parsing
**What was attempted:** Initially considered using `grep` or standard bash string substitution to parse the JSON output from `gcloud artifacts docker images describe --format="json"`.
**Why it failed (or was discarded):** Docker labels can contain arbitrarily complex JSON output which could break simple `grep` commands across multiple platforms (e.g. `grep -P` missing on macOS). 
**Resolution:** Replaced with a reliable one-line Python script that imports `json` and gracefully handles missing keys.

## Dead End: Single State File
**What was considered:** Managing all active workstations in a single `active-workstations` state file via `for_each` module block in Terraform.
**Why it was discarded:** Terraform state locks would cause contention if multiple users tried to create or destroy workstations at the exact same time. It also increases the blast radius if the single state file is corrupted.
**Resolution:** Proceeded with generating entirely isolated directory workspaces (with separate variables and remote backends) per workstation, explicitly ignoring them in `.gitignore`.
