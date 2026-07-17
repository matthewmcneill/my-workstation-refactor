#!/bin/bash
set -e

echo "=== User Workspace Installation ==="

# Check dependencies
command -v terraform >/dev/null 2>&1 || { echo >&2 "Error: Terraform is required but not installed. Please install Terraform first."; exit 1; }
command -v gcloud >/dev/null 2>&1 || { echo >&2 "Error: gcloud CLI is required but not installed. Please install the Google Cloud SDK."; exit 1; }

cd "$(dirname "$0")/../terraform/user-workspace"

if [ ! -f "terraform.tfvars" ]; then
    echo "No terraform.tfvars found. Let's create one..."
    echo "You will need the output values from the Admin Bootstrap phase."
    
    read -p "Enter GCP Project ID: " project_id
    read -p "Enter Region (default: europe-west2): " region
    region=${region:-europe-west2}
    read -p "Enter Workstation Cluster ID: " workstation_cluster_id
    read -p "Enter Workstation Service Account Email: " workstation_sa_email
    read -p "Enter Workstation Image URL (e.g. europe-west2-docker.pkg.dev/...): " workstation_image
    read -p "Enter your Workstation User Email (e.g. user@gcp.altostrat.com): " workstation_user
    
    cat <<EOF > terraform.tfvars
project_id = "${project_id}"
region = "${region}"
workstation_cluster_id = "${workstation_cluster_id}"
workstation_sa_email = "${workstation_sa_email}"
workstation_user = "${workstation_user}"
workstation_image = "${workstation_image}"
EOF
    echo "Saved configuration to terraform.tfvars"
else
    echo "Using existing terraform.tfvars"
fi

echo "Initializing Terraform..."
terraform init

echo "Validating Terraform configuration..."
terraform validate

echo "Applying Terraform (User Workspace Phase)..."
terraform apply
