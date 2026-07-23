#!/bin/bash
set -euo pipefail

show_help() {
    echo "Usage: $0 [OPTIONS] [WORKSTATION_NAME]"
    echo ""
    echo "Destroys a Cloud Workstation."
    echo ""
    echo "Options:"
    echo "  -h, --help           Show this help message"
    echo "  --auto-approve       Skip interactive approval during terraform apply"
    echo ""
}

AUTO_APPROVE=""
workstation_name=""

while [[ "$#" -gt 0 ]]; do
    case $1 in
        -h|--help) show_help; exit 0 ;;
        --auto-approve) AUTO_APPROVE="-auto-approve" ;;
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

# Prerequisite checks
command -v terraform >/dev/null 2>&1 || { echo >&2 "Error: Terraform is required but not installed. Please install Terraform first."; exit 1; }
command -v gcloud >/dev/null 2>&1 || { echo >&2 "Error: gcloud CLI is required but not installed. Please install the Google Cloud SDK."; exit 1; }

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

    read -p "Enter selection: " ws_selection
    if ! [[ "$ws_selection" =~ ^[0-9]+$ ]] || [ "$ws_selection" -lt 1 ] || [ "$ws_selection" -gt "${#dirs[@]}" ]; then
        echo "Invalid selection."
        exit 1
    fi
    workstation_name=$(basename "${dirs[$((ws_selection-1))]}")
fi

ws_dir="${active_ws_dir}/${workstation_name}"

if [ ! -d "$ws_dir" ]; then
    echo "Error: Workstation directory $ws_dir does not exist."
    exit 1
fi

cd "$ws_dir"

echo "Initializing Terraform..."
terraform init

echo "Destroying Terraform..."
# shellcheck disable=SC2086
terraform destroy \$AUTO_APPROVE

project_id=$(grep '^project_id' terraform.tfvars | cut -d '"' -f 2 | tr -d ' ' || echo "")
if [ -n "$project_id" ]; then
    ws_state_bucket="${project_id}-ws-${workstation_name}-tfstate"
    read -p "Do you want to delete the state bucket gs://${ws_state_bucket} and local directory? (y/N) " del_state
    if [[ "\$del_state" =~ ^[Yy]$ ]]; then
        echo "Deleting bucket gs://${ws_state_bucket}..."
        gcloud storage rm -r "gs://${ws_state_bucket}" || true
        echo "Deleting local directory..."
        cd ..
        rm -rf "${workstation_name}"
        echo "Deleted."
    fi
fi
