#!/bin/bash
set -euo pipefail

show_help() {
    echo "Usage: $0 [OPTIONS]"
    echo ""
    echo "Creates a Cloud Workstation."
    echo ""
    echo "Options:"
    echo "  -h, --help                    Show this help message"
    echo "  --auto-approve                Skip interactive approval during terraform apply"
    echo "  --dry-run                    Validate without mutating (plan instead of apply, skip destructive commands)"
    echo "  --name <DISPLAY_NAME>         Workstation display name (e.g. 'CE Dev')"
    echo "  --id <ID>                     Workstation ID (default: auto-derived from name)"
    echo "  --project <PROJECT_ID>        GCP Project ID (default: auto-detect)"
    echo "  --region <REGION>             GCP Region (default: auto-detect or europe-west2)"
    echo "  --image <IMAGE_URI>           Full container image URI (skips image selection menu)"
    echo "  --user <EMAIL>                Workstation user email (default: gcloud account)"
    echo "  --cluster-name <NAME>         Override workstation cluster name (default: auto-detect or my-workstation-cluster)"
    echo "  --registry-name <NAME>        Override Artifact Registry name (default: auto-detect or workstation-images)"
    echo ""
    echo "Examples:"
    echo "  # Interactive mode (prompts for everything)"
    echo "  $0"
    echo ""
    echo "  # Fully automated"
    echo "  $0 --name 'CE Dev' --image europe-west2-docker.pkg.dev/my-project/workstation-images/ce-workstation --auto-approve"
    echo ""
}

AUTO_APPROVE=""
DRY_RUN=false
OPT_CLUSTER_NAME=""
OPT_REGISTRY_NAME=""
OPT_NAME=""
OPT_ID=""
OPT_PROJECT=""
OPT_REGION=""
OPT_IMAGE=""
OPT_USER=""
OPT_TF_SA=""
while [[ "$#" -gt 0 ]]; do
    case $1 in
        -h|--help) show_help; exit 0 ;;
        --auto-approve) AUTO_APPROVE="-auto-approve" ;;
        --dry-run) DRY_RUN=true ;;
        --name) OPT_NAME="$2"; shift ;;
        --id) OPT_ID="$2"; shift ;;
        --project) OPT_PROJECT="$2"; shift ;;
        --region) OPT_REGION="$2"; shift ;;
        --image) OPT_IMAGE="$2"; shift ;;
        --user) OPT_USER="$2"; shift ;;
        --cluster-name) OPT_CLUSTER_NAME="$2"; shift ;;
        --registry-name) OPT_REGISTRY_NAME="$2"; shift ;;
        --tf-sa) OPT_TF_SA="$2"; shift ;;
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

echo "=== Create Cloud Workstation ==="

# Check dependencies (terraform auto-install + gcloud check)
source "$(dirname "$0")/terraform-prereq.sh"
command -v python3 >/dev/null 2>&1 || { echo >&2 "Error: python3 is required for JSON parsing."; exit 1; }

# Ensure Terraform can authenticate to GCP. Prefer ADC; fall back to gcloud access token.
if [ -z "${GOOGLE_OAUTH_ACCESS_TOKEN:-}" ]; then
    adc_file="${CLOUDSDK_CONFIG:-$HOME/.config/gcloud}/application_default_credentials.json"
    if [ ! -f "$adc_file" ]; then
        echo "⚠️  ADC not found — using gcloud access token for Terraform auth."
        export GOOGLE_OAUTH_ACCESS_TOKEN
        GOOGLE_OAUTH_ACCESS_TOKEN=$(gcloud auth print-access-token 2>/dev/null) || {
            echo "❌ Error: Could not obtain access token. Run: gcloud auth login"; exit 1;
        }
    fi
fi

if [ -n "$OPT_NAME" ]; then
    display_name="$OPT_NAME"
else
    read -p "Enter workstation display name (e.g. My Code OSS): " display_name
fi
if [ -z "${display_name}" ]; then
    echo "Error: Display name is required."
    exit 1
fi

