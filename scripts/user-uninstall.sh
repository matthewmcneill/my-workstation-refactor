#!/bin/bash
set -e

echo "=== User Workspace Uninstallation ==="

cd "$(dirname "$0")/../terraform/user-workspace"

if [ ! -d ".terraform" ]; then
    echo "Error: Terraform has not been initialized. Nothing to destroy."
    exit 1
fi

echo "Destroying User Workspace Infrastructure..."
terraform destroy
