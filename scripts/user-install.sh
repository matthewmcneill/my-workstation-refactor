#!/bin/bash
set -e

AUTO_APPROVE=""
if [[ "$1" == "--auto-approve" ]]; then
    AUTO_APPROVE="-auto-approve"
fi

echo "=== User Workspace Installation ==="

# Check dependencies
if ! command -v terraform >/dev/null 2>&1 || terraform --version 2>&1 | grep -q "install terraform"; then
    echo "Terraform is missing or using the Cloud Shell wrapper. Installing Terraform..."
    wget -qO - https://apt.releases.hashicorp.com/gpg | sudo gpg --dearmor -o /usr/share/keyrings/hashicorp-archive-keyring.gpg
    echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/hashicorp-archive-keyring.gpg] https://apt.releases.hashicorp.com $(grep -oP '(?<=UBUNTU_CODENAME=).*' /etc/os-release || lsb_release -cs) main" | sudo tee /etc/apt/sources.list.d/hashicorp.list > /dev/null
    sudo apt-get update && sudo apt-get install terraform -y
fi
command -v gcloud >/dev/null 2>&1 || { echo >&2 "Error: gcloud CLI is required but not installed. Please install the Google Cloud SDK."; exit 1; }

cd "$(dirname "$0")/../terraform/user-workspace"

CREATE_TFVARS="true"
if [ -f "terraform.tfvars" ]; then
    read -p "Existing terraform.tfvars found. Do you want to reuse it? [Y/n] (default: Y): " reuse_tfvars
    reuse_tfvars=${reuse_tfvars:-Y}
    if [[ "$reuse_tfvars" =~ ^[Yy]$ ]]; then
        CREATE_TFVARS="false"
        echo "Using existing terraform.tfvars"
    fi
fi

if [ "$CREATE_TFVARS" = "true" ]; then
    echo "Let's configure your workstation..."
    
    # Try to extract existing defaults if tfvars exists
    def_project_id=$(grep '^project_id' terraform.tfvars 2>/dev/null | cut -d '"' -f 2 | tr -d ' ' || echo "")
    def_region=$(grep '^region' terraform.tfvars 2>/dev/null | cut -d '"' -f 2 | tr -d ' ' || echo "europe-west2")
    def_cluster_id=$(grep '^workstation_cluster_id' terraform.tfvars 2>/dev/null | cut -d '"' -f 2 | tr -d ' ' || echo "")
    def_user=$(grep '^workstation_user' terraform.tfvars 2>/dev/null | cut -d '"' -f 2 | tr -d ' ' || echo "")
    
    read -p "Enter GCP Project ID [${def_project_id}]: " project_id
    project_id=${project_id:-$def_project_id}
    read -p "Enter Region [${def_region}]: " region
    region=${region:-$def_region}
    read -p "Enter Workstation Cluster ID [${def_cluster_id}]: " workstation_cluster_id
    workstation_cluster_id=${workstation_cluster_id:-$def_cluster_id}
    read -p "Enter Workstation User Email (e.g. user@gcp.altostrat.com) [${def_user}]: " workstation_user
    workstation_user=${workstation_user:-$def_user}
    
    echo ""
    echo "Please select your Workstation Base Image configuration:"
    
    # Static options
    echo "  1) Google Pre-defined: Code OSS (Vanilla Default)"
    echo "  2) Google Pre-defined: IntelliJ IDEA"
    echo "  3) Google Pre-defined: PyCharm"
    
    # Dynamic options
    declare -a DYNAMIC_IMAGES
    echo "  Fetching dynamic images from Artifact Registry (${region}, my-workstation-image)..."
    # Suppress errors if the repository doesn't exist yet
    while read -r pkg version; do
        if [ -n "$pkg" ]; then
            idx=$(( ${#DYNAMIC_IMAGES[@]} + 4 ))
            DYNAMIC_IMAGES+=("${pkg}:${version}")
            echo "  ${idx}) Custom: ${pkg}:${version}"
        fi
    done < <(gcloud artifacts docker images list "${region}-docker.pkg.dev/${project_id}/my-workstation-image" --format="value(package,version)" 2>/dev/null || true)

    read -p "Selection (default: 1): " image_selection
    image_selection=${image_selection:-1}

    if [[ "$image_selection" == "2" ]]; then
        workstation_image="europe-west2-docker.pkg.dev/cloud-workstations-images/predefined/intellij-ultimate:latest"
    elif [[ "$image_selection" == "3" ]]; then
        workstation_image="europe-west2-docker.pkg.dev/cloud-workstations-images/predefined/pycharm-professional:latest"
    elif [[ "$image_selection" -ge 4 ]] 2>/dev/null; then
        idx=$(( image_selection - 4 ))
        if [[ $idx -ge 0 ]] && [[ $idx -lt ${#DYNAMIC_IMAGES[@]} ]]; then
            workstation_image="${DYNAMIC_IMAGES[$idx]}"
        else
            echo "Invalid selection. Defaulting to Code OSS."
            workstation_image="europe-west2-docker.pkg.dev/cloud-workstations-images/predefined/code-oss:latest"
        fi
    else
        workstation_image="europe-west2-docker.pkg.dev/cloud-workstations-images/predefined/code-oss:latest"
    fi
    
    cat <<EOF > terraform.tfvars
project_id = "${project_id}"
region = "${region}"
workstation_cluster_id = "${workstation_cluster_id}"
workstation_user = "${workstation_user}"
workstation_image = "${workstation_image}"
EOF
    echo "Saved configuration to terraform.tfvars"
fi

# Extract project_id from tfvars to use in gcloud commands
project_id=$(grep '^project_id' terraform.tfvars | cut -d '"' -f 2 | tr -d ' ')

echo "Setting active gcloud project to ${project_id}..."
gcloud config set project "${project_id}"

echo "Enabling GCP APIs required for User Workspace Terraform..."
gcloud services enable iam.googleapis.com artifactregistry.googleapis.com workstations.googleapis.com cloudbuild.googleapis.com cloudscheduler.googleapis.com storage.googleapis.com --project="${project_id}"

state_bucket="${project_id}-tfstate"

echo "Initializing Terraform..."
terraform init -backend-config="bucket=${state_bucket}"

echo "Validating Terraform configuration..."
terraform validate

echo "Applying Terraform (User Workspace Phase)..."
terraform apply $AUTO_APPROVE
