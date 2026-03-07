#!/bin/bash
# AURA — Cloud Run Deployment Script
# Usage: bash deploy.sh

set -e

PROJECT_ID="aura-safety-agent"
REGION="us-central1"
SERVICE="aura-agent"

echo "[AURA] Deploying to Cloud Run..."

gcloud run deploy $SERVICE \
  --project $PROJECT_ID \
  --source . \
  --region $REGION \
  --memory 2Gi \
  --cpu 2 \
  --port 8080 \
  --allow-unauthenticated \
  --max-instances 3 \
  --min-instances 1 \
  --timeout 3600 \
  --session-affinity \
  --set-env-vars GEMINI_API_KEY=$GEMINI_API_KEY

echo ""
echo "[AURA] Deployment complete. Getting service URL..."
gcloud run services describe $SERVICE --project $PROJECT_ID --region $REGION --format "value(status.url)"
