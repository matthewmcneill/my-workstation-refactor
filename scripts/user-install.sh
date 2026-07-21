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
    echo "  1) Google Pre-defined: Code OSS (Vanilla Default)"
    echo "  2) Google Pre-defined: IntelliJ IDEA"
    echo "  3) Google Pre-defined: PyCharm"
    echo "  4) CE Image: Build the 'my-workstation' image from your GitHub fork"
    echo "  5) Antigravity Image: Pre-built Antigravity container (Centralized/Public)"
    echo "  6) Custom Image: Build from any other GitHub repository"
    read -p "Selection [1-6] (default: 1): " image_selection

    enable_build_trigger="false"
    github_app_installation_id="0"
    github_repository_url=""
    workstation_image="europe-west2-docker.pkg.dev/cloud-workstations-images/predefined/code-oss:latest"

    case "$image_selection" in
        2)
            workstation_image="europe-west2-docker.pkg.dev/cloud-workstations-images/predefined/intellij-ultimate:latest"
            ;;
        3)
            workstation_image="europe-west2-docker.pkg.dev/cloud-workstations-images/predefined/pycharm-professional:latest"
            ;;
        5)
            echo "Using the Centralized Antigravity Image."
            # Note: This requires the registry to be publicly readable (allUsers -> artifactregistry.reader)
            workstation_image="europe-west1-docker.pkg.dev/mattmcneill-collab-agy/workstation-images/antigravity-kasm:latest"
            ;;
        4|6)
            enable_build_trigger="true"
            echo ""
            echo "--- CLOUD BUILD SETUP ---"
            if [ "$image_selection" = "4" ]; then
                echo "You have chosen to build the CE Workstation image."
                echo "Please ensure you have forked the 'cloud-gtm/my-workstation' repository."
            else
                echo "You have chosen to build a custom workstation image."
                echo "Please ensure your custom repository contains an 'image/Dockerfile' and 'image/cloudbuild.yaml'."
            fi
            echo "To proceed, you must have the Google Cloud Build GitHub App installed in your GitHub account."
            echo "1. If you haven't already, go to your GitHub account settings -> Applications -> Installed GitHub Apps."
            echo "2. Check the URL for the Installation ID (e.g. https://github.com/settings/installations/1234567)"
            echo "3. Make sure the Admin has populated the 'github-pat-secret' in Google Secret Manager."
            echo "-------------------------"
            read -p "Enter GitHub App Installation ID: " github_app_installation_id
            github_app_installation_id=${github_app_installation_id##*/}
            read -p "Enter GitHub Repository URL (e.g. https://github.com/my-org/my-repo.git): " github_repository_url
            ;;
        *)
            # Default to option 1
            ;;
    esac
    
    cat <<EOF > terraform.tfvars
project_id = "${project_id}"
region = "${region}"
workstation_cluster_id = "${workstation_cluster_id}"
workstation_user = "${workstation_user}"
enable_build_trigger = ${enable_build_trigger}
github_app_installation_id = ${github_app_installation_id}
github_repository_url = "${github_repository_url}"
EOF
    if [ "$enable_build_trigger" = "false" ]; then
        echo "workstation_image = \"${workstation_image}\"" >> terraform.tfvars
    fi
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
