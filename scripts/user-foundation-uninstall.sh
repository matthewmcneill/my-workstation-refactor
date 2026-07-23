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
    echo "Error: Terraform has not been initialized. Nothing to destroy."
    exit 1
fi

if [ -f "terraform.tfvars" ]; then
    project_id=$(grep '^project_id' terraform.tfvars | cut -d '"' -f 2 | tr -d ' ')
    state_bucket="${project_id}-foundation-tfstate"
    echo "Initializing Terraform against remote state bucket gs://${state_bucket}..."
    terraform init -backend-config="bucket=${state_bucket}"
else
    echo "Initializing Terraform (Local fallback)..."
    terraform init
fi

echo "Destroying User Foundation Infrastructure..."
terraform destroy $AUTO_APPROVE
