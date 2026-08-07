#!/bin/bash
set -euo pipefail

show_help() {
    echo "Usage: $0 [OPTIONS] [WORKSTATION_NAME]"
    echo ""
    echo "Destroys a Cloud Workstation."
    echo ""
    echo "Options:"
    echo "  -h, --help           Show this help message"
    echo "  --auto-approve       Skip interactive approval during terraform destroy"
    echo "  --dry-run            Validate without mutating (plan instead of apply, skip destructive commands)"
    echo "  --project <ID>       GCP Project ID"
    echo "  --delete-state       Delete Terraform state bucket and local directory after destroy"
    echo ""
    echo "Examples:"
    echo "  # Interactive mode"
    echo "  $0 my-workstation"
    echo ""
    echo "  # Fully automated (keep state bucket)"
    echo "  $0 --auto-approve --project my-project-id my-workstation"
    echo ""
    echo "  # Fully automated (delete state bucket)"
    echo "  $0 --auto-approve --delete-state --project my-project-id my-workstation"
    echo ""
}

AUTO_APPROVE=""
DRY_RUN=false
OPT_PROJECT=""
OPT_DELETE_STATE=false
workstation_name=""

while [[ "$#" -gt 0 ]]; do
    case $1 in
        -h|--help) show_help; exit 0 ;;
        --auto-approve) AUTO_APPROVE="-auto-approve" ;;
        --dry-run) DRY_RUN=true ;;
        --project) OPT_PROJECT="$2"; shift ;;
        --delete-state) OPT_DELETE_STATE=true ;;
        -*) echo "Unknown parameter passed: $1"; show_help; exit 1 ;;
        *)
            if [ -z "$workstation_name" ]; then
                workstation_name="$1"
            else
                echo "Unknown parameter passed: $1"; show_help; exit 1
            fi
            ;;
    esac
    shift
done

# Check dependencies (terraform auto-install + gcloud check)
source "$(dirname "$0")/terraform-prereq.sh"
source "$(dirname "$0")/lib/tfvars.sh"

echo "=== Destroy Cloud Workstation ==="

active_ws_dir="$(dirname "$0")/../terraform/active-workstations"

if [ -z "$workstation_name" ]; then
    echo "Available workstations:"
    if [ ! -d "$active_ws_dir" ]; then
        echo "No workstations found."
        exit 0
    fi
    # Use array instead of simple var to properly list
    dirs=()
    for d in "$active_ws_dir"/*/; do
        if [ -d "$d" ]; then
            dirs+=("$d")
        fi
    done

    if [ ${#dirs[@]} -eq 0 ]; then
        echo "No workstations found."
        exit 0
    fi

    i=1
    for d in "${dirs[@]}"; do
        ws_basename=$(basename "$d")
        echo "$i) $ws_basename"
        ((i++))
    done

    if [ -n "$AUTO_APPROVE" ] && [ ${#dirs[@]} -eq 1 ]; then
        workstation_name=$(basename "${dirs[0]}")
    else
        read -p "Enter selection: " ws_selection
        if ! [[ "$ws_selection" =~ ^[0-9]+$ ]] || [ "$ws_selection" -lt 1 ] || [ "$ws_selection" -gt "${#dirs[@]}" ]; then
            echo "Invalid selection."
            exit 1
        fi
        workstation_name=$(basename "${dirs[$((ws_selection-1))]}")
    fi
fi

ws_dir="${active_ws_dir}/${workstation_name}"

if [ ! -d "$ws_dir" ]; then
    echo "Error: Workstation directory $ws_dir does not exist."
    exit 1
fi

cd "$ws_dir"

# Determine project_id from CLI opt, tfvars or prompt
if [ -n "$OPT_PROJECT" ]; then
    project_id="$OPT_PROJECT"
elif [ -f "terraform.tfvars" ]; then
    project_id=$(tfvars_read "project_id" "terraform.tfvars")
fi

if [ -z "${project_id:-}" ]; then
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

ws_state_bucket="${project_id}-ws-${workstation_name}-tfstate"

# Re-sync state from GCS if needed (e.g. fresh clone after Cloud Shell wipe)
if [ ! -d ".terraform" ]; then
    if gcloud storage buckets describe "gs://${ws_state_bucket}" >/dev/null 2>&1; then
        echo "📦 State found in gs://${ws_state_bucket} but local .terraform/ is missing."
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

            terraform init -reconfigure -backend-config="bucket=${ws_state_bucket}" || { echo >&2 "❌ terraform init failed"; exit 1; }
        else
            echo "Cannot destroy without state. Exiting."
            exit 1
        fi
    else
        echo "Error: No local state and no remote state bucket found. Nothing to destroy."
        exit 1
    fi
else
    echo "Initializing Terraform..."
    terraform init -backend-config="bucket=${ws_state_bucket}" || { echo >&2 "❌ terraform init failed"; exit 1; }
fi

echo "Destroying Terraform..."
if [ "$DRY_RUN" = true ]; then
    echo "[DRY-RUN] terraform plan -destroy (instead of destroy):"
    terraform plan -destroy -input=false || { echo >&2 "❌ terraform plan failed"; exit 1; }
else
    # shellcheck disable=SC2086
    terraform destroy $AUTO_APPROVE || { echo >&2 "❌ terraform destroy failed"; exit 1; }
fi

if [ -n "$project_id" ]; then
    if [ "$OPT_DELETE_STATE" = true ]; then
        del_state="Y"
    elif [ -n "$AUTO_APPROVE" ]; then
        del_state="N"
    else
        read -p "Do you want to delete the state bucket gs://${ws_state_bucket} and local directory? (y/N) " del_state
    fi

    if [[ "$del_state" =~ ^[Yy]$ ]]; then
        if [ "$DRY_RUN" = true ]; then
            echo "[DRY-RUN] Would run: gcloud storage rm -r gs://${ws_state_bucket}"
            echo "[DRY-RUN] Would delete local directory ${workstation_name}"
        else
            echo "Deleting bucket gs://${ws_state_bucket}..."
            gcloud storage rm -r "gs://${ws_state_bucket}" || true
            echo "Deleting local directory..."
            cd ..
            rm -rf "${workstation_name}"
            echo "Deleted."
        fi
    fi
fi