# Derive workstation ID: lowercase, spaces/underscores to hyphens, strip invalid chars, truncate
derived_id=$(echo "$display_name" | tr '[:upper:]' '[:lower:]' | tr ' _' '-' | sed 's/[^a-z0-9-]//g' | sed 's/--*/-/g' | sed 's/^-//;s/-$//' | cut -c1-20)
if [ -n "$OPT_ID" ]; then
    workstation_name="$OPT_ID"
elif [ -n "$OPT_NAME" ]; then
    # Name was provided via flag — auto-accept derived ID
    workstation_name="$derived_id"
else
    read -p "Enter workstation ID [${derived_id}]: " workstation_name
    workstation_name=${workstation_name:-$derived_id}
fi

if [[ ! "${workstation_name}" =~ ^[a-z0-9]([a-z0-9-]*[a-z0-9])?$ ]] || [ "${#workstation_name}" -gt 20 ] || [ -z "${workstation_name}" ]; then
    echo "Error: Workstation ID must be lowercase alphanumeric with hyphens, max 20 characters."
    exit 1
fi

# Auto-detect project and region from foundation tfvars if available
foundation_tfvars="$(dirname "$0")/../terraform/user-foundation/terraform.tfvars"
if [ -f "$foundation_tfvars" ]; then
    def_project_id=$(grep '^project_id' "$foundation_tfvars" | cut -d '"' -f 2 | tr -d ' ' || echo "")
    def_region=$(grep '^region' "$foundation_tfvars" | cut -d '"' -f 2 | tr -d ' ' || echo "europe-west2")
else
    def_project_id="${DEVSHELL_PROJECT_ID:-${GOOGLE_CLOUD_PROJECT:-}}"
    if [ -z "$def_project_id" ]; then
        def_project_id=$(gcloud config get-value project 2>/dev/null | grep -v '(unset)' || echo "")
    fi
    def_region="europe-west2"
fi

if [ -n "$OPT_PROJECT" ]; then
    project_id="$OPT_PROJECT"
elif [ -n "$AUTO_APPROVE" ] && [ -n "$def_project_id" ]; then
    project_id="$def_project_id"
else
    read -p "Enter GCP Project ID [${def_project_id}]: " project_id
    project_id=${project_id:-$def_project_id}
fi
if [ -z "${project_id}" ]; then
    echo "❌ Error: Project ID is required. Set one with: gcloud config set project <PROJECT_ID>"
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

# Re-sync foundation state from GCS if needed (e.g. fresh clone after Cloud Shell wipe)
foundation_dir="$(dirname "$0")/../terraform/user-foundation"
foundation_bucket="${project_id}-foundation-tfstate"
if [ ! -d "$foundation_dir/.terraform" ]; then
    if gcloud storage buckets describe "gs://${foundation_bucket}" >/dev/null 2>&1; then
        echo "📦 Foundation state found in gs://${foundation_bucket} but local .terraform/ is missing."
        if [ -n "$AUTO_APPROVE" ]; then
            resync="Y"
        else
            read -p "Re-sync foundation state from GCS? [Y/n]: " resync
        fi
        if [[ "${resync:-Y}" =~ ^[Yy]$ ]]; then
            echo "Re-initializing foundation terraform..."
            (cd "$foundation_dir" && terraform init -backend-config="bucket=${foundation_bucket}" -input=false >/dev/null 2>&1) \
                && echo "✅ Foundation state re-synced." \
                || echo "⚠️  Could not re-sync foundation state. Using convention defaults."
        fi
    fi
fi

# Auto-detect cluster and registry names from foundation terraform output
if [ -z "$OPT_CLUSTER_NAME" ] && [ -d "$foundation_dir/.terraform" ]; then
    OPT_CLUSTER_NAME=$(cd "$foundation_dir" && terraform output -raw workstation_cluster_id 2>/dev/null || echo "")
fi
if [ -z "$OPT_REGISTRY_NAME" ] && [ -d "$foundation_dir/.terraform" ]; then
    OPT_REGISTRY_NAME=$(cd "$foundation_dir" && terraform output -raw artifact_registry_name 2>/dev/null || echo "")
fi
cluster_name="${OPT_CLUSTER_NAME:-my-workstation-cluster}"
artifact_registry_name="${OPT_REGISTRY_NAME:-workstation-images}"

