#!/bin/bash
set -e

show_help() {
    echo "Usage: $0 [OPTIONS]"
    echo ""
    echo "Destroys the User Foundation phase infrastructure."
    echo ""
    echo "Options:"
    echo "  -h, --help           Show this help message"
    echo "  --auto-approve       Skip interactive approval"
    echo "  --dry-run            Validate without mutating (plan instead of apply, skip destructive commands)"
    echo "  --project <ID>       GCP Project ID"
    echo ""
    echo "Examples:"
    echo "  # Interactive mode"
    echo "  $0"
    echo ""
    echo "  # Headless execution"
    echo "  $0 --project my-project --auto-approve"
    echo ""
}

AUTO_APPROVE=""
DRY_RUN=false
OPT_PROJECT=""
while [[ "$#" -gt 0 ]]; do
    case $1 in
        -h|--help) show_help; exit 0 ;;
        --auto-approve) AUTO_APPROVE="-auto-approve" ;;
        --dry-run) DRY_RUN=true ;;
        --project) OPT_PROJECT="$2"; shift ;;
        --delete-state) ;;
        *) echo "Unknown parameter passed: $1"; show_help; exit 1 ;;
    esac
    shift
done

# Prerequisite checks
command -v terraform >/dev/null 2>&1 || { echo >&2 "Error: Terraform is required but not installed. Please install Terraform first."; exit 1; }
command -v gcloud >/dev/null 2>&1 || { echo >&2 "Error: gcloud CLI is required but not installed. Please install the Google Cloud SDK."; exit 1; }

echo "=== User Foundation Uninstallation ==="

cd "$(dirname "$0")/../terraform/user-foundation"

if [ ! -d ".terraform" ]; then
    # Attempt to re-sync from GCS (e.g. fresh clone after Cloud Shell wipe)
    if [ -n "$OPT_PROJECT" ]; then
        project_id="$OPT_PROJECT"
    elif [ -f "terraform.tfvars" ]; then
        project_id=$(grep '^project_id' terraform.tfvars | cut -d '"' -f 2 | tr -d ' ')
    else
        def_project_id="${DEVSHELL_PROJECT_ID:-${GOOGLE_CLOUD_PROJECT:-}}"
        if [ -z "$def_project_id" ]; then
            def_project_id=$(gcloud config get-value project 2>/dev/null | grep -v '(unset)' || echo "")
        fi
        if [ -n "$AUTO_APPROVE" ] && [ -n "$def_project_id" ]; then
            project_id="$def_project_id"
        else
            read -p "Enter GCP Project ID [${def_project_id}]: " project_id
            project_id=${project_id:-$def_project_id}
        fi
    fi
    state_bucket="${project_id}-foundation-tfstate"
    if gcloud storage buckets describe "gs://${state_bucket}" >/dev/null 2>&1; then
        echo "📦 State found in gs://${state_bucket} but local .terraform/ is missing."
        if [ -n "$AUTO_APPROVE" ]; then
            resync="Y"
        else
            read -p "Re-sync state from GCS? [Y/n]: " resync
        fi
        if [[ "${resync:-Y}" =~ ^[Yy]$ ]]; then
            echo "Re-initializing Terraform..."

# ADC fallback: use gcloud access token if Application Default Credentials not available
if [ -z "${GOOGLE_OAUTH_ACCESS_TOKEN:-}" ]; then
    adc_file="${CLOUDSDK_CONFIG:-$HOME/.config/gcloud}/application_default_credentials.json"
    if [ ! -f "$adc_file" ]; then
        echo "⚠️  ADC not found — using gcloud access token for Terraform auth."
        export GOOGLE_OAUTH_ACCESS_TOKEN
        GOOGLE_OAUTH_ACCESS_TOKEN=$(gcloud auth print-access-token 2>/dev/null)
    fi
fi

            terraform init -backend-config="bucket=${state_bucket}"
        else
            echo "Cannot destroy without state. Exiting."
            exit 1
        fi
    else
        echo "Error: No local state and no remote state bucket found. Nothing to destroy."
        exit 1
    fi
else
    if [ -n "$OPT_PROJECT" ]; then
        project_id="$OPT_PROJECT"
        state_bucket="${project_id}-foundation-tfstate"
        echo "Initializing Terraform against remote state bucket gs://${state_bucket}..."
        terraform init -backend-config="bucket=${state_bucket}"
    elif [ -f "terraform.tfvars" ]; then
        project_id=$(grep '^project_id' terraform.tfvars | cut -d '"' -f 2 | tr -d ' ')
        state_bucket="${project_id}-foundation-tfstate"
        echo "Initializing Terraform against remote state bucket gs://${state_bucket}..."
        terraform init -backend-config="bucket=${state_bucket}"
    else
        echo "Initializing Terraform (Local fallback)..."
        terraform init
    fi
fi

echo "Destroying User Foundation Infrastructure..."
if [ "$DRY_RUN" = true ]; then
    echo "[DRY-RUN] terraform plan -destroy (instead of destroy):"
    terraform plan -destroy -input=false
else
    terraform destroy $AUTO_APPROVE
fi
