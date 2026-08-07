#!/bin/bash
set -euo pipefail

# =============================================================================
# user-configure-github-cicd.sh
#
# Central script to configure GitHub CI/CD prerequisites for Cloud Build.
# Sets up: GitHub PAT in Secret Manager + Cloud Build GitHub Connection.
#
# Image-specific install scripts (custom-images/*/install.sh) handle the
# per-image resources: repo link, build trigger, and scheduler.
# =============================================================================

show_help() {
    echo "Usage: $0 [OPTIONS]"
    echo ""
    echo "Configures GitHub CI/CD prerequisites for Cloud Build:"
    echo "  1. GitHub Personal Access Token (PAT) in Secret Manager"
    echo "  2. Cloud Build GitHub Connection"
    echo ""
    echo "Options:"
    echo "  -h, --help               Show this help message"
    echo "  --auto-approve           Skip interactive confirmation prompts"
    echo "  --dry-run                Show what would be done without making changes"
    echo "  --project <PROJECT_ID>   GCP Project ID (default: auto-detect)"
    echo "  --region <REGION>        GCP Region (default: auto-detect or europe-west2)"
    echo "  --github-app-id <ID>     GitHub App Installation ID"
    echo "  --connection-name <NAME> Cloud Build connection name (default: workstation-github-conn)"
    echo ""
    echo "Examples:"
    echo "  # Interactive guided setup"
    echo "  $0"
    echo ""
    echo "  # Headless setup"
    echo "  $0 --project my-project --region europe-west2 --github-app-id 12345678 --auto-approve"
    echo ""
    echo "After running this script, use the image install scripts to set up"
    echo "per-image build triggers:"
    echo "  ./custom-images/ce-workstation/install.sh"
    echo ""
}

AUTO_APPROVE=false
DRY_RUN=false
OPT_PROJECT=""
OPT_REGION=""
OPT_GITHUB_APP_ID=""
OPT_CONNECTION_NAME=""

while [[ "$#" -gt 0 ]]; do
    case $1 in
        -h|--help) show_help; exit 0 ;;
        --auto-approve) AUTO_APPROVE=true ;;
        --dry-run) DRY_RUN=true ;;
        --project) OPT_PROJECT="$2"; shift ;;
        --region) OPT_REGION="$2"; shift ;;
        --github-app-id) OPT_GITHUB_APP_ID="$2"; shift ;;
        --connection-name) OPT_CONNECTION_NAME="$2"; shift ;;
        *) echo "Unknown parameter passed: $1"; show_help; exit 1 ;;
    esac
    shift
done

validate_argolis_email() {
    local email="$1"
    if [[ ! "$email" =~ @gcp\.altostrat\.com$ ]] && [[ ! "$email" =~ @googlecloud\.corp-partner\.google\.com$ ]]; then
        echo "❌ Error: '$email' is not a valid Argolis identity."
        echo "   Allowed domains: @gcp.altostrat.com, @googlecloud.corp-partner.google.com"
        exit 1
    fi
}

echo "=== Configure GitHub CI/CD ==="

# Dependency check
command -v gcloud >/dev/null 2>&1 || { echo >&2 "Error: gcloud CLI is required."; exit 1; }
source "$(dirname "$0")/lib/tfvars.sh"

# Validate identity
current_user_email=$(gcloud config get-value account 2>/dev/null || echo "")
if [ -z "${current_user_email}" ]; then
    echo "❌ Error: Could not determine active gcloud account identity."
    exit 1
fi
validate_argolis_email "${current_user_email}"

# --- Parameter Gathering ---

# Project
def_project_id="${DEVSHELL_PROJECT_ID:-${GOOGLE_CLOUD_PROJECT:-}}"
if [ -z "$def_project_id" ]; then
    def_project_id=$(gcloud config get-value project 2>/dev/null | grep -v '(unset)' || echo "")
fi
if [ -n "$OPT_PROJECT" ]; then
    project_id="$OPT_PROJECT"
elif [ "$AUTO_APPROVE" = true ] && [ -n "$def_project_id" ]; then
    project_id="$def_project_id"
else
    read -rp "Enter GCP Project ID [${def_project_id}]: " project_id
    project_id="${project_id:-$def_project_id}"
