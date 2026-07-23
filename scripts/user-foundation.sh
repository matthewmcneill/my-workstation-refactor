#!/bin/bash
set -e

show_help() {
    echo "Usage: $0 [OPTIONS]"
    echo ""
    echo "Deploys the User Foundation phase (networking, cluster, CI/CD)."
    echo ""
    echo "Options:"
    echo "  -h, --help           Show this help message"
    echo "  --auto-approve       Skip interactive approval during terraform apply"
    echo "  --enable-ci          Enable CI triggers for custom images"
    echo ""
}

AUTO_APPROVE=""
ENABLE_CI="false"
while [[ "$#" -gt 0 ]]; do
    case $1 in
        -h|--help) show_help; exit 0 ;;
        --auto-approve) AUTO_APPROVE="-auto-approve" ;;
        --enable-ci) ENABLE_CI="true" ;;
        *) echo "Unknown parameter passed: $1"; show_help; exit 1 ;;
    esac
    shift
done

echo "=== User Foundation Installation ==="

# Check dependencies
command -v terraform >/dev/null 2>&1 || { echo >&2 "Error: Terraform is required."; exit 1; }
command -v gcloud >/dev/null 2>&1 || { echo >&2 "Error: gcloud is required."; exit 1; }

cd "$(dirname "$0")/../terraform/user-foundation"

# Auto-detect from admin-bootstrap if available
if [ -f "../admin-bootstrap/terraform.tfvars" ]; then
    def_project_id=$(grep '^project_id' ../admin-bootstrap/terraform.tfvars | cut -d '"' -f 2 | tr -d ' ' || echo "")
    def_region=$(grep '^region' ../admin-bootstrap/terraform.tfvars | cut -d '"' -f 2 | tr -d ' ' || echo "europe-west2")
else
    def_project_id=""
    def_region="europe-west2"
fi

if [ -f "terraform.tfvars" ]; then
    echo "Using existing terraform.tfvars"
else
    read -p "Enter GCP Project ID [${def_project_id}]: " project_id
    project_id=${project_id:-$def_project_id}
    read -p "Enter Region [${def_region}]: " region
    region=${region:-$def_region}

    github_app_installation_id="0"
    github_repository_url=""

    if [ "$ENABLE_CI" = "true" ]; then
        read -p "Enter GitHub App Installation ID: " github_app_installation_id
        read -p "Enter GitHub Repository URL (e.g. https://github.com/my-org/my-repo.git): " github_repository_url
    fi

    cat <<EOF > terraform.tfvars
project_id = "${project_id}"
region = "${region}"
enable_build_trigger = ${ENABLE_CI}
github_app_installation_id = ${github_app_installation_id}
github_repository_url = "${github_repository_url}"
EOF
    echo "Saved configuration to terraform.tfvars"
fi

project_id=$(grep '^project_id' terraform.tfvars | cut -d '"' -f 2 | tr -d ' ')
region=$(grep '^region' terraform.tfvars | cut -d '"' -f 2 | tr -d ' ' || echo "europe-west2")

echo "Setting active gcloud project to ${project_id}..."
gcloud config set project "${project_id}"

echo "Enabling GCP APIs required for User Foundation..."
gcloud services enable iam.googleapis.com artifactregistry.googleapis.com workstations.googleapis.com cloudbuild.googleapis.com cloudscheduler.googleapis.com storage.googleapis.com compute.googleapis.com --project="${project_id}"

foundation_state_bucket="${project_id}-foundation-tfstate"
echo "Checking if Terraform state bucket gs://${foundation_state_bucket} exists..."
if ! gcloud storage buckets describe "gs://${foundation_state_bucket}" >/dev/null 2>&1; then
    echo "Creating foundation state bucket gs://${foundation_state_bucket}..."
    gcloud storage buckets create "gs://${foundation_state_bucket}" --project="${project_id}" --location="${region}" --uniform-bucket-level-access
fi

echo "Initializing Terraform..."
terraform init -backend-config="bucket=${foundation_state_bucket}"

echo "Validating Terraform configuration..."
terraform validate

echo "Applying Terraform (User Foundation Phase)..."
terraform apply $AUTO_APPROVE
