#!/bin/bash
# gcloud-foundation-cleanup.sh — Fallback cleanup of User Foundation resources via gcloud.
# Used when terraform state is empty/orphaned but GCP resources still exist.
#
# This script deletes User Foundation resources in reverse dependency order:
#   1. Workstation Cluster (depends on subnet)
#   2. Cloud NAT (depends on router)
#   3. Cloud Router (depends on VPC)
#   4. Subnet (depends on VPC)
#   5. VPC
#   6. Artifact Registry repository
#
# Usage: source this file then call: _gcloud_foundation_cleanup <project_id> <region>
# Or run directly: ./gcloud-foundation-cleanup.sh <project_id> [region]

_gcloud_foundation_cleanup() {
    local project_id="${1:?project_id required}"
    local region="${2:-europe-west2}"
    local cluster_name="${3:-my-workstation-cluster}"
    local registry_name="${4:-workstation-images}"
    local had_errors=false

    echo ""
    echo "🔧 gcloud fallback: cleaning up orphaned User Foundation resources..."
    echo "   Project: ${project_id}"
    echo "   Region:  ${region}"
    echo ""

    # 1. Delete workstation cluster (takes ~5 minutes)
    if gcloud workstations clusters describe "$cluster_name" \
        --project="$project_id" --location="$region" &>/dev/null; then
        echo "  → Deleting workstation cluster '${cluster_name}' (this may take several minutes)..."
        if ! gcloud workstations clusters delete "$cluster_name" \
            --project="$project_id" --location="$region" --quiet 2>&1; then
            echo "  ⚠️  Failed to delete cluster (may still be deleting). Continuing..."
            had_errors=true
        fi
    else
        echo "  ✓ Workstation cluster '${cluster_name}' not found (already deleted)"
    fi

    # 2. Delete Cloud NAT
    if gcloud compute routers nats describe workstation-nat \
        --router=workstation-router --region="$region" \
        --project="$project_id" &>/dev/null; then
        echo "  → Deleting Cloud NAT 'workstation-nat'..."
        if ! gcloud compute routers nats delete workstation-nat \
            --router=workstation-router --region="$region" \
            --project="$project_id" --quiet 2>&1; then
            echo "  ⚠️  Failed to delete NAT. Continuing..."
            had_errors=true
        fi
    else
        echo "  ✓ Cloud NAT 'workstation-nat' not found (already deleted)"
    fi

    # 3. Delete Cloud Router
    if gcloud compute routers describe workstation-router \
        --region="$region" --project="$project_id" &>/dev/null; then
        echo "  → Deleting Cloud Router 'workstation-router'..."
        if ! gcloud compute routers delete workstation-router \
            --region="$region" --project="$project_id" --quiet 2>&1; then
            echo "  ⚠️  Failed to delete router. Continuing..."
            had_errors=true
        fi
    else
        echo "  ✓ Cloud Router 'workstation-router' not found (already deleted)"
    fi

    # 4. Delete Subnet
    if gcloud compute networks subnets describe workstation-subnet \
        --region="$region" --project="$project_id" &>/dev/null; then
        echo "  → Deleting subnet 'workstation-subnet'..."
        if ! gcloud compute networks subnets delete workstation-subnet \
            --region="$region" --project="$project_id" --quiet 2>&1; then
            echo "  ⚠️  Failed to delete subnet. Continuing..."
            had_errors=true
        fi
    else
        echo "  ✓ Subnet 'workstation-subnet' not found (already deleted)"
    fi

    # 5. Delete VPC
    if gcloud compute networks describe workstation-vpc \
        --project="$project_id" &>/dev/null; then
        echo "  → Deleting VPC 'workstation-vpc'..."
        if ! gcloud compute networks delete workstation-vpc \
            --project="$project_id" --quiet 2>&1; then
            echo "  ⚠️  Failed to delete VPC. Continuing..."
            had_errors=true
        fi
    else
        echo "  ✓ VPC 'workstation-vpc' not found (already deleted)"
    fi

    # 6. Delete Artifact Registry
    if gcloud artifacts repositories describe "$registry_name" \
        --location="$region" --project="$project_id" &>/dev/null; then
        echo "  → Deleting Artifact Registry '${registry_name}'..."
        if ! gcloud artifacts repositories delete "$registry_name" \
            --location="$region" --project="$project_id" --quiet 2>&1; then
            echo "  ⚠️  Failed to delete registry. Continuing..."
            had_errors=true
        fi
    else
        echo "  ✓ Artifact Registry '${registry_name}' not found (already deleted)"
    fi

    echo ""
    if [ "$had_errors" = true ]; then
        echo "⚠️  gcloud cleanup completed with some errors. Re-run to retry."
        return 1
    else
        echo "✅ gcloud cleanup complete — all orphaned resources removed."
        return 0
    fi
}

# Allow running directly: ./gcloud-foundation-cleanup.sh <project_id> [region]
if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    if [ -z "${1:-}" ]; then
        echo "Usage: $0 <project_id> [region] [cluster_name] [registry_name]"
        echo ""
        echo "Deletes orphaned User Foundation GCP resources via gcloud API calls."
        echo "Use when terraform state is empty but resources still exist."
        exit 1
    fi
    _gcloud_foundation_cleanup "$@"
fi
