#!/bin/bash
set -e

AUTO_APPROVE=""
if [[ "$1" == "--auto-approve" ]]; then
    AUTO_APPROVE="-auto-approve"
fi

echo "=== Admin Bootstrap Uninstallation ==="

cd "$(dirname "$0")/../terraform/admin-bootstrap"

if [ ! -d ".terraform" ]; then
    echo "Error: Terraform has not been initialized. Nothing to destroy."
    exit 1
fi

if [ -f "terraform.tfvars" ]; then
    project_id=$(grep '^project_id' terraform.tfvars | cut -d '"' -f 2 | tr -d ' ')
    state_bucket="${project_id}-tfstate"
    echo "Initializing Terraform against remote state bucket gs://${state_bucket}..."
    terraform init -backend-config="bucket=${state_bucket}"
else
    echo "Initializing Terraform (Local fallback)..."
    terraform init
fi

echo "Destroying Admin Bootstrap Infrastructure..."
terraform destroy $AUTO_APPROVE
