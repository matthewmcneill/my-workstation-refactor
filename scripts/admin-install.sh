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

# Check dependencies (terraform auto-install + gcloud check)
source "$(dirname "$0")/terraform-prereq.sh"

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

    # VPC Service Controls (optional)
    if [ -z "$AUTO_APPROVE" ]; then
        read -rp "Enable VPC Service Controls for Vertex AI? [y/N]: " enable_vpc_sc_input
        if [[ "$enable_vpc_sc_input" =~ ^[Yy]$ ]]; then
            enable_vpc_sc="true"
            # List available organizations and let user select
            echo "Fetching available organizations..."
            mapfile -t org_lines < <(gcloud organizations list --format='csv[no-heading](name,displayName)' 2>/dev/null)
            if [ ${#org_lines[@]} -eq 0 ]; then
                echo "⚠️  No organizations found. Enter manually."
                read -rp "Enter Organization ID (e.g. organizations/123456789): " organization_id
            elif [ ${#org_lines[@]} -eq 1 ]; then
                organization_id=$(echo "${org_lines[0]}" | cut -d',' -f1)
                org_name=$(echo "${org_lines[0]}" | cut -d',' -f2)
                echo "✅ Using organization: ${org_name} (${organization_id})"
            else
                echo "Available organizations:"
                for i in "${!org_lines[@]}"; do
                    org_id=$(echo "${org_lines[$i]}" | cut -d',' -f1)
                    org_name=$(echo "${org_lines[$i]}" | cut -d',' -f2)
                    echo "  $((i+1)). ${org_name} (${org_id})"
                done
                read -rp "Select organization [1]: " org_choice
                org_choice=${org_choice:-1}
                org_index=$((org_choice - 1))
                organization_id=$(echo "${org_lines[$org_index]}" | cut -d',' -f1)
                org_name=$(echo "${org_lines[$org_index]}" | cut -d',' -f2)
                echo "✅ Selected: ${org_name} (${organization_id})"
            fi
            # Normalize: ensure organizations/ prefix regardless of input format
            organization_id="${organization_id#organizations/}"
            organization_id="organizations/${organization_id}"
            project_number=$(gcloud projects describe "$project_id" --format='value(projectNumber)' 2>/dev/null || true)
            if [ -z "$project_number" ]; then
                read -rp "Enter Project Number: " project_number
            else
                echo "✅ Auto-detected project number: ${project_number}"
            fi
        else
            enable_vpc_sc="false"
        fi
    else
        enable_vpc_sc="false"
    fi

    cat <<EOF > terraform.tfvars
project_id = "${project_id}"
region = "${region}"
workstation_user = "${workstation_user}"
enable_vpc_sc = ${enable_vpc_sc}
EOF
    if [ "$enable_vpc_sc" = "true" ]; then
        echo "organization_id = \"${organization_id}\"" >> terraform.tfvars
        echo "project_number = \"${project_number}\"" >> terraform.tfvars
    fi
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

    if ! grep -q '^enable_vpc_sc' terraform.tfvars; then
        if [ -z "$AUTO_APPROVE" ]; then
            read -rp "Enable VPC Service Controls for Vertex AI? [y/N]: " enable_vpc_sc_input
            if [[ "$enable_vpc_sc_input" =~ ^[Yy]$ ]]; then
                enable_vpc_sc="true"
                # List available organizations and let user select
                echo "Fetching available organizations..."
                mapfile -t org_lines < <(gcloud organizations list --format='csv[no-heading](name,displayName)' 2>/dev/null)
                if [ ${#org_lines[@]} -eq 0 ]; then
                    echo "⚠️  No organizations found. Enter manually."
                    read -rp "Enter Organization ID (e.g. organizations/123456789): " organization_id
                elif [ ${#org_lines[@]} -eq 1 ]; then
                    organization_id=$(echo "${org_lines[0]}" | cut -d',' -f1)
                    org_name=$(echo "${org_lines[0]}" | cut -d',' -f2)
                    echo "✅ Using organization: ${org_name} (${organization_id})"
                else
                    echo "Available organizations:"
                    for i in "${!org_lines[@]}"; do
                        org_id=$(echo "${org_lines[$i]}" | cut -d',' -f1)
                        org_name=$(echo "${org_lines[$i]}" | cut -d',' -f2)
                        echo "  $((i+1)). ${org_name} (${org_id})"
                    done
                    read -rp "Select organization [1]: " org_choice
                    org_choice=${org_choice:-1}
                    org_index=$((org_choice - 1))
                    organization_id=$(echo "${org_lines[$org_index]}" | cut -d',' -f1)
                    org_name=$(echo "${org_lines[$org_index]}" | cut -d',' -f2)
                    echo "✅ Selected: ${org_name} (${organization_id})"
                fi
                # Normalize: ensure organizations/ prefix regardless of input format
                organization_id="${organization_id#organizations/}"
                organization_id="organizations/${organization_id}"
                project_number=$(gcloud projects describe "$project_id" --format='value(projectNumber)' 2>/dev/null || true)
                if [ -z "$project_number" ]; then
                    read -rp "Enter Project Number: " project_number
                else
                    echo "✅ Auto-detected project number: ${project_number}"
                fi
            else
                enable_vpc_sc="false"
            fi
        else
            enable_vpc_sc="false"
        fi
        echo "enable_vpc_sc = ${enable_vpc_sc}" >> terraform.tfvars
        if [ "$enable_vpc_sc" = "true" ]; then
            echo "organization_id = \"${organization_id}\"" >> terraform.tfvars
            echo "project_number = \"${project_number}\"" >> terraform.tfvars
        fi
        echo "Appended enable_vpc_sc to terraform.tfvars"
    else
        enable_vpc_sc=$(grep '^enable_vpc_sc' terraform.tfvars | cut -d '=' -f 2 | tr -d ' ' || echo "false")
        if [ "$enable_vpc_sc" = "true" ]; then
            existing_org=$(grep '^organization_id' terraform.tfvars | cut -d '"' -f 2 || echo "")
            existing_pn=$(grep '^project_number' terraform.tfvars | cut -d '"' -f 2 || echo "")
            echo ""
            echo "VPC Service Controls already configured:"
            echo "  Organization ID:  ${existing_org}"
            echo "  Project Number:   ${existing_pn}"
            if [ -z "$AUTO_APPROVE" ]; then
                read -rp "Keep these settings? [Y/n]: " keep_vpc_sc
                if [[ "$keep_vpc_sc" =~ ^[Nn]$ ]]; then
                    # Re-prompt for org
                    echo "Fetching available organizations..."
                    mapfile -t org_lines < <(gcloud organizations list --format='csv[no-heading](name,displayName)' 2>/dev/null)
                    if [ ${#org_lines[@]} -eq 0 ]; then
                        echo "⚠️  No organizations found. Enter manually."
                        read -rp "Enter Organization ID (e.g. organizations/123456789): " organization_id
                    elif [ ${#org_lines[@]} -eq 1 ]; then
                        organization_id=$(echo "${org_lines[0]}" | cut -d',' -f1)
                        org_name=$(echo "${org_lines[0]}" | cut -d',' -f2)
                        echo "✅ Using organization: ${org_name} (${organization_id})"
                    else
                        echo "Available organizations:"
                        for i in "${!org_lines[@]}"; do
                            org_id=$(echo "${org_lines[$i]}" | cut -d',' -f1)
                            org_name=$(echo "${org_lines[$i]}" | cut -d',' -f2)
                            echo "  $((i+1)). ${org_name} (${org_id})"
                        done
                        read -rp "Select organization [1]: " org_choice
                        org_choice=${org_choice:-1}
                        org_index=$((org_choice - 1))
                        organization_id=$(echo "${org_lines[$org_index]}" | cut -d',' -f1)
                        org_name=$(echo "${org_lines[$org_index]}" | cut -d',' -f2)
                        echo "✅ Selected: ${org_name} (${organization_id})"
                    fi
                    # Normalize
                    organization_id="${organization_id#organizations/}"
                    organization_id="organizations/${organization_id}"
                    project_number=$(gcloud projects describe "$project_id" --format='value(projectNumber)' 2>/dev/null || true)
                    if [ -z "$project_number" ]; then
                        read -rp "Enter Project Number: " project_number
                    else
                        echo "✅ Auto-detected project number: ${project_number}"
                    fi
                    # Update tfvars
                    sed -i.bak "s|^organization_id = .*|organization_id = \"${organization_id}\"|" terraform.tfvars && rm -f terraform.tfvars.bak
                    sed -i.bak "s|^project_number = .*|project_number = \"${project_number}\"|" terraform.tfvars && rm -f terraform.tfvars.bak
                    echo "Updated VPC-SC settings in terraform.tfvars"
                fi
            fi
        fi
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
    gcloud services enable serviceusage.googleapis.com cloudresourcemanager.googleapis.com storage.googleapis.com secretmanager.googleapis.com cloudbuild.googleapis.com accesscontextmanager.googleapis.com --project="${project_id}"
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
        # Set quota project so org-level APIs (e.g. Access Context Manager) bill correctly
        export GOOGLE_CLOUD_QUOTA_PROJECT="${project_id}"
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
    tf_sa_email="[DRY-RUN-TERRAFORM-SA]"
else
    terraform apply $AUTO_APPROVE || { echo >&2 "❌ terraform apply failed"; exit 1; }
    tf_sa_email=$(terraform output -raw terraform_sa_email 2>/dev/null || echo "")
    if [ -n "$tf_sa_email" ]; then
        if grep -q '^tf_sa' terraform.tfvars; then
            sed -i.bak "s/^tf_sa = .*/tf_sa = \"${tf_sa_email}\"/" terraform.tfvars && rm -f terraform.tfvars.bak
        else
            echo "tf_sa = \"${tf_sa_email}\"" >> terraform.tfvars
        fi
    fi
fi
echo ""
echo "✅ Admin Bootstrap Complete!"
echo ""
echo "Resources provisioned:"
echo "  • Provisioner Service Account: ${tf_sa_email}"
echo "  • Service Accounts: my-workstation-sa, my-workstation-cloudbuild-sa, my-workstation-scheduler-sa"
echo "  • IAM roles granted to tenant user (${workstation_user})"
echo "  • Secret Manager secret: github-pat-secret (empty — will be populated during CI/CD setup)"
echo "  • APIs enabled: serviceusage, cloudresourcemanager, storage, secretmanager, cloudbuild, compute, workstations, aiplatform, cloudaicompanion, accesscontextmanager"
echo "  • VPC Service Controls: ${enable_vpc_sc:-false}"
echo ""
echo "Next steps:"
echo "  1. The tenant user can now run: ./scripts/user-foundation-install.sh"
echo "  2. Then create workstations with: ./scripts/user-create-workstation.sh"
echo "  3. To set up CI/CD for custom images, see: docs/contributing/image-authoring-guide.md"

