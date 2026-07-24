#!/bin/bash
# terraform-prereq.sh — Shared prerequisite check for all scripts.
# Source this file: source "$(dirname "$0")/terraform-prereq.sh"
#
# IMPORTANT: Cloud Shell has a terraform shim that exits 0 for ALL subcommands
# (version, init, apply, etc.) while only printing install instructions to stdout.
# Neither `command -v terraform` nor exit codes can detect it.
# We must check the OUTPUT of `terraform version` for "Terraform v".

_tf_is_real() {
    terraform version 2>/dev/null | grep -q "Terraform v"
}

if ! _tf_is_real; then
    echo "Terraform not found (or is a Cloud Shell shim). Attempting to install..."
    if [[ "$(uname)" == "Darwin" ]]; then
        # macOS — use Homebrew
        if command -v brew &>/dev/null; then
            brew tap hashicorp/tap && brew install hashicorp/tap/terraform
        else
            echo >&2 "Error: Terraform is required. Install Homebrew first (https://brew.sh) or install Terraform manually: https://developer.hashicorp.com/terraform/install"
            exit 1
        fi
    elif [[ "$(uname)" == "Linux" ]]; then
        # Linux — use HashiCorp apt repo
        # Suppress Cloud Shell's 5-second apt-get warning banner
        mkdir -p ~/.cloudshell && touch ~/.cloudshell/no-apt-get-warning
        export DEBIAN_FRONTEND=noninteractive
        sudo apt-get update -qq && sudo apt-get install -y -qq gnupg software-properties-common
        wget -qO- https://apt.releases.hashicorp.com/gpg | gpg --dearmor | sudo tee /usr/share/keyrings/hashicorp-archive-keyring.gpg >/dev/null
        echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/hashicorp-archive-keyring.gpg] https://apt.releases.hashicorp.com $(lsb_release -cs) main" | sudo tee /etc/apt/sources.list.d/hashicorp.list >/dev/null
        sudo apt-get update -qq && sudo apt-get install -y -qq terraform
    else
        echo >&2 "Error: Terraform is required but not installed. Please install from: https://developer.hashicorp.com/terraform/install"
        exit 1
    fi
    if ! _tf_is_real; then
        echo >&2 "Error: Terraform installation failed (still not a real binary)."
        echo >&2 "Please install manually: https://developer.hashicorp.com/terraform/install"
        exit 1
    fi
    echo "✅ Terraform $(terraform version | head -1) installed."
else
    echo "✅ Terraform detected: $(terraform version | head -1)"
fi

command -v gcloud >/dev/null 2>&1 || { echo >&2 "Error: gcloud CLI is required but not installed. Please install: https://cloud.google.com/sdk/docs/install"; exit 1; }
