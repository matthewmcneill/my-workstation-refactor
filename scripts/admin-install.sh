#!/bin/bash
set -e

show_help() {
    echo "Usage: $0 [OPTIONS]"
    echo ""
    echo "Deploys the Admin Bootstrap phase (admin-level resources)."
    echo ""
    echo "Options:"
    echo "  -h, --help           Show this help message"
    echo "  --auto-approve       Skip interactive approval during terraform apply"
    echo "  --dry-run            Validate without mutating (plan instead of apply, skip destructive commands)"
    echo "  --project <ID>       GCP Project ID"
    echo "  --region <REGION>    GCP Region (default: europe-west2)"
    echo "  --user <EMAIL>       Workstation user email"
    echo ""
    echo "Examples:"
    echo "  # Interactive mode"
    echo "  $0"
    echo ""
    echo "  # Headless execution"
    echo "  $0 --project my-project --region europe-west2 --user user@gcp.altostrat.com --auto-approve"
    echo ""
}

AUTO_APPROVE=""
DRY_RUN=false
OPT_PROJECT=""
OPT_REGION=""
OPT_USER=""
while [[ "$#" -gt 0 ]]; do
    case $1 in
        -h|--help) show_help; exit 0 ;;
        --auto-approve) AUTO_APPROVE="-auto-approve" ;;
        --dry-run) DRY_RUN=true ;;
        --project) OPT_PROJECT="$2"; shift ;;
        --region) OPT_REGION="$2"; shift ;;
        --user) OPT_USER="$2"; shift ;;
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

echo "=== Admin Bootstrap Installation ==="

# Check dependencies — auto-install Terraform if missing
# Note: Cloud Shell has a terraform shim that prints install instructions but
# doesn't actually fail. We must verify terraform actually works, not just exists.
if ! terraform version &>/dev/null; then
    echo "Terraform not found (or is a non-functional shim). Attempting to install..."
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
        sudo apt-get update -qq && sudo apt-get install -y -qq gnupg software-properties-common
        wget -qO- https://apt.releases.hashicorp.com/gpg | gpg --dearmor | sudo tee /usr/share/keyrings/hashicorp-archive-keyring.gpg >/dev/null
        echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/hashicorp-archive-keyring.gpg] https://apt.releases.hashicorp.com $(lsb_release -cs) main" | sudo tee /etc/apt/sources.list.d/hashicorp.list >/dev/null
        sudo apt-get update -qq && sudo apt-get install -y terraform
    else
        echo >&2 "Error: Terraform is required but not installed. Please install from: https://developer.hashicorp.com/terraform/install"
        exit 1
    fi
    # Verify the install actually worked (not a shim)
    if ! terraform version &>/dev/null; then
        echo >&2 "Error: Terraform installation failed or is still a non-functional shim."
        echo >&2 "Please install manually: https://developer.hashicorp.com/terraform/install"
        exit 1
    fi
    echo "✅ Terraform $(terraform version -json 2>/dev/null | grep terraform_version | cut -d'"' -f4) installed."
fi
command -v gcloud >/dev/null 2>&1 || { echo >&2 "Error: gcloud CLI is required but not installed. Please install the Google Cloud SDK: https://cloud.google.com/sdk/docs/install"; exit 1; }

# Detect current user and derive default project name
current_user=$(gcloud config get-value account 2>/dev/null | cut -d@ -f1)
full_user_email=$(gcloud config get-value account 2>/dev/null)
default_project="${current_user}-workstations"

cd "$(dirname "$0")/../terraform/admin-bootstrap"

if [ ! -f "terraform.tfvars" ]; then
    echo "No terraform.tfvars found. Let's create one..."
    if [ -n "$OPT_PROJECT" ]; then
        project_id="$OPT_PROJECT"
    elif [ -n "$AUTO_APPROVE" ] && [ -n "$default_project" ]; then
        project_id="$default_project"
    else
        read -rp "Enter target project ID [${default_project}]: " project_id
        project_id="${project_id:-$default_project}"
    fi

    if [ -n "$OPT_REGION" ]; then
        region="$OPT_REGION"
    elif [ -n "$AUTO_APPROVE" ]; then
        region="europe-west2"
    else
        read -rp "Enter Region (default: europe-west2): " region
        region=${region:-europe-west2}
    fi

    if [ -n "$OPT_USER" ]; then
        workstation_user="$OPT_USER"
    else
        default_user="${full_user_email}"
        if [ -n "$AUTO_APPROVE" ] && [ -n "$default_user" ]; then
            workstation_user="$default_user"
        elif [ -n "$default_user" ]; then
            read -rp "Enter Workstation User Email [${default_user}]: " workstation_user
            workstation_user="${workstation_user:-$default_user}"
        else
            read -rp "Enter Workstation User Email (e.g. user@gcp.altostrat.com): " workstation_user
        fi
    fi
    validate_argolis_email "$workstation_user"

    cat <<EOF > terraform.tfvars
project_id = "${project_id}"
region = "${region}"
workstation_user = "${workstation_user}"
EOF
    echo "Saved configuration to terraform.tfvars"
