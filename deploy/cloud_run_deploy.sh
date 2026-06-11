#!/usr/bin/env bash
set -euo pipefail

# Required env vars:
# PROJECT_ID, REGION, SERVICE_NAME, REPO_NAME, IMAGE_NAME, CLOUDSQL_INSTANCE
# Optional env vars:
# GEMINI_API_KEY, GEMINI_MODEL

: "${PROJECT_ID:?PROJECT_ID is required}"
: "${REGION:?REGION is required}"
: "${SERVICE_NAME:?SERVICE_NAME is required}"
: "${REPO_NAME:?REPO_NAME is required}"
: "${IMAGE_NAME:?IMAGE_NAME is required}"
: "${CLOUDSQL_INSTANCE:?CLOUDSQL_INSTANCE is required (project:region:instance)}"

IMAGE_URI="${REGION}-docker.pkg.dev/${PROJECT_ID}/${REPO_NAME}/${IMAGE_NAME}:$(date +%Y%m%d-%H%M%S)"

gcloud auth configure-docker "${REGION}-docker.pkg.dev" --quiet || true
docker build -t "${IMAGE_URI}" .
docker push "${IMAGE_URI}"

DB_USER="${DB_USER:-appuser}"
DB_PASS="${DB_PASS:-changeme}"
DB_NAME="${DB_NAME:-workouts}"
DATABASE_URL="postgresql+psycopg://${DB_USER}:${DB_PASS}@/"${DB_NAME}"?host=/cloudsql/${CLOUDSQL_INSTANCE}"

gcloud run deploy "${SERVICE_NAME}" \
  --project "${PROJECT_ID}" \
  --region "${REGION}" \
  --platform managed \
  --allow-unauthenticated \
  --port 8080 \
  --image "${IMAGE_URI}" \
  --add-cloudsql-instances "${CLOUDSQL_INSTANCE}" \
  --min-instances 0 \
  --max-instances 10 \
  --set-env-vars "DATABASE_URL=${DATABASE_URL},GEMINI_MODEL=${GEMINI_MODEL:-gemini-2.0-flash}" \
  --set-secrets "GEMINI_API_KEY=GEMINI_API_KEY:latest"

echo "Deployed ${SERVICE_NAME} with image ${IMAGE_URI}"
