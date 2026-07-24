#!/bin/bash
set -euo pipefail

show_help() {
    echo "Usage: $0 [OPTIONS]"
    echo ""
    echo "Sets up CI/CD automation (Cloud Build trigger + weekly scheduler) and then"
    echo "triggers the initial Antigravity Workstation image build through the pipeline."
    echo ""
    echo "By default, CI/CD is configured first, and the image build is triggered via"
    echo "the Cloud Build trigger. Use --skip-cicd to perform a manual build without"
    echo "CI/CD setup."
    echo ""
    echo "Options:"
    echo "  -h, --help               Show this help message"
    echo "  --skip-cicd              Manual build only — skip CI/CD automation and"
    echo "                           build directly via gcloud builds submit"
    echo "  --auto-approve           Skip interactive confirmation prompts"
    echo "  --dry-run                Validate without mutating (plan instead of apply, skip destructive commands)"
    echo "  --project <PROJECT_ID>   GCP Project ID (default: auto-detect)"
    echo "  --region <REGION>        GCP Region (default: auto-detect or europe-west2)"
    echo "  --github-app-id <ID>     GitHub App Installation ID (required for CI/CD setup)"
    echo "  --github-repo <URL>      GitHub Repository URL (default: auto-detect from git origin)"
    echo "  --github-branch <BRANCH> Branch to trigger builds on (default: main)"
    echo ""
    echo "Examples:"
    echo "  # Interactive mode (CI/CD setup + triggered build)"
    echo "  $0"
    echo ""
    echo "  # Manual image build only (no CI/CD)"
    echo "  $0 --skip-cicd --project my-project --region europe-west2 --auto-approve"
    echo ""
    echo "  # Full CI/CD setup + triggered build (headless)"
    echo "  $0 --project my-project --region europe-west2 --github-app-id 12345678 --github-repo https://github.com/my-org/my-repo --github-branch main --auto-approve"
    echo ""
}

SKIP_CICD=false
AUTO_APPROVE=false
DRY_RUN=false
OPT_PROJECT=""
OPT_REGION=""
OPT_GITHUB_APP_ID=""
OPT_GITHUB_REPO=""
OPT_GITHUB_BRANCH=""

while [[ "$#" -gt 0 ]]; do
    case $1 in
        -h|--help) show_help; exit 0 ;;
        --skip-cicd) SKIP_CICD=true ;;
        --auto-approve) AUTO_APPROVE=true ;;
        --dry-run) DRY_RUN=true ;;
        --project) OPT_PROJECT="$2"; shift ;;
        --region) OPT_REGION="$2"; shift ;;
        --github-app-id) OPT_GITHUB_APP_ID="$2"; shift ;;
        --github-repo) OPT_GITHUB_REPO="$2"; shift ;;
        --github-branch) OPT_GITHUB_BRANCH="$2"; shift ;;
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

echo "=== Antigravity Workstation Image — Build & CI/CD Setup ==="

# Dependency check
command -v gcloud >/dev/null 2>&1 || { echo >&2 "Error: gcloud CLI is required but not installed. Please install the Google Cloud SDK."; exit 1; }

# Step 1: Parameter Gathering
def_project_id="${DEVSHELL_PROJECT_ID:-${GOOGLE_CLOUD_PROJECT:-}}"
if [ -z "$def_project_id" ]; then
    def_project_id=$(gcloud config get-value project 2>/dev/null | grep -v '(unset)' || echo "")
fi
if [ -n "$OPT_PROJECT" ]; then
    project_id="$OPT_PROJECT"
else
    if [ "$AUTO_APPROVE" = true ] && [ -n "${def_project_id}" ]; then
        project_id="${def_project_id}"
    elif [ -n "${def_project_id}" ]; then
        read -rp "Enter GCP Project ID [${def_project_id}]: " project_id
        project_id="${project_id:-$def_project_id}"
    else
        read -rp "Enter GCP Project ID: " project_id
    fi
fi

