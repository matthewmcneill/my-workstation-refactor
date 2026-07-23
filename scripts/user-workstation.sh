#!/bin/bash
set -e

show_help() {
    echo "Usage: $0 [OPTIONS]"
    echo ""
    echo "Deploys the User Workstation phase (the workstation config and instance)."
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

echo "=== User Workstation Installation ==="

command -v terraform >/dev/null 2>&1 || { echo >&2 "Error: Terraform is required."; exit 1; }
command -v gcloud >/dev/null 2>&1 || { echo >&2 "Error: gcloud is required."; exit 1; }

# Fetch foundation outputs
echo "Fetching foundation outputs..."
cd "$(dirname "$0")/../terraform/user-foundation"
if [ ! -d ".terraform" ]; then
    echo "Error: User Foundation must be initialized and applied first."
    exit 1
fi
workstation_cluster_id=$(terraform output -raw workstation_cluster_id 2>/dev/null || echo "")

if [ -z "$workstation_cluster_id" ] || [[ "$workstation_cluster_id" == *"No outputs found"* ]]; then
    echo "Error: Failed to fetch workstation_cluster_id from foundation outputs. Did you run user-foundation-install.sh?"
    exit 1
fi

cd ../workstation

if [ -f "../admin-bootstrap/terraform.tfvars" ]; then
    def_project_id=$(grep '^project_id' ../admin-bootstrap/terraform.tfvars | cut -d '"' -f 2 | tr -d ' ' || echo "")
    def_region=$(grep '^region' ../admin-bootstrap/terraform.tfvars | cut -d '"' -f 2 | tr -d ' ' || echo "europe-west2")
    def_user=$(grep '^workstation_user' ../admin-bootstrap/terraform.tfvars | cut -d '"' -f 2 | tr -d ' ' || echo "")
else
    def_project_id=""
    def_region="europe-west2"
    def_user=""
fi

if [ -f "terraform.tfvars" ]; then
    echo "Using existing terraform.tfvars"
else
    read -p "Enter GCP Project ID [${def_project_id}]: " project_id
    project_id=${project_id:-$def_project_id}
    read -p "Enter Region [${def_region}]: " region
    region=${region:-$def_region}
    read -p "Enter Workstation User Email [${def_user}]: " workstation_user
    workstation_user=${workstation_user:-$def_user}
    validate_argolis_email "$workstation_user"

    echo ""
    echo "Please select your Workstation Base Image configuration:"
    echo "  1) Google Pre-defined: Code OSS (Vanilla Default)"
    echo "  2) Google Pre-defined: IntelliJ IDEA"
    echo "  3) Google Pre-defined: PyCharm"
    echo "  4) Antigravity Image: Pre-built Antigravity container (from Artifact Registry)"
    echo "  5) Custom Built Image (requires enable_build_trigger in foundation)"
    read -p "Selection [1-5] (default: 1): " image_selection

    workstation_image="europe-west2-docker.pkg.dev/cloud-workstations-images/predefined/code-oss:latest"
    enable_build_trigger="false"

    case "$image_selection" in
        2) workstation_image="europe-west2-docker.pkg.dev/cloud-workstations-images/predefined/intellij-ultimate:latest" ;;
        3) workstation_image="europe-west2-docker.pkg.dev/cloud-workstations-images/predefined/pycharm-professional:latest" ;;
        4) workstation_image="${region}-docker.pkg.dev/${project_id}/workstation-images/antigravity-kasm:latest" ;; # Select image from your Artifact Registry
        5) enable_build_trigger="true" ;;
        *) workstation_image="europe-west2-docker.pkg.dev/cloud-workstations-images/predefined/code-oss:latest" ;;
    esac

    cat <<EOF > terraform.tfvars
project_id = "${project_id}"
region = "${region}"
workstation_user = "${workstation_user}"
workstation_cluster_id = "${workstation_cluster_id}"
enable_build_trigger = ${enable_build_trigger}
EOF
    if [ "$enable_build_trigger" = "false" ]; then
        echo "workstation_image = \"${workstation_image}\"" >> terraform.tfvars
    fi
    echo "Saved configuration to terraform.tfvars"
fi

# Ensure cluster ID is always updated if it changed in foundation
if grep -q '^workstation_cluster_id' terraform.tfvars; then
    sed -i.bak -e "s|^workstation_cluster_id.*|workstation_cluster_id = \"${workstation_cluster_id}\"|g" terraform.tfvars
    rm -f terraform.tfvars.bak
else
    echo "workstation_cluster_id = \"${workstation_cluster_id}\"" >> terraform.tfvars
fi

project_id=$(grep '^project_id' terraform.tfvars | cut -d '"' -f 2 | tr -d ' ')
region=$(grep '^region' terraform.tfvars | cut -d '"' -f 2 | tr -d ' ' || echo "europe-west2")

echo "Setting active gcloud project to ${project_id}..."
gcloud config set project "${project_id}"

echo "Enabling GCP APIs required for Workstation..."
gcloud services enable workstations.googleapis.com --project="${project_id}"

workstation_state_bucket="${project_id}-workstation-tfstate"
echo "Checking if Terraform state bucket gs://${workstation_state_bucket} exists..."
if ! gcloud storage buckets describe "gs://${workstation_state_bucket}" >/dev/null 2>&1; then
    echo "Creating workstation state bucket gs://${workstation_state_bucket}..."
    gcloud storage buckets create "gs://${workstation_state_bucket}" --project="${project_id}" --location="${region}" --uniform-bucket-level-access
fi

echo "Initializing Terraform..."
terraform init -backend-config="bucket=${workstation_state_bucket}"

echo "Validating Terraform configuration..."
terraform validate

echo "Applying Terraform (User Workstation Phase)..."
terraform apply $AUTO_APPROVE
