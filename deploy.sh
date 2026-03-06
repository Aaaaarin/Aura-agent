#!/bin/bash
gcloud run deploy aura-agent \
  --source . \
  --region us-central1 \
  --memory 1Gi \
  --port 8080 \
  --allow-unauthenticated \
  --set-env-vars GEMINI_API_KEY=$GEMINI_API_KEY
