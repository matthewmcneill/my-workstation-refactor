#!/bin/bash
set -e

AUTO_APPROVE=""
if [[ "$1" == "--auto-approve" ]]; then
    AUTO_APPROVE="-auto-approve"
fi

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
    read -p "Enter Workstation User Email (e.g. user@gcp.altostrat.com): " workstation_user
    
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
    github_repository=""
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
            echo "To proceed, you must connect your GitHub fork to Google Cloud Build:"
            echo "1. Go to the Cloud Console -> Cloud Build -> Repositories (2nd Gen)."
            echo "2. Connect your GitHub host and link your specific fork."
            echo "3. Copy the Resource Name of the resulting connection."
            echo "   Format: projects/.../locations/.../connections/.../repositories/..."
            echo ""
            echo "Alternatively, you can list connections via CLI:"
            echo "  gcloud builds repositories list --connection=<your-connection> --region=<region>"
            echo "-------------------------"
            read -p "Enter GitHub Repository Connection Resource Name: " github_repository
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
github_repository = "${github_repository}"
EOF
    if [ "$enable_build_trigger" = "false" ]; then
        echo "workstation_image = \"${workstation_image}\"" >> terraform.tfvars
    fi
    echo "Saved configuration to terraform.tfvars"
else
    echo "Using existing terraform.tfvars"
    # Extract project_id from tfvars if it exists, to use in gcloud commands
    project_id=$(grep '^project_id' terraform.tfvars | cut -d '"' -f 2 | tr -d ' ')
fi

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
