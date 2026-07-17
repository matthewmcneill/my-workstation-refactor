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
    read -p "Enter your Workstation User Email (e.g. user@gcp.altostrat.com): " workstation_user
    
    echo ""
    echo "Please select your Workstation Base Image configuration:"
    echo "  1) Google Pre-defined: Code OSS (Default)"
    echo "  2) Google Pre-defined: IntelliJ IDEA"
    echo "  3) Google Pre-defined: PyCharm"
    echo "  4) Custom: Enable Cloud Build to build your own custom image"
    read -p "Selection [1-4] (default: 1): " image_selection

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
        4)
            enable_build_trigger="true"
            echo ""
            echo "To set up the Cloud Build trigger, you need the Resource Name of the Cloud Build Repository connection."
            echo "Format: projects/.../locations/.../connections/.../repositories/..."
            echo "You can find this in the Cloud Console under Cloud Build -> Repositories, or by running:"
            echo "  gcloud builds repositories list --connection=<your-connection> --region=<region>"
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
fi

echo "Initializing Terraform..."
terraform init

echo "Validating Terraform configuration..."
terraform validate

echo "Applying Terraform (User Workspace Phase)..."
terraform apply