if [ -z "${project_id}" ]; then
    echo "❌ Error: Project ID is required."
    exit 1
fi

# Region detection: foundation tfvars → gcloud config → default
def_region=""
foundation_tfvars="$(dirname "$0")/../../terraform/user-foundation/terraform.tfvars"
if [ -f "$foundation_tfvars" ]; then
    def_region=$(grep '^region' "$foundation_tfvars" | cut -d '"' -f 2 | tr -d ' ' || echo "")
fi
if [ -z "$def_region" ]; then
    def_region=$(gcloud config get-value compute/region 2>/dev/null | grep -v '(unset)' || echo "")
fi
def_region="${def_region:-europe-west2}"
if [ -n "$OPT_REGION" ]; then
    region="$OPT_REGION"
elif [ "$AUTO_APPROVE" = true ] && [ -n "${def_region}" ]; then
    region="${def_region}"
else
    read -rp "Enter Region [${def_region}]: " region
    region="${region:-$def_region}"
fi

# Re-sync foundation state from GCS if needed (e.g. fresh clone after Cloud Shell wipe)
foundation_dir="$(dirname "$0")/../../terraform/user-foundation"
foundation_bucket="${project_id}-foundation-tfstate"
if [ ! -d "$foundation_dir/.terraform" ]; then
    if gcloud storage buckets describe "gs://${foundation_bucket}" >/dev/null 2>&1; then
        echo "📦 Foundation state found in gs://${foundation_bucket} but local .terraform/ is missing."
        if [ "$AUTO_APPROVE" = true ]; then
            resync="Y"
        else
            read -rp "Re-sync foundation state from GCS? [Y/n]: " resync
        fi
        if [[ "${resync:-Y}" =~ ^[Yy]$ ]]; then
            echo "Re-initializing foundation terraform..."
            (cd "$foundation_dir" && terraform init -backend-config="bucket=${foundation_bucket}" -input=false >/dev/null 2>&1) \
                && echo "✅ Foundation state re-synced." \
                || echo "⚠️  Could not re-sync foundation state. Using convention defaults."
        fi
    fi
fi

# Auto-detect artifact registry name from foundation terraform output
artifact_registry_name=""
if [ -d "$foundation_dir/.terraform" ]; then
    artifact_registry_name=$(cd "$foundation_dir" && terraform output -raw artifact_registry_name 2>/dev/null || echo "")
fi
artifact_registry_name="${artifact_registry_name:-workstation-images}"
image_name="antigravity-workstation"

current_user_email=$(gcloud config get-value account 2>/dev/null || echo "")
if [ -z "${current_user_email}" ]; then
    echo "❌ Error: Could not determine active gcloud account identity."
    exit 1
fi
validate_argolis_email "${current_user_email}"

# Step 2: Verify Prerequisites
echo "Verifying prerequisites..."

if ! gcloud artifacts repositories describe "${artifact_registry_name}" --project="${project_id}" --location="${region}" &>/dev/null; then
    echo "❌ Artifact Registry repository '${artifact_registry_name}' does not exist in project '${project_id}' at location '${region}'."
    echo "   Please ensure Phase 2 (user-foundation) has been executed."
    exit 1
fi
echo "  ✅ Artifact Registry repository '${artifact_registry_name}' verified."

cb_sa="my-workstation-cloudbuild-sa@${project_id}.iam.gserviceaccount.com"
if ! gcloud iam service-accounts describe "${cb_sa}" --project="${project_id}" &>/dev/null; then
    echo "❌ Cloud Build Service Account '${cb_sa}' does not exist in project '${project_id}'."
    echo "   Please ensure Phase 1 (admin-bootstrap) has been executed."
    exit 1
fi
echo "  ✅ Cloud Build service account verified."

if [ "$SKIP_CICD" = false ]; then
    pat_version=$(gcloud secrets versions list github-pat-secret --project="${project_id}" --limit=1 --format="value(name)" 2>/dev/null || echo "")
    if [ -z "${pat_version}" ]; then
        echo "❌ No GitHub PAT configured. Run the command shown at the end of admin-install.sh to add your token."
        exit 1
    fi
    echo "  ✅ GitHub PAT secret verified."
