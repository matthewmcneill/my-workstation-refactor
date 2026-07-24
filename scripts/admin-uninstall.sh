#!/bin/bash
set -e

show_help() {
    echo "Usage: $0 [OPTIONS]"
    echo ""
    echo "Destroys the Admin Bootstrap phase infrastructure."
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

# Check dependencies (terraform auto-install + gcloud check)
source "$(dirname "$0")/terraform-prereq.sh"

echo "=== Admin Bootstrap Uninstallation ==="

cd "$(dirname "$0")/../terraform/admin-bootstrap"

# ADC fallback: use gcloud access token if Application Default Credentials not available
if [ -z "${GOOGLE_OAUTH_ACCESS_TOKEN:-}" ]; then
    adc_file="${CLOUDSDK_CONFIG:-$HOME/.config/gcloud}/application_default_credentials.json"
    if [ ! -f "$adc_file" ]; then
        echo "⚠️  ADC not found — using gcloud access token for Terraform auth."
        export GOOGLE_OAUTH_ACCESS_TOKEN
        GOOGLE_OAUTH_ACCESS_TOKEN=$(gcloud auth print-access-token 2>/dev/null)
    fi
fi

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
    state_bucket="${project_id}-tfstate"
    if gcloud storage buckets describe "gs://${state_bucket}" >/dev/null 2>&1; then
        echo "📦 State found in gs://${state_bucket} but local .terraform/ is missing."
        if [ -n "$AUTO_APPROVE" ]; then
            resync="Y"
        else
            read -p "Re-sync state from GCS? [Y/n]: " resync
        fi
        if [[ "${resync:-Y}" =~ ^[Yy]$ ]]; then
            echo "Re-initializing Terraform..."
            terraform init -reconfigure -backend-config="bucket=${state_bucket}" || { echo >&2 "❌ terraform init failed"; exit 1; }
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
        state_bucket="${project_id}-tfstate"
        echo "Initializing Terraform against remote state bucket gs://${state_bucket}..."
        terraform init -reconfigure -backend-config="bucket=${state_bucket}" || { echo >&2 "❌ terraform init failed"; exit 1; }
    elif [ -f "terraform.tfvars" ]; then
        project_id=$(grep '^project_id' terraform.tfvars | cut -d '"' -f 2 | tr -d ' ')
        state_bucket="${project_id}-tfstate"
        echo "Initializing Terraform against remote state bucket gs://${state_bucket}..."
        terraform init -reconfigure -backend-config="bucket=${state_bucket}" || { echo >&2 "❌ terraform init failed"; exit 1; }
    else
        echo "Initializing Terraform (Local fallback)..."
        terraform init -reconfigure || { echo >&2 "❌ terraform init failed"; exit 1; }
    fi
fi

echo "Destroying Admin Bootstrap Infrastructure..."
if [ "$DRY_RUN" = true ]; then
    echo "[DRY-RUN] terraform plan -destroy (instead of destroy):"
    terraform plan -destroy -input=false || { echo >&2 "❌ terraform plan failed"; exit 1; }
else
    terraform destroy $AUTO_APPROVE || { echo >&2 "❌ terraform destroy failed"; exit 1; }
fi