fi
if [ -z "${project_id}" ]; then
    echo "❌ Error: Project ID is required."
    exit 1
fi

# Region
def_region=""
ws_defaults="$(dirname "$0")/../terraform/user-foundation/workstation-defaults.auto.tfvars"
foundation_tfvars="$(dirname "$0")/../terraform/user-foundation/terraform.tfvars"
if [ -f "$ws_defaults" ]; then
    def_region=$(tfvars_read "region" "$ws_defaults")
elif [ -f "$foundation_tfvars" ]; then
    def_region=$(tfvars_read "region" "$foundation_tfvars")
fi
if [ -z "$def_region" ]; then
    def_region=$(gcloud config get-value compute/region 2>/dev/null | grep -v '(unset)' || echo "")
fi
def_region="${def_region:-europe-west2}"
if [ -n "$OPT_REGION" ]; then
    region="$OPT_REGION"
elif [ "$AUTO_APPROVE" = true ] && [ -n "$def_region" ]; then
    region="$def_region"
else
    read -rp "Enter Region [${def_region}]: " region
    region="${region:-$def_region}"
fi

CONNECTION_NAME="${OPT_CONNECTION_NAME:-workstation-github-conn}"

# --- Step 1: GitHub PAT in Secret Manager ---

echo ""
echo "--- Step 1: GitHub Personal Access Token ---"

# Check if the secret exists (admin-bootstrap creates the shell)
if ! gcloud secrets describe github-pat-secret --project="${project_id}" &>/dev/null; then
    echo "❌ Secret 'github-pat-secret' does not exist in project '${project_id}'."
    echo "   Please ensure Phase 1 (admin-bootstrap) has been executed."
    exit 1
fi

# Check if the secret has a version (i.e. a PAT has been stored)
pat_version=$(gcloud secrets versions list github-pat-secret --project="${project_id}" --limit=1 --format="value(name)" 2>/dev/null || echo "")
if [ -z "${pat_version}" ]; then
    echo "⚠️  No GitHub PAT stored yet."
    echo ""
    echo "Cloud Build GitHub connections require a CLASSIC Personal Access Token."
    echo "Fine-grained tokens do NOT work with Cloud Build connections."
    echo ""
    echo "Required scopes:"
    echo "  ✅ repo              — Source code access (read/clone for builds)"
    echo "  ✅ read:user         — User identity verification"
    echo "  ✅ admin:repo_hook   — Webhook management (for push triggers)"
    echo ""
    echo "Optional (if repo is in a GitHub organisation):"
    echo "  ✅ read:org          — Organisation membership verification"
    echo ""
    echo "Note: Classic PATs are account-wide (not repo-scoped). This is required"
    echo "because different workstation images may be in different repositories."
    echo ""
    echo "Create one at: https://github.com/settings/tokens/new"
    echo ""

    if [ "$DRY_RUN" = true ]; then
        echo "[DRY-RUN] Would prompt for PAT and store in Secret Manager."
    elif [ "$AUTO_APPROVE" = true ]; then
        echo "❌ Error: No GitHub PAT configured and running in --auto-approve mode."
        echo "   Store a PAT first: echo -n 'ghp_...' | gcloud secrets versions add github-pat-secret --data-file=- --project=${project_id}"
        exit 1
    else
        read -rsp "Paste your GitHub PAT (input hidden): " github_pat
        echo ""
        if [ -z "$github_pat" ]; then
            echo "❌ Error: PAT is required."
            exit 1
        fi
        echo -n "$github_pat" | gcloud secrets versions add github-pat-secret --data-file=- --project="${project_id}"
        echo "  ✅ GitHub PAT stored in Secret Manager."
    fi
else
    echo "  ✅ GitHub PAT already configured (version: ${pat_version})."
fi

# --- Step 2: Cloud Build GitHub Connection ---

echo ""
echo "--- Step 2: Cloud Build GitHub Connection ---"

