#!/bin/bash
set -e

show_help() {
    echo "Usage: $0 [OPTIONS]"
    echo ""
    echo "Deploys the User Foundation phase (networking, cluster)."
    echo ""
    echo "Options:"
    echo "  -h, --help           Show this help message"
    echo "  --auto-approve       Skip interactive approval during terraform apply"
    echo "  --dry-run            Validate without mutating (plan instead of apply, skip destructive commands)"
    echo "  --project <ID>       GCP Project ID"
    echo "  --region <REGION>    GCP Region (default: europe-west2)"
    echo ""
    echo "Examples:"
    echo "  # Interactive mode"
    echo "  $0"
    echo ""
    echo "  # Headless execution"
    echo "  $0 --project my-project --region europe-west2 --auto-approve"
    echo ""
}

AUTO_APPROVE=""
DRY_RUN=false
OPT_PROJECT=""
OPT_REGION=""
while [[ "$#" -gt 0 ]]; do
    case $1 in
        -h|--help) show_help; exit 0 ;;
        --auto-approve) AUTO_APPROVE="-auto-approve" ;;
        --dry-run) DRY_RUN=true ;;
        --project) OPT_PROJECT="$2"; shift ;;
        --region) OPT_REGION="$2"; shift ;;
        *) echo "Unknown parameter passed: $1"; show_help; exit 1 ;;
    esac
    shift
done

echo "=== User Foundation Installation ==="

# Check dependencies (terraform auto-install + gcloud check)
source "$(dirname "$0")/terraform-prereq.sh"

cd "$(dirname "$0")/../terraform/user-foundation"

# Auto-detect from admin-bootstrap if available
if [ -f "../admin-bootstrap/terraform.tfvars" ]; then
    def_project_id=$(grep '^project_id' ../admin-bootstrap/terraform.tfvars | cut -d '"' -f 2 | tr -d ' ' || echo "")
    def_region=$(grep '^region' ../admin-bootstrap/terraform.tfvars | cut -d '"' -f 2 | tr -d ' ' || echo "europe-west2")
    def_tf_sa=$(grep '^tf_sa' ../admin-bootstrap/terraform.tfvars | cut -d '"' -f 2 | tr -d ' ' || echo "")
    def_enable_vpc_sc=$(grep '^enable_vpc_sc' ../admin-bootstrap/terraform.tfvars | cut -d '=' -f 2 | tr -d ' ' || echo "false")
    def_project_number=$(grep '^project_number' ../admin-bootstrap/terraform.tfvars | cut -d '"' -f 2 | tr -d ' ' || echo "")
else
    # Fallback: Cloud Shell env → GOOGLE_CLOUD_PROJECT → gcloud config
    def_project_id="${DEVSHELL_PROJECT_ID:-${GOOGLE_CLOUD_PROJECT:-}}"
    if [ -z "$def_project_id" ]; then
        def_project_id=$(gcloud config get-value project 2>/dev/null | grep -v '(unset)' || echo "")
    fi
    def_region="europe-west2"
    def_tf_sa=""
    def_enable_vpc_sc="false"
    def_project_number=""
fi

if [ -z "$def_tf_sa" ] && [ -d "../admin-bootstrap" ]; then
    def_tf_sa=$(cd ../admin-bootstrap && terraform output -raw terraform_sa_email 2>/dev/null || echo "")
fi

if [ "$def_enable_vpc_sc" = "true" ] && [ -d "../admin-bootstrap" ]; then
    def_access_policy_name=$(cd ../admin-bootstrap && terraform output -raw access_policy_name 2>/dev/null || echo "")
else
    def_access_policy_name=""
fi