echo "Discovering images..."

# Google standard predefined images
GOOGLE_REPO="us-central1-docker.pkg.dev/cloud-workstations-images/predefined"
declare -a MENU_IMAGES
declare -a MENU_LABELS
add_image() { MENU_IMAGES+=("$1"); MENU_LABELS+=("$2"); }

# Standard Google images (from cloud.google.com/workstations/docs/preconfigured-base-images)
add_image "${GOOGLE_REPO}/code-oss:latest"            "Code OSS (VS Code) — Browser-based IDE"
add_image "${GOOGLE_REPO}/base-editor:latest"          "Base Editor — Minimal with terminal"
add_image "${GOOGLE_REPO}/base:latest"                 "Base — No IDE, SSH only"
add_image "${GOOGLE_REPO}/code-oss-cuda:latest"        "Code OSS + CUDA — GPU/ML workloads"
add_image "${GOOGLE_REPO}/intellij-ultimate:latest"    "IntelliJ IDEA Ultimate"
add_image "${GOOGLE_REPO}/pycharm:latest"              "PyCharm Professional"
add_image "${GOOGLE_REPO}/goland:latest"               "GoLand"
add_image "${GOOGLE_REPO}/clion:latest"                "CLion"
add_image "${GOOGLE_REPO}/webstorm:latest"             "WebStorm"
add_image "${GOOGLE_REPO}/phpstorm:latest"             "PhpStorm"
add_image "${GOOGLE_REPO}/rider:latest"                "Rider"
add_image "${GOOGLE_REPO}/rubymine:latest"             "RubyMine"
STANDARD_COUNT=${#MENU_IMAGES[@]}

# Fetch custom images from project Artifact Registry
custom_images=()
if gcloud artifacts repositories describe "${artifact_registry_name}" --project="${project_id}" --location="${region}" >/dev/null 2>&1; then
    while IFS= read -r line; do
        if [ -n "$line" ]; then
            custom_images+=("$line")
        fi
    done < <(gcloud artifacts docker images list "${region}-docker.pkg.dev/${project_id}/${artifact_registry_name}" --format="value(IMAGE)" 2>/dev/null || true)
fi

for img in "${custom_images[@]}"; do
    # Derive a friendly name from the image path (last segment)
    label=$(echo "$img" | rev | cut -d'/' -f1 | rev)
    add_image "${img}:latest" "Custom: ${label}"
done

if [ -n "$OPT_IMAGE" ]; then
    selected_image="$OPT_IMAGE"
    echo "Using image: ${selected_image}"
else
    echo ""
    echo "Select an image:"
    echo ""
    i=1
    if [ ${#custom_images[@]} -gt 0 ]; then
        echo "  -- Custom Images (your project) --"
        for idx in $(seq $((STANDARD_COUNT)) $((${#MENU_IMAGES[@]}-1))); do
            echo "  $((idx+1))) ${MENU_LABELS[$idx]}"
        done
        echo ""
    fi
    echo "  -- Google Standard Images --"
    for idx in $(seq 0 $((STANDARD_COUNT-1))); do
        echo "  $((idx+1))) ${MENU_LABELS[$idx]}"
    done

    read -p "Enter selection [1]: " img_selection
    img_selection=${img_selection:-1}

    if ! [[ "$img_selection" =~ ^[0-9]+$ ]] || [ "$img_selection" -lt 1 ] || [ "$img_selection" -gt "${#MENU_IMAGES[@]}" ]; then
        echo "Invalid selection."
        exit 1
    fi

    selected_image="${MENU_IMAGES[$((img_selection-1))]}"
    echo "Selected image: ${selected_image}"
fi

# Docker Label Extraction
port=80
machine_type="e2-standard-4"
idle_timeout=21600
running_timeout=43200
disk_size=100

if [[ ! "${selected_image}" == *"us-central1-docker.pkg.dev/cloud-workstations-images/predefined/"* ]]; then
    echo "Extracting labels from custom image..."
    # The image path from gcloud artifacts docker images list might not include :latest, but we assume we want to pull labels for the image itself.
    # In case the IMAGE doesn't have a tag, we append :latest for describe if it's missing.
    describe_image="${selected_image}"
    if [[ ! "${describe_image}" == *":"* ]]; then
        describe_image="${describe_image}:latest"
    fi

    labels=$(gcloud artifacts docker images describe "${describe_image}" --format="json(image_summary.labels)" 2>/dev/null || echo "{}")
    
    parse_label() {
        local key=$1
        echo "$labels" | python3 -c "import sys, json; data=json.load(sys.stdin); print(data.get('image_summary', {}).get('labels', {}).get('$key', ''))" 2>/dev/null || echo ""
    }

    extracted_port=$(parse_label "com.google.cloud.workstations.port")
    extracted_machine=$(parse_label "com.google.cloud.workstations.machine_type")
    extracted_timeout=$(parse_label "com.google.cloud.workstations.idle_timeout")
    extracted_running_timeout=$(parse_label "com.google.cloud.workstations.running_timeout")
    extracted_disk=$(parse_label "com.google.cloud.workstations.disk_size")

    if [ -n "$extracted_port" ]; then port="$extracted_port"; fi
    if [ -n "$extracted_machine" ]; then machine_type="$extracted_machine"; fi
    if [ -n "$extracted_timeout" ]; then idle_timeout="$extracted_timeout"; fi
    if [ -n "$extracted_running_timeout" ]; then running_timeout="$extracted_running_timeout"; fi
    if [ -n "$extracted_disk" ]; then disk_size="$extracted_disk"; fi
fi

if [ -n "$OPT_USER" ]; then
    workstation_user="$OPT_USER"
else
    default_user=$(gcloud config get-value account 2>/dev/null || echo "")
    if [ -n "$AUTO_APPROVE" ] && [ -n "$default_user" ]; then
        # Auto-approve mode — use detected account
        workstation_user="$default_user"
    elif [ -n "$default_user" ]; then
        read -p "Enter Workstation User Email [${default_user}]: " workstation_user
        workstation_user="${workstation_user:-$default_user}"
    else
        read -p "Enter Workstation User Email (e.g. user@gcp.altostrat.com): " workstation_user
    fi
fi
validate_argolis_email "$workstation_user"

ws_dir="$(dirname "$0")/../terraform/active-workstations/${workstation_name}"
mkdir -p "${ws_dir}"
cd "${ws_dir}"

if [ -z "${OPT_TF_SA:-}" ]; then
    if [ -f "../../admin-bootstrap/terraform.tfvars" ]; then
        OPT_TF_SA=$(grep '^tf_sa' "../../admin-bootstrap/terraform.tfvars" | cut -d '"' -f 2 | tr -d ' ' || echo "")
    elif [ -f "../../user-foundation/terraform.tfvars" ]; then
        OPT_TF_SA=$(grep '^tf_sa' "../../user-foundation/terraform.tfvars" | cut -d '"' -f 2 | tr -d ' ' || echo "")
    fi
fi

cat <<EOF > main.tf
module "workstation" {
  source = "../../workstation"
  project_id                = var.project_id
  region                    = var.region
  workstation_name          = var.workstation_name
  workstation_display_name  = var.workstation_display_name
  workstation_user          = var.workstation_user
  workstation_image         = var.workstation_image
  machine_type              = var.machine_type
  idle_timeout              = var.idle_timeout
  running_timeout           = var.running_timeout
  workstation_disk_size     = var.workstation_disk_size
  workstation_cluster_name  = var.workstation_cluster_name
  artifact_registry_name    = var.artifact_registry_name
  tf_sa                     = var.tf_sa
}
EOF

cat <<EOF > variables.tf
variable "project_id" { type = string }
variable "region" { type = string }
variable "workstation_name" { type = string }
variable "workstation_display_name" { type = string }
variable "workstation_user" { type = string }
variable "workstation_image" { type = string }
variable "machine_type" { type = string }
variable "idle_timeout" { type = number }
variable "running_timeout" { type = number }
variable "workstation_disk_size" { type = number }
variable "workstation_cluster_name" { type = string }
variable "artifact_registry_name" { type = string }
variable "tf_sa" {
  type    = string
  default = ""
}
EOF

cat <<EOF > provider.tf
terraform {
  required_providers {
    google = {
      source  = "hashicorp/google"
    }
    google-beta = {
      source  = "hashicorp/google-beta"
    }
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
  alias = "impersonation"
}

data "google_service_account_access_token" "default" {
  count                  = var.tf_sa != "" ? 1 : 0
  provider               = google.impersonation
  target_service_account = var.tf_sa
  scopes                 = ["cloud-platform"]
  lifetime               = "3600s"
}

provider "google" {
  project         = var.project_id
  region          = var.region
  access_token    = var.tf_sa != "" ? data.google_service_account_access_token.default[0].access_token : null
  request_timeout = "60s"
}

provider "google-beta" {
  project         = var.project_id
  region          = var.region
  access_token    = var.tf_sa != "" ? data.google_service_account_access_token.default[0].access_token : null
  request_timeout = "60s"
}
EOF

ws_state_bucket="${project_id}-ws-${workstation_name}-tfstate"
echo "Checking if Terraform state bucket gs://${ws_state_bucket} exists..."
if ! gcloud storage buckets describe "gs://${ws_state_bucket}" >/dev/null 2>&1; then
    if [ "$DRY_RUN" = true ]; then
        echo "[DRY-RUN] Would run: gcloud storage buckets create gs://${ws_state_bucket} --project=${project_id} --location=${region} --uniform-bucket-level-access"
    else
        echo "Creating workstation state bucket gs://${ws_state_bucket}..."
        gcloud storage buckets create "gs://${ws_state_bucket}" --project="${project_id}" --location="${region}" --uniform-bucket-level-access
    fi
fi

cat <<EOF > backend.tf
terraform {
  backend "gcs" {}
}
EOF

cat <<EOF > terraform.tfvars
project_id                = "${project_id}"
region                    = "${region}"
workstation_name          = "${workstation_name}"
workstation_display_name  = "${display_name}"
workstation_user          = "${workstation_user}"
workstation_image         = "${selected_image}"
machine_type              = "${machine_type}"
idle_timeout              = ${idle_timeout}
running_timeout           = ${running_timeout}
workstation_disk_size     = ${disk_size}
workstation_cluster_name  = "${cluster_name}"
artifact_registry_name    = "${artifact_registry_name}"
tf_sa                     = "${OPT_TF_SA:-}"
EOF

echo "Initializing Terraform..."
terraform init -backend-config="bucket=${ws_state_bucket}" || { echo >&2 "❌ terraform init failed"; exit 1; }

echo "Applying Terraform..."
if [ "$DRY_RUN" = true ]; then
    echo "[DRY-RUN] terraform plan (instead of apply):"
    terraform plan -input=false || { echo >&2 "❌ terraform plan failed"; exit 1; }
else
    # shellcheck disable=SC2086
    terraform apply $AUTO_APPROVE || { echo >&2 "❌ terraform apply failed"; exit 1; }
fi
echo ""
echo "✅ Workstation Created!"
echo ""
echo "  Name:    ${workstation_name}"
echo "  Image:   ${selected_image}"
echo "  Cluster: ${cluster_name}"
echo "  Config:  ${workstation_name}-config"
echo "  User:    ${workstation_user}"
echo ""
# Show VNC credentials for custom desktop images
if [[ "${selected_image}" == *"antigravity"* ]]; then
    echo "╔══════════════════════════════════════════════════════════════╗"
    echo "║  KasmVNC Desktop Login (if prompted)                        ║"
    echo "║                                                              ║"
    echo "║  Username: user                                              ║"
    echo "║  Password: workstation                                       ║"
    echo "╚══════════════════════════════════════════════════════════════╝"
    echo ""
fi

echo "Launch in browser:"
echo "  https://console.cloud.google.com/workstations/list?project=${project_id}"
echo ""
echo "Or start via CLI:"
echo "  gcloud workstations start ${workstation_name} --cluster=${cluster_name} --config=${workstation_name}-config --region=${region}"
echo ""
echo "To destroy it later:"
echo "  ./scripts/user-destroy-workstation.sh ${workstation_name}"