else
    echo "Using existing terraform.tfvars"
    existing_project=$(grep '^project_id' terraform.tfvars | cut -d '"' -f 2 | tr -d ' ')
    target_default="${existing_project:-$default_project}"
    if [ -n "$OPT_PROJECT" ]; then
        project_id="$OPT_PROJECT"
    elif [ -n "$AUTO_APPROVE" ] && [ -n "$target_default" ]; then
        project_id="$target_default"
    else
        read -rp "Enter target project ID [${target_default}]: " project_id
        project_id="${project_id:-$target_default}"
    fi

    if [ -n "$OPT_REGION" ]; then
        region="$OPT_REGION"
        if grep -q '^region' terraform.tfvars; then
            sed -i.bak "s/^region = .*/region = \"${region}\"/" terraform.tfvars && rm -f terraform.tfvars.bak
        else
            echo "region = \"${region}\"" >> terraform.tfvars
        fi
    else
        region=$(grep '^region' terraform.tfvars | cut -d '"' -f 2 | tr -d ' ' || echo "europe-west2")
    fi

    if ! grep -q '^workstation_user' terraform.tfvars; then
        if [ -n "$OPT_USER" ]; then
            workstation_user="$OPT_USER"
        else
            default_user="${full_user_email}"
            if [ -n "$AUTO_APPROVE" ] && [ -n "$default_user" ]; then
                workstation_user="$default_user"
            elif [ -n "$default_user" ]; then
                read -rp "Enter Workstation User Email [${default_user}]: " workstation_user
                workstation_user="${workstation_user:-$default_user}"
            else
                read -rp "Enter Workstation User Email (e.g. user@gcp.altostrat.com): " workstation_user
            fi
        fi
        validate_argolis_email "$workstation_user"
        echo "workstation_user = \"${workstation_user}\"" >> terraform.tfvars
        echo "Appended workstation_user to terraform.tfvars"
    fi

    if grep -q '^project_id' terraform.tfvars; then
        sed -i.bak "s/^project_id = .*/project_id = \"${project_id}\"/" terraform.tfvars && rm -f terraform.tfvars.bak
    else
        echo "project_id = \"${project_id}\"" >> terraform.tfvars
    fi
fi

if ! gcloud projects describe "$project_id" &>/dev/null; then
    if [ "$DRY_RUN" = true ]; then
        echo "[DRY-RUN] Would check/prompt to create project '$project_id'"
    else
        read -rp "Project '$project_id' does not exist. Create it? [y/N]: " create_project
        if [[ "$create_project" =~ ^[Yy]$ ]]; then
            gcloud projects create "$project_id"
            # Link billing account if needed
        else
            echo "❌ Project does not exist. Exiting."
            exit 1
        fi
    fi
fi

if [ "$DRY_RUN" = true ]; then
    echo "[DRY-RUN] Would run: gcloud config set project ${project_id}"
else
    echo "Setting active gcloud project to ${project_id}..."
    gcloud config set project "${project_id}"
fi

if [ "$DRY_RUN" = true ]; then
    echo "[DRY-RUN] Would run: gcloud services enable serviceusage.googleapis.com cloudresourcemanager.googleapis.com storage.googleapis.com secretmanager.googleapis.com cloudbuild.googleapis.com --project=${project_id}"
else
    echo "Enabling core GCP APIs required for Terraform..."
    gcloud services enable serviceusage.googleapis.com cloudresourcemanager.googleapis.com storage.googleapis.com secretmanager.googleapis.com cloudbuild.googleapis.com --project="${project_id}"
fi

state_bucket="${project_id}-tfstate"
echo "Checking if Terraform state bucket gs://${state_bucket} exists..."
if ! gcloud storage buckets describe "gs://${state_bucket}" >/dev/null 2>&1; then
    if [ "$DRY_RUN" = true ]; then
        echo "[DRY-RUN] Would run: gcloud storage buckets create gs://${state_bucket} --project=${project_id} --location=${region} --uniform-bucket-level-access"
    else
        echo "Creating Terraform state bucket gs://${state_bucket}..."
        gcloud storage buckets create "gs://${state_bucket}" --project="${project_id}" --location="${region}" --uniform-bucket-level-access
    fi
else
    echo "Terraform state bucket gs://${state_bucket} already exists."
fi

echo "Initializing Terraform..."

# ADC fallback: use gcloud access token if Application Default Credentials not available
if [ -z "${GOOGLE_OAUTH_ACCESS_TOKEN:-}" ]; then
    adc_file="${CLOUDSDK_CONFIG:-$HOME/.config/gcloud}/application_default_credentials.json"
    if [ ! -f "$adc_file" ]; then
        echo "⚠️  ADC not found — using gcloud access token for Terraform auth."
        export GOOGLE_OAUTH_ACCESS_TOKEN
        GOOGLE_OAUTH_ACCESS_TOKEN=$(gcloud auth print-access-token 2>/dev/null)
    fi
fi

echo "Initializing Terraform..."
terraform init -backend-config="bucket=${state_bucket}" || { echo >&2 "❌ terraform init failed"; exit 1; }

echo "Validating Terraform configuration..."
terraform validate || { echo >&2 "❌ terraform validate failed"; exit 1; }

echo "Applying Terraform (Admin Bootstrap Phase)..."
if [ "$DRY_RUN" = true ]; then
    echo "[DRY-RUN] terraform plan (instead of apply):"
    terraform plan -input=false || { echo >&2 "❌ terraform plan failed"; exit 1; }
else
    terraform apply $AUTO_APPROVE || { echo >&2 "❌ terraform apply failed"; exit 1; }
fi
echo ""
echo "✅ Admin Bootstrap Complete!"
echo ""
echo "Resources provisioned:"
echo "  • Service Accounts: my-workstation-sa, my-workstation-cloudbuild-sa, my-workstation-scheduler-sa"
echo "  • IAM roles granted to tenant user (${workstation_user})"
echo "  • Secret Manager secret: github-pat-secret (empty — will be populated during CI/CD setup)"
echo "  • APIs enabled: serviceusage, cloudresourcemanager, storage, secretmanager, cloudbuild, compute, workstations"
echo ""
echo "Next steps:"
echo "  1. The tenant user can now run: ./scripts/user-foundation-install.sh"
echo "  2. Then create workstations with: ./scripts/user-create-workstation.sh"
echo "  3. To set up CI/CD for custom images, see: docs/contributing/image-authoring-guide.md"