if gcloud builds connections describe "${CONNECTION_NAME}" --region="${region}" --project="${project_id}" &>/dev/null; then
    echo "  ✅ GitHub connection '${CONNECTION_NAME}' already exists."

    # Check authorization status
    install_state=$(gcloud builds connections describe "${CONNECTION_NAME}" --region="${region}" --project="${project_id}" --format="value(installationState.stage)" 2>/dev/null || echo "UNKNOWN")
    if [ "$install_state" = "COMPLETE" ]; then
        echo "  ✅ Connection is fully authorized."
    else
        echo "  ⚠️  Connection authorization status: ${install_state}"
        echo "     You may need to authorize the connection in the Google Cloud Console:"
        echo "     https://console.cloud.google.com/cloud-build/repositories/2nd-gen?project=${project_id}"
    fi
else
    # Need GitHub App Installation ID
    if [ -n "$OPT_GITHUB_APP_ID" ]; then
        github_app_installation_id="$OPT_GITHUB_APP_ID"
    elif [ "$AUTO_APPROVE" = true ]; then
        echo "❌ Error: --github-app-id is required for --auto-approve mode when no connection exists."
        exit 1
    else
        echo ""
        echo "A GitHub App Installation ID is required to create the Cloud Build connection."
        echo ""
        echo "To find your installation ID:"
        echo "  1. Go to: https://github.com/settings/installations"
        echo "  2. Click 'Configure' on your Google Cloud Build app"
        echo "  3. The ID is the number in the URL: github.com/settings/installations/<ID>"
        echo ""
        echo "If you haven't installed the Cloud Build GitHub App yet:"
        echo "  1. Go to: https://github.com/apps/google-cloud-build"
        echo "  2. Click 'Install' and select your repository"
        echo "  3. Note the installation ID from the URL"
        echo ""
        read -rp "Enter GitHub App Installation ID: " github_app_installation_id
    fi

    if [ -z "${github_app_installation_id}" ]; then
        echo "❌ Error: GitHub App Installation ID is required."
        exit 1
    fi

    if [ "$DRY_RUN" = true ]; then
        echo "[DRY-RUN] Would create GitHub connection '${CONNECTION_NAME}' with app installation ID ${github_app_installation_id}"
    else
        # Ensure Cloud Build service agent can read the PAT secret
        project_number=$(gcloud projects describe "${project_id}" --format="value(projectNumber)")
        cb_agent="serviceAccount:service-${project_number}@gcp-sa-cloudbuild.iam.gserviceaccount.com"
        echo "Granting Cloud Build service agent access to PAT secret..."
        gcloud secrets add-iam-policy-binding github-pat-secret \
          --project="${project_id}" \
          --member="${cb_agent}" \
          --role="roles/secretmanager.secretAccessor" \
          --quiet >/dev/null 2>&1 || true

        echo "Creating GitHub connection '${CONNECTION_NAME}'..."
        gcloud builds connections create github "${CONNECTION_NAME}" \
          --region="${region}" \
          --app-installation-id="${github_app_installation_id}" \
          --authorizer-token-secret-version="projects/${project_id}/secrets/github-pat-secret/versions/latest" \
          --project="${project_id}"
        echo "  ✅ GitHub connection created."

        # Check if authorization is needed
        install_state=$(gcloud builds connections describe "${CONNECTION_NAME}" --region="${region}" --project="${project_id}" --format="value(installationState.stage)" 2>/dev/null || echo "UNKNOWN")
        if [ "$install_state" != "COMPLETE" ]; then
            echo ""
            echo "  ⚠️  The connection may require authorization in the Google Cloud Console:"
            echo "     https://console.cloud.google.com/cloud-build/repositories/2nd-gen?project=${project_id}"
            echo ""
            if [ "$AUTO_APPROVE" = false ]; then
                read -rp "Press Enter once you've authorized the connection (or Ctrl+C to abort)..."
            fi
        fi
    fi
fi

# --- Summary ---

echo ""
echo "=== GitHub CI/CD Configuration Complete ==="
echo "  Project:    ${project_id}"
echo "  Region:     ${region}"
echo "  Connection: ${CONNECTION_NAME}"
echo ""
echo "Next steps — set up per-image build triggers:"
echo "  ./custom-images/ce-workstation/install.sh"
echo "  ./custom-images/antigravity-workstation/install.sh"
echo ""