fi

if [ "$AUTO_APPROVE" = false ]; then
    if [ "$SKIP_CICD" = true ]; then
        read -rp "Proceed with manual image build (no CI/CD)? [Y/n]: " confirm
    else
        read -rp "Proceed with CI/CD setup and triggered image build? [Y/n]: " confirm
    fi
    if [[ "${confirm:-Y}" =~ ^[Nn]$ ]]; then
        echo "Aborted."
        exit 0
    fi
fi

# Compute common variables used by both build paths
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"
IMAGE_URI="${region}-docker.pkg.dev/${project_id}/${artifact_registry_name}/${image_name}"
SHORT_SHA=$(git -C "${REPO_ROOT}" rev-parse --short HEAD 2>/dev/null || echo "manual")

# Step 3: CI/CD Setup (skip if --skip-cicd)
if [ "$SKIP_CICD" = false ]; then
    echo ""
    echo "--- Setting up CI/CD automation ---"

    if [ -n "$OPT_GITHUB_APP_ID" ]; then
        github_app_installation_id="$OPT_GITHUB_APP_ID"
    elif [ "$AUTO_APPROVE" = true ]; then
        github_app_installation_id=""
    else
        read -rp "Enter GitHub App Installation ID: " github_app_installation_id
    fi
    if [ -z "${github_app_installation_id}" ]; then
        echo "❌ Error: GitHub App Installation ID is required for CI/CD setup."
        exit 1
    fi

    detected_repo_url=$(git remote get-url origin 2>/dev/null || echo "")
    if [ -n "$OPT_GITHUB_REPO" ]; then
        github_repository_url="$OPT_GITHUB_REPO"
    elif [ "$AUTO_APPROVE" = true ] && [ -n "${detected_repo_url}" ]; then
        github_repository_url="${detected_repo_url}"
    else
        if [ -n "${detected_repo_url}" ]; then
            read -rp "Enter GitHub Repository URL [${detected_repo_url}]: " github_repository_url
            github_repository_url="${github_repository_url:-$detected_repo_url}"
        else
            read -rp "Enter GitHub Repository URL: " github_repository_url
        fi
    fi

    if [ -z "${github_repository_url}" ]; then
        echo "❌ Error: GitHub Repository URL is required for CI/CD setup."
        exit 1
    fi

    if [ -n "$OPT_GITHUB_BRANCH" ]; then
        github_branch="$OPT_GITHUB_BRANCH"
    elif [ "$AUTO_APPROVE" = true ]; then
        github_branch="main"
    else
        read -rp "Enter branch to trigger builds on [main]: " github_branch
        github_branch="${github_branch:-main}"
    fi

    CONNECTION_NAME="antigravity-workstation-github-conn"
    if gcloud builds connections describe "${CONNECTION_NAME}" --region="${region}" --project="${project_id}" &>/dev/null; then
        echo "GitHub connection '${CONNECTION_NAME}' already exists, skipping."
    else
        if [ "$DRY_RUN" = true ]; then
            echo "[DRY-RUN] Would run: gcloud builds connections create github ${CONNECTION_NAME} --region=${region} --app-installation-id=${github_app_installation_id} --pat-secret-version=projects/${project_id}/secrets/github-pat-secret/versions/latest --project=${project_id}"
        else
            echo "Creating GitHub connection..."
            gcloud builds connections create github "${CONNECTION_NAME}" \
              --region="${region}" \
              --app-installation-id="${github_app_installation_id}" \
              --pat-secret-version="projects/${project_id}/secrets/github-pat-secret/versions/latest" \
              --project="${project_id}"
        fi
    fi

    REPO_LINK_NAME="antigravity-workstation-repo"
    if gcloud builds repositories describe "${REPO_LINK_NAME}" --connection="${CONNECTION_NAME}" --region="${region}" --project="${project_id}" &>/dev/null; then
        echo "Repository link '${REPO_LINK_NAME}' already exists, skipping."
    else
        if [ "$DRY_RUN" = true ]; then
            echo "[DRY-RUN] Would run: gcloud builds repositories create ${REPO_LINK_NAME} --connection=${CONNECTION_NAME} --region=${region} --remote-uri=${github_repository_url} --project=${project_id}"
        else
            echo "Linking GitHub repository..."
            gcloud builds repositories create "${REPO_LINK_NAME}" \
              --connection="${CONNECTION_NAME}" \
              --region="${region}" \
              --remote-uri="${github_repository_url}" \
              --project="${project_id}"
        fi
    fi

    TRIGGER_NAME="antigravity-workstation-build"
    if gcloud builds triggers describe "${TRIGGER_NAME}" --region="${region}" --project="${project_id}" &>/dev/null; then
        echo "Build trigger '${TRIGGER_NAME}' already exists, skipping."
    else
        if [ "$DRY_RUN" = true ]; then
            echo "[DRY-RUN] Would run: gcloud builds triggers create github ${TRIGGER_NAME} --region=${region} --repository=projects/${project_id}/locations/${region}/connections/${CONNECTION_NAME}/repositories/${REPO_LINK_NAME} --branch-pattern=^${github_branch}$ --build-config=custom-images/antigravity-workstation/image/cloudbuild.yaml --service-account=projects/${project_id}/serviceAccounts/my-workstation-cloudbuild-sa@${project_id}.iam.gserviceaccount.com --substitutions=_IMAGE_NAME=${IMAGE_URI} --project=${project_id}"
        else
            echo "Creating Cloud Build trigger..."
            gcloud builds triggers create github "${TRIGGER_NAME}" \
              --region="${region}" \
              --repository="projects/${project_id}/locations/${region}/connections/${CONNECTION_NAME}/repositories/${REPO_LINK_NAME}" \
              --branch-pattern="^${github_branch}$" \
              --build-config="custom-images/antigravity-workstation/image/cloudbuild.yaml" \
              --service-account="projects/${project_id}/serviceAccounts/my-workstation-cloudbuild-sa@${project_id}.iam.gserviceaccount.com" \
              --substitutions="_IMAGE_NAME=${IMAGE_URI}" \
              --project="${project_id}"
        fi
    fi

    SCHEDULER_NAME="antigravity-workstation-weekly-build"

    TRIGGER_ID=$(gcloud builds triggers describe "${TRIGGER_NAME}" --region="${region}" --project="${project_id}" --format="value(id)" 2>/dev/null || echo "dry-run-trigger-id")

    if gcloud scheduler jobs describe "${SCHEDULER_NAME}" --location="${region}" --project="${project_id}" &>/dev/null; then
        echo "Scheduler job '${SCHEDULER_NAME}' already exists, skipping."
    else
        if [ "$DRY_RUN" = true ]; then
            echo "[DRY-RUN] Would run: gcloud scheduler jobs create http ${SCHEDULER_NAME} --schedule=0 0 * * 0 --time-zone=Etc/UTC --uri=https://cloudbuild.googleapis.com/v1/projects/${project_id}/locations/${region}/triggers/${TRIGGER_ID}:run --http-method=POST --message-body={\"source\":{\"branchName\":\"${github_branch}\"}} --oauth-service-account-email=my-workstation-scheduler-sa@${project_id}.iam.gserviceaccount.com --location=${region} --project=${project_id}"
        else
            echo "Creating weekly build scheduler..."
            gcloud scheduler jobs create http "${SCHEDULER_NAME}" \
              --schedule="0 0 * * 0" \
              --time-zone="Etc/UTC" \
              --uri="https://cloudbuild.googleapis.com/v1/projects/${project_id}/locations/${region}/triggers/${TRIGGER_ID}:run" \
              --http-method="POST" \
              --message-body="{\"source\":{\"branchName\":\"${github_branch}\"}}" \
              --oauth-service-account-email="my-workstation-scheduler-sa@${project_id}.iam.gserviceaccount.com" \
              --location="${region}" \
              --project="${project_id}"
        fi
    fi

    echo "✅ CI/CD automation configured."
