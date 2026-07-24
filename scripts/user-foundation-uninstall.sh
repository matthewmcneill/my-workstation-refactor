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

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Check dependencies (terraform auto-install + gcloud check)
source "${SCRIPT_DIR}/terraform-prereq.sh"

# Source gcloud fallback cleanup
source "${SCRIPT_DIR}/gcloud-foundation-cleanup.sh"

echo "=== User Foundation Uninstallation ==="

cd "${SCRIPT_DIR}/../terraform/user-foundation"

# Resolve project_id early — needed for both terraform and gcloud fallback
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

# Resolve region from tfvars or default
if [ -f "terraform.tfvars" ] && grep -q '^region' terraform.tfvars; then
    region=$(grep '^region' terraform.tfvars | cut -d '"' -f 2 | tr -d ' ')
else
    region="europe-west2"
fi

state_bucket="${project_id}-foundation-tfstate"

# ADC fallback: use gcloud access token if Application Default Credentials not available
if [ -z "${GOOGLE_OAUTH_ACCESS_TOKEN:-}" ]; then
    adc_file="${CLOUDSDK_CONFIG:-$HOME/.config/gcloud}/application_default_credentials.json"
    if [ ! -f "$adc_file" ]; then
        echo "⚠️  ADC not found — using gcloud access token for Terraform auth."
        export GOOGLE_OAUTH_ACCESS_TOKEN
        GOOGLE_OAUTH_ACCESS_TOKEN=$(gcloud auth print-access-token 2>/dev/null)
    fi
fi

# Attempt terraform destroy
tf_destroy_succeeded=false

if gcloud storage buckets describe "gs://${state_bucket}" >/dev/null 2>&1; then
    echo "Initializing Terraform against remote state bucket gs://${state_bucket}..."
    if terraform init -reconfigure -backend-config="bucket=${state_bucket}"; then
        echo "Destroying User Foundation Infrastructure..."
        if [ "$DRY_RUN" = true ]; then
            echo "[DRY-RUN] terraform plan -destroy (instead of destroy):"
            terraform plan -destroy -input=false
            tf_destroy_succeeded=true
        else
            # Capture terraform destroy output to detect "0 destroyed"
            tf_output=$(terraform destroy $AUTO_APPROVE 2>&1) || true
            echo "$tf_output"

            if echo "$tf_output" | grep -q "Resources: 0 destroyed"; then
                echo ""
                echo "⚠️  Terraform state was empty (0 resources destroyed)."
                echo "   Checking for orphaned GCP resources via gcloud..."
                _gcloud_foundation_cleanup "$project_id" "$region"
                tf_destroy_succeeded=true
            elif echo "$tf_output" | grep -q "Destroy complete"; then
                tf_destroy_succeeded=true
            else
                echo ""
                echo "⚠️  Terraform destroy may have failed. Falling back to gcloud cleanup..."
                _gcloud_foundation_cleanup "$project_id" "$region"
                tf_destroy_succeeded=true
            fi
        fi
    else
        echo ""
        echo "⚠️  Terraform init failed. Falling back to gcloud cleanup..."
        _gcloud_foundation_cleanup "$project_id" "$region"
        tf_destroy_succeeded=true
    fi
else
    echo "No remote state bucket gs://${state_bucket} found."
    echo "Checking for orphaned GCP resources via gcloud..."
    _gcloud_foundation_cleanup "$project_id" "$region"
    tf_destroy_succeeded=true
fi

if [ "$tf_destroy_succeeded" = true ]; then
    echo ""
    echo "✅ User Foundation teardown complete."
else
    echo ""
    echo "❌ User Foundation teardown failed."
    exit 1
fi
