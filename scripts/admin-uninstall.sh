#!/bin/bash
set -e

echo "=== Admin Bootstrap Uninstallation ==="

cd "$(dirname "$0")/../terraform/admin-bootstrap"

if [ ! -d ".terraform" ]; then
    echo "Error: Terraform has not been initialized. Nothing to destroy."
    exit 1
fi

echo "Destroying Admin Bootstrap Infrastructure..."
terraform destroy