fi

# Step 4: Build Image
if [ "$SKIP_CICD" = false ]; then
    # CI/CD path: trigger the build via the Cloud Build trigger
    echo ""
    echo "--- Triggering image build via CI/CD pipeline ---"
    TRIGGER_NAME="antigravity-workstation-build"

    if [ "$DRY_RUN" = true ]; then
        echo "[DRY-RUN] Would run: gcloud builds triggers run ${TRIGGER_NAME} --region=${region} --branch=${github_branch} --project=${project_id}"
    else
        TRIGGER_ID=$(gcloud builds triggers describe "${TRIGGER_NAME}" --region="${region}" --project="${project_id}" --format="value(id)")
        gcloud builds triggers run "${TRIGGER_NAME}" \
          --region="${region}" \
          --branch="${github_branch}" \
          --project="${project_id}"

        echo "Build triggered via CI/CD pipeline. Waiting for completion..."
        # Get the latest build ID for this trigger
        sleep 5  # Brief pause for build to register
        BUILD_ID=$(gcloud builds list --project="${project_id}" --region="${region}" --filter="buildTriggerId=${TRIGGER_ID}" --limit=1 --format="value(id)")
        if [ -n "$BUILD_ID" ]; then
            echo "Build ID: ${BUILD_ID}"
            echo "Streaming build logs..."
            gcloud builds log "${BUILD_ID}" --project="${project_id}" --region="${region}" --stream 2>/dev/null || \
                echo "Note: Log streaming ended. Check build status in Cloud Console."
        else
            echo "⚠️  Could not determine build ID. Check Cloud Build console for status."
        fi
    fi
