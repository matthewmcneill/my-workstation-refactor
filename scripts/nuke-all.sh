#!/bin/bash
set -e

show_help() {
    echo "Usage: $0 [OPTIONS]"
    echo ""
    echo "Destroys all workstation infrastructure in reverse order:"
    echo "  1. All active workstations (in terraform/active-workstations/)"
    echo "  2. User Foundation infrastructure"
    echo "  3. Admin Bootstrap infrastructure (unless --skip-admin is set)"
    echo ""
    echo "Options:"
    echo "  -h, --help           Show this help message"
    echo "  -y, --auto-approve   Skip interactive confirmation prompts"
    echo "  --dry-run            Validate without mutating (plan instead of apply, skip destructive commands)"
    echo "  --project <ID>       GCP Project ID"
    echo "  --skip-admin         Skip Admin Bootstrap teardown (keep IAM, SAs, secrets intact)"
    echo "  --delete-state       Delete Terraform state buckets and local directories"
    echo ""
    echo "Examples:"
    echo "  # Interactive mode"
    echo "  $0"
    echo ""
    echo "  # Tear down user-space only (keep admin bootstrap)"
    echo "  $0 -y --skip-admin --project my-project-id"
    echo ""
    echo "  # Fully automated (keep state buckets)"
    echo "  $0 -y --project my-project-id"
    echo ""
    echo "  # Fully automated (delete state buckets)"
    echo "  $0 -y --delete-state --project my-project-id"
    echo ""
}

AUTO_APPROVE=""
SKIP_CONFIRM=false
DRY_RUN=false
OPT_PROJECT=""
OPT_DELETE_STATE=false
OPT_SKIP_ADMIN=false

while [[ "$#" -gt 0 ]]; do
    case $1 in
        -h|--help) show_help; exit 0 ;;
        -y|--auto-approve) AUTO_APPROVE="--auto-approve"; SKIP_CONFIRM=true ;;
        --dry-run) DRY_RUN=true ;;
        --project) OPT_PROJECT="$2"; shift ;;
        --skip-admin) OPT_SKIP_ADMIN=true ;;
        --delete-state) OPT_DELETE_STATE=true ;;
        *) echo "Unknown parameter passed: $1"; show_help; exit 1 ;;
    esac
    shift
done

# Prerequisite checks
command -v terraform >/dev/null 2>&1 || { echo >&2 "Error: Terraform is required but not installed. Please install Terraform first."; exit 1; }
command -v gcloud >/dev/null 2>&1 || { echo >&2 "Error: gcloud CLI is required but not installed. Please install the Google Cloud SDK."; exit 1; }

# Guard: --skip-admin + --delete-state is unsafe (would orphan admin state)
if [ "$OPT_SKIP_ADMIN" = true ] && [ "$OPT_DELETE_STATE" = true ]; then
    echo "⚠️  --delete-state ignored: cannot delete state buckets while admin bootstrap is still active."
    OPT_DELETE_STATE=false
fi

echo "=================================================="
echo "⚠️  WARNING: COMPLETE TEARDOWN (NUKE ALL)  ⚠️"
echo "=================================================="
echo "This will destroy:"
echo "  1. ALL active Cloud Workstations in terraform/active-workstations/"
echo "  2. The User Foundation (VPC, Subnet, Router, NAT, Cluster, Registry)"
if [ "$OPT_SKIP_ADMIN" = false ]; then
    echo "  3. The Admin Bootstrap (IAM roles, Service Accounts, PAT secrets)"
else
    echo "  3. Admin Bootstrap — SKIPPED (--skip-admin)"
fi
echo ""

if [ "$SKIP_CONFIRM" = false ]; then
    read -rp "Are you SURE you want to destroy everything? Type 'NUKE' to proceed: " confirm
    if [ "$confirm" != "NUKE" ]; then
        echo "Teardown aborted."
        exit 0
    fi
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Build flags for child scripts
FORWARD_ARGS=()
if [ -n "$AUTO_APPROVE" ]; then
    FORWARD_ARGS+=("$AUTO_APPROVE")
fi
if [ -n "$OPT_PROJECT" ]; then
    FORWARD_ARGS+=("--project" "$OPT_PROJECT")
fi
if [ "$OPT_DELETE_STATE" = true ]; then
    FORWARD_ARGS+=("--delete-state")
fi
if [ "$DRY_RUN" = true ]; then
    FORWARD_ARGS+=("--dry-run")
fi

# Phase 1: Destroy all active workstations
echo ""
echo "=== Step 1: Destroying Active Workstations ==="
ACTIVE_WS_DIR="${SCRIPT_DIR}/../terraform/active-workstations"
if [ -d "$ACTIVE_WS_DIR" ]; then
    for ws_path in "$ACTIVE_WS_DIR"/*/; do
        if [ -d "$ws_path" ]; then
            ws_name=$(basename "$ws_path")
            echo "Destroying workstation: ${ws_name}..."
            "${SCRIPT_DIR}/user-destroy-workstation.sh" "${FORWARD_ARGS[@]}" "${ws_name}" || echo "Warning: Failed to destroy ${ws_name} or already destroyed."
        fi
    done
else
    echo "No active workstations found."
fi

# Phase 2: Destroy User Foundation
echo ""
echo "=== Step 2: Destroying User Foundation ==="
if [ -f "${SCRIPT_DIR}/user-foundation-uninstall.sh" ]; then
    "${SCRIPT_DIR}/user-foundation-uninstall.sh" "${FORWARD_ARGS[@]}" || echo "Warning: User Foundation teardown encountered errors or was not initialized."
else
    echo "user-foundation-uninstall.sh not found, skipping."
fi

# Phase 3: Destroy Admin Bootstrap
echo ""
if [ "$OPT_SKIP_ADMIN" = true ]; then
    echo "=== Step 3: Skipping Admin Bootstrap (--skip-admin) ==="
else
    echo "=== Step 3: Destroying Admin Bootstrap ==="
    if [ -f "${SCRIPT_DIR}/admin-uninstall.sh" ]; then
        "${SCRIPT_DIR}/admin-uninstall.sh" "${FORWARD_ARGS[@]}" || echo "Warning: Admin Bootstrap teardown encountered errors or was not initialized."
    else
        echo "admin-uninstall.sh not found, skipping."
    fi
fi

echo ""
echo "=== Complete Teardown Finished ==="
