#!/bin/bash
set -e

show_help() {
    echo "Usage: $0 [OPTIONS]"
    echo ""
    echo "Deploys the Admin Bootstrap phase (admin-level resources)."
    echo ""
    echo "Options:"
    echo "  -h, --help           Show this help message"
    echo "  --auto-approve       Skip interactive approval during terraform apply"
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

echo "=== Admin Bootstrap Installation ==="

# Check dependencies
command -v terraform >/dev/null 2>&1 || { echo >&2 "Error: Terraform is required but not installed. Please install Terraform first."; exit 1; }
command -v gcloud >/dev/null 2>&1 || { echo >&2 "Error: gcloud CLI is required but not installed. Please install the Google Cloud SDK."; exit 1; }

cd "$(dirname "$0")/../terraform/admin-bootstrap"

if [ ! -f "terraform.tfvars" ]; then
    echo "No terraform.tfvars found. Let's create one..."
    read -p "Enter GCP Project ID: " project_id
    read -p "Enter Region (default: europe-west2): " region
    region=${region:-europe-west2}
    read -p "Enter Workstation User Email (e.g. user@gcp.altostrat.com): " workstation_user
    
    cat <<EOF > terraform.tfvars
project_id = "${project_id}"
region = "${region}"
workstation_user = "${workstation_user}"
EOF
    echo "Saved configuration to terraform.tfvars"
else
    echo "Using existing terraform.tfvars"
    project_id=$(grep '^project_id' terraform.tfvars | cut -d '"' -f 2 | tr -d ' ')
    
    if ! grep -q '^workstation_user' terraform.tfvars; then
        read -p "Enter Workstation User Email (e.g. user@gcp.altostrat.com): " workstation_user
        echo "workstation_user = \"${workstation_user}\"" >> terraform.tfvars
        echo "Appended workstation_user to terraform.tfvars"
    fi
fi

echo "Setting active gcloud project to ${project_id}..."
gcloud config set project "${project_id}"

echo "Enabling core GCP APIs required for Terraform..."
gcloud services enable serviceusage.googleapis.com cloudresourcemanager.googleapis.com storage.googleapis.com secretmanager.googleapis.com cloudbuild.googleapis.com --project="${project_id}"

state_bucket="${project_id}-tfstate"
echo "Checking if Terraform state bucket gs://${state_bucket} exists..."
if ! gcloud storage buckets describe "gs://${state_bucket}" >/dev/null 2>&1; then
    echo "Creating Terraform state bucket gs://${state_bucket}..."
    gcloud storage buckets create "gs://${state_bucket}" --project="${project_id}" --location="${region}" --uniform-bucket-level-access
else
    echo "Terraform state bucket gs://${state_bucket} already exists."
fi

echo "Initializing Terraform..."
terraform init -backend-config="bucket=${state_bucket}"

echo "Validating Terraform configuration..."
terraform validate

echo "Applying Terraform (Admin Bootstrap Phase)..."
terraform apply $AUTO_APPROVE

echo "=== IMPORTANT NEXT STEP ==="
echo "To allow developers to build custom Workstation images, you must add your GitHub Personal Access Token to the newly created secret:"
echo "1. Go to GitHub -> Settings -> Developer Settings -> Personal access tokens -> Tokens (classic)"
echo "2. Generate a new token with the 'repo' and 'read:user' scopes."
echo "3. Run the following command, replacing <YOUR_PAT> with the generated token:"
echo "   printf \"<YOUR_PAT>\" | gcloud secrets versions add github-pat-secret --data-file=- --project=\"${project_id}\""