else
    # Manual build path: gcloud builds submit directly
    echo ""
    echo "--- Building image manually via gcloud builds submit ---"

    if [ "$DRY_RUN" = true ]; then
        echo "[DRY-RUN] Would run: gcloud builds submit ${REPO_ROOT} --config=custom-images/antigravity-workstation/image/cloudbuild.yaml --substitutions=_IMAGE_NAME=${IMAGE_URI},SHORT_SHA=${SHORT_SHA} --service-account=projects/${project_id}/serviceAccounts/my-workstation-cloudbuild-sa@${project_id}.iam.gserviceaccount.com --project=${project_id} --region=${region}"
    else
        echo "Building Antigravity Workstation image..."
        gcloud builds submit "${REPO_ROOT}" \
          --config="custom-images/antigravity-workstation/image/cloudbuild.yaml" \
          --substitutions="_IMAGE_NAME=${IMAGE_URI},SHORT_SHA=${SHORT_SHA}" \
          --service-account="projects/${project_id}/serviceAccounts/my-workstation-cloudbuild-sa@${project_id}.iam.gserviceaccount.com" \
          --project="${project_id}" \
          --region="${region}"
    fi
fi

echo "Verifying image in Artifact Registry..."
gcloud artifacts docker images list "${region}-docker.pkg.dev/${project_id}/${artifact_registry_name}" \
  --filter="package~antigravity-workstation" \
  --project="${project_id}" \
  --format="table(package,version,createTime)" \
  --limit=3

echo "✅ Image built and pushed: ${IMAGE_URI}:latest"

# Step 5: Summary
echo ""
echo "=== Setup Complete ==="
echo "✅ Image: ${IMAGE_URI}:latest"

if [ "$SKIP_CICD" = false ]; then
    echo "✅ Build trigger: ${TRIGGER_NAME} (triggers on push to ${github_branch})"
    echo "✅ Weekly rebuild: ${SCHEDULER_NAME} (Sundays at midnight UTC)"
fi

echo ""
echo "Next step: Run ./scripts/user-create-workstation.sh to create a workstation using this image."