if [ -f "terraform.tfvars" ]; then
    echo "Using existing terraform.tfvars"
    if [ -n "$OPT_PROJECT" ]; then
        sed -i.bak "s/^project_id = .*/project_id = \"${OPT_PROJECT}\"/" terraform.tfvars && rm -f terraform.tfvars.bak
    fi
    if [ -n "$OPT_REGION" ]; then
        sed -i.bak "s/^region = .*/region = \"${OPT_REGION}\"/" terraform.tfvars && rm -f terraform.tfvars.bak
    fi
    if [ -n "$def_tf_sa" ] && ! grep -q '^tf_sa' terraform.tfvars; then
        echo "tf_sa = \"${def_tf_sa}\"" >> terraform.tfvars
    fi
    if [ "${def_enable_vpc_sc:-false}" = "true" ] && ! grep -q '^enable_vpc_sc' terraform.tfvars; then
        echo "enable_vpc_sc = true" >> terraform.tfvars
        echo "access_policy_name = \"${def_access_policy_name}\"" >> terraform.tfvars
        echo "project_number = \"${def_project_number}\"" >> terraform.tfvars
    fi
else
    if [ -n "$OPT_PROJECT" ]; then
        project_id="$OPT_PROJECT"
    elif [ -n "$AUTO_APPROVE" ] && [ -n "$def_project_id" ]; then
        project_id="$def_project_id"
    else
        read -p "Enter GCP Project ID [${def_project_id}]: " project_id
        project_id=${project_id:-$def_project_id}
    fi
    if [ -z "$project_id" ]; then
        echo "❌ Error: No project ID specified. Set one with: gcloud config set project <PROJECT_ID>"
        exit 1
    fi

    if [ -n "$OPT_REGION" ]; then
        region="$OPT_REGION"
    elif [ -n "$AUTO_APPROVE" ] && [ -n "$def_region" ]; then
        region="$def_region"
    else
        read -p "Enter Region [${def_region}]: " region
        region=${region:-$def_region}
    fi

    cat <<EOF > terraform.tfvars
project_id = "${project_id}"
region = "${region}"
tf_sa = "${def_tf_sa}"
enable_vpc_sc = ${def_enable_vpc_sc:-false}
EOF
    if [ "${def_enable_vpc_sc:-false}" = "true" ]; then
        echo "access_policy_name = \"${def_access_policy_name}\"" >> terraform.tfvars
        echo "project_number = \"${def_project_number}\"" >> terraform.tfvars
    fi
    echo "Saved configuration to terraform.tfvars"
fi


project_id=$(grep '^project_id' terraform.tfvars | cut -d '"' -f 2 | tr -d ' ')
region=$(grep '^region' terraform.tfvars | cut -d '"' -f 2 | tr -d ' ' || echo "europe-west2")

if [ "$DRY_RUN" = true ]; then
    echo "[DRY-RUN] Would run: gcloud config set project ${project_id}"
else
    echo "Setting active gcloud project to ${project_id}..."
    gcloud config set project "${project_id}"
fi

if [ "$DRY_RUN" = true ]; then
    echo "[DRY-RUN] Would run: gcloud services enable iam.googleapis.com artifactregistry.googleapis.com workstations.googleapis.com storage.googleapis.com compute.googleapis.com --project=${project_id}"
else
    echo "Enabling GCP APIs required for User Foundation..."
    gcloud services enable iam.googleapis.com artifactregistry.googleapis.com workstations.googleapis.com storage.googleapis.com compute.googleapis.com --project="${project_id}"
fi

foundation_state_bucket="${project_id}-foundation-tfstate"
echo "Checking if Terraform state bucket gs://${foundation_state_bucket} exists..."
if ! gcloud storage buckets describe "gs://${foundation_state_bucket}" >/dev/null 2>&1; then
    if [ "$DRY_RUN" = true ]; then
        echo "[DRY-RUN] Would run: gcloud storage buckets create gs://${foundation_state_bucket} --project=${project_id} --location=${region} --uniform-bucket-level-access"
    else
        echo "Creating foundation state bucket gs://${foundation_state_bucket}..."
        gcloud storage buckets create "gs://${foundation_state_bucket}" --project="${project_id}" --location="${region}" --uniform-bucket-level-access
    fi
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

terraform init -backend-config="bucket=${foundation_state_bucket}"

echo "Validating Terraform configuration..."
terraform validate

echo "Applying Terraform (User Foundation Phase)..."
if [ "$DRY_RUN" = true ]; then
    echo "[DRY-RUN] terraform plan (instead of apply):"
    terraform plan -input=false
else
    terraform apply $AUTO_APPROVE
fi

