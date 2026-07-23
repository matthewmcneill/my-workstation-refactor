#!/bin/bash
set -e

show_help() {
    echo "Usage: $0 [OPTIONS]"
    echo ""
    echo "Destroys the User Foundation phase infrastructure."
    echo ""
    echo "Options:"
    echo "  -h, --help           Show this help message"
    echo "  --auto-approve       Skip interactive approval"
    echo ""
}

AUTO_APPROVE=""
while [[ "$#" -gt 0 ]]; do
    case $1 in
        -h|--help) show_help; exit 0 ;;
        --auto-approve) AUTO_APPROVE="-auto-approve" ;;
        *) echo "Unknown parameter passed: $1"; show_help; exit 1 ;;
    esac
    shift
done

# Prerequisite checks
command -v terraform >/dev/null 2>&1 || { echo >&2 "Error: Terraform is required but not installed. Please install Terraform first."; exit 1; }
command -v gcloud >/dev/null 2>&1 || { echo >&2 "Error: gcloud CLI is required but not installed. Please install the Google Cloud SDK."; exit 1; }

echo "=== User Foundation Uninstallation ==="

cd "$(dirname "$0")/../terraform/user-foundation"

if [ ! -d ".terraform" ]; then
    # Attempt to re-sync from GCS (e.g. fresh clone after Cloud Shell wipe)
    if [ -f "terraform.tfvars" ]; then
        project_id=$(grep '^project_id' terraform.tfvars | cut -d '"' -f 2 | tr -d ' ')
    else
        def_project_id="${DEVSHELL_PROJECT_ID:-${GOOGLE_CLOUD_PROJECT:-}}"
        if [ -z "$def_project_id" ]; then
            def_project_id=$(gcloud config get-value project 2>/dev/null | grep -v '(unset)' || echo "")
        fi
        read -p "Enter GCP Project ID [${def_project_id}]: " project_id
        project_id=${project_id:-$def_project_id}
    fi
    state_bucket="${project_id}-foundation-tfstate"
    if gcloud storage buckets describe "gs://${state_bucket}" >/dev/null 2>&1; then
        echo "📦 State found in gs://${state_bucket} but local .terraform/ is missing."
        read -p "Re-sync state from GCS? [Y/n]: " resync
        if [[ "${resync:-Y}" =~ ^[Yy]$ ]]; then
            echo "Re-initializing Terraform..."
            terraform init -backend-config="bucket=${state_bucket}"
        else
            echo "Cannot destroy without state. Exiting."
            exit 1
        fi
    else
        echo "Error: No local state and no remote state bucket found. Nothing to destroy."
        exit 1
    fi
else
    if [ -f "terraform.tfvars" ]; then
        project_id=$(grep '^project_id' terraform.tfvars | cut -d '"' -f 2 | tr -d ' ')
        state_bucket="${project_id}-foundation-tfstate"
        echo "Initializing Terraform against remote state bucket gs://${state_bucket}..."
        terraform init -backend-config="bucket=${state_bucket}"
    else
        echo "Initializing Terraform (Local fallback)..."
        terraform init
    fi
fi

echo "Destroying User Foundation Infrastructure..."
terraform destroy $AUTO_APPROVE
