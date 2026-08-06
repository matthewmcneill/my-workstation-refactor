#!/bin/bash
set -euo pipefail

show_help() {
    echo "Usage: $0 [OPTIONS]"
    echo ""
    echo "Options:"
    echo "  -h, --help               Show this help message"
    echo "  --skip-cicd              Skip CI/CD setup, just build the image manually"
    echo "  --base-image <IMAGE_URL> Base image URL"
    echo "  --project <PROJECT_ID>   GCP Project ID"
    echo "  --region <REGION>        GCP Region (default: europe-west2)"
    echo "  --local-docker           Build using local Docker instead of Cloud Build"
    echo ""
}

SKIP_CICD=false
LOCAL_DOCKER=false
OPT_BASE_IMAGE=""
OPT_PROJECT=""
OPT_REGION="europe-west2"

while [[ "$#" -gt 0 ]]; do
    case $1 in
        -h|--help) show_help; exit 0 ;;
        --skip-cicd) SKIP_CICD=true ;;
        --local-docker) LOCAL_DOCKER=true ;;
        --base-image) OPT_BASE_IMAGE="$2"; shift ;;
        --project) OPT_PROJECT="$2"; shift ;;
        --region) OPT_REGION="$2"; shift ;;
        *) echo "Unknown parameter passed: $1"; show_help; exit 1 ;;
    esac
    shift
done

PROJECT_ID="${OPT_PROJECT:-$(gcloud config get-value project 2>/dev/null || true)}"
if [ -z "$PROJECT_ID" ]; then
    echo "Error: Project ID is required. Use --project."
    exit 1
fi

REGION="$OPT_REGION"
REPO="workstation-images"

BASE_IMAGE="${OPT_BASE_IMAGE:-${REGION}-docker.pkg.dev/${PROJECT_ID}/${REPO}/ce-workstation:latest}"
IMAGE_URL="${REGION}-docker.pkg.dev/${PROJECT_ID}/${REPO}/claude-workstation:latest"

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

if [ "$LOCAL_DOCKER" = true ]; then
    echo "Building locally with Docker..."
    docker build -t "$IMAGE_URL" --build-arg "BASE_IMAGE=$BASE_IMAGE" -f image/Dockerfile image/
    echo "Pushing image..."
    docker push "$IMAGE_URL"
else
    echo "Building with Cloud Build..."
    gcloud builds submit image/ \
        --config=image/cloudbuild.yaml \
        --substitutions="_BASE_IMAGE=$BASE_IMAGE,_IMAGE_URL=$IMAGE_URL" \
        --service-account="projects/$PROJECT_ID/serviceAccounts/my-workstation-cloudbuild-sa@${PROJECT_ID}.iam.gserviceaccount.com" \
        --project="$PROJECT_ID" \
        --region="$REGION"
fi

echo "Done."
