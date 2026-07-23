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

validate_argolis_email() {
    local email="$1"
    if [[ ! "$email" =~ @gcp\.altostrat\.com$ ]] && [[ ! "$email" =~ @googlecloud\.corp-partner\.google\.com$ ]]; then
        echo "❌ Error: '$email' is not a valid Argolis identity."
        echo "   Allowed domains: @gcp.altostrat.com, @googlecloud.corp-partner.google.com"
        exit 1
    fi
}

echo "=== Admin Bootstrap Installation ==="

# Check dependencies
command -v terraform >/dev/null 2>&1 || { echo >&2 "Error: Terraform is required but not installed. Please install Terraform first."; exit 1; }
command -v gcloud >/dev/null 2>&1 || { echo >&2 "Error: gcloud CLI is required but not installed. Please install the Google Cloud SDK."; exit 1; }

# Detect current user and derive default project name
current_user=$(gcloud config get-value account 2>/dev/null | cut -d@ -f1)
full_user_email=$(gcloud config get-value account 2>/dev/null)
default_project="${current_user}-workstations"

cd "$(dirname "$0")/../terraform/admin-bootstrap"

if [ ! -f "terraform.tfvars" ]; then
    echo "No terraform.tfvars found. Let's create one..."
    read -rp "Enter target project ID [${default_project}]: " project_id
    project_id="${project_id:-$default_project}"
    
    read -rp "Enter Region (default: europe-west2): " region
    region=${region:-europe-west2}
    
    default_user="${full_user_email}"
    if [ -n "$default_user" ]; then
        read -rp "Enter Workstation User Email [${default_user}]: " workstation_user
        workstation_user="${workstation_user:-$default_user}"
    else
        read -rp "Enter Workstation User Email (e.g. user@gcp.altostrat.com): " workstation_user
    fi
    validate_argolis_email "$workstation_user"
    
    cat <<EOF > terraform.tfvars
project_id = "${project_id}"
region = "${region}"
workstation_user = "${workstation_user}"
EOF
    echo "Saved configuration to terraform.tfvars"
else
    echo "Using existing terraform.tfvars"
    existing_project=$(grep '^project_id' terraform.tfvars | cut -d '"' -f 2 | tr -d ' ')
    target_default="${existing_project:-$default_project}"
    read -rp "Enter target project ID [${target_default}]: " project_id
    project_id="${project_id:-$target_default}"
    
    if ! grep -q '^workstation_user' terraform.tfvars; then
        default_user="${full_user_email}"
        if [ -n "$default_user" ]; then
            read -rp "Enter Workstation User Email [${default_user}]: " workstation_user
            workstation_user="${workstation_user:-$default_user}"
        else
            read -rp "Enter Workstation User Email (e.g. user@gcp.altostrat.com): " workstation_user
        fi
        validate_argolis_email "$workstation_user"
        echo "workstation_user = \"${workstation_user}\"" >> terraform.tfvars
        echo "Appended workstation_user to terraform.tfvars"
    fi

    if grep -q '^project_id' terraform.tfvars; then
        sed -i.bak "s/^project_id = .*/project_id = \"${project_id}\"/" terraform.tfvars && rm -f terraform.tfvars.bak
    else
        echo "project_id = \"${project_id}\"" >> terraform.tfvars
    fi
fi

if ! gcloud projects describe "$project_id" &>/dev/null; then
    read -rp "Project '$project_id' does not exist. Create it? [y/N]: " create_project
    if [[ "$create_project" =~ ^[Yy]$ ]]; then
        gcloud projects create "$project_id"
        # Link billing account if needed
    else
        echo "❌ Project does not exist. Exiting."
        exit 1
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
echo "1. Go to GitHub -> Settings -> Developer Settings -> Personal access tokens -> Fine-grained tokens"
echo "2. Generate a fine-grained Personal Access Token (NOT a classic token)."
echo "3. Set expiration to maximum 30 days."
echo "4. Set required permissions: Contents: Read-only and Metadata: Read-only on the specific repository."
echo "5. Run the following command, replacing <YOUR_PAT> with the generated token:"
echo "   printf \"<YOUR_PAT>\" | gcloud secrets versions add github-pat-secret --data-file=- --project=\"${project_id}\""
echo ""
echo "⚠️ Argolis Policy: PATs must be fine-grained with max 30-day expiry. You will need to rotate this token before it expires."
