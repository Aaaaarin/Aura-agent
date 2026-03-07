# ============================================================
# AURA — Cloud Run Deployment Script (PowerShell)
# Usage: .\deploy.ps1
# ============================================================

$ErrorActionPreference = "Stop"

$PROJECT_ID = "aura-safety-agent"
$REGION     = "us-central1"
$SERVICE    = "aura-agent"

# ── 1. Set the active GCP project ──────────────────────────
Write-Host "`n[AURA] Setting GCP project to $PROJECT_ID..." -ForegroundColor Cyan
gcloud config set project $PROJECT_ID

# ── 2. Commit and push all changes ─────────────────────────
Write-Host "`n[AURA] Committing and pushing to GitHub..." -ForegroundColor Cyan
git add -A
git commit -m "fix: production Cloud Run deployment" 2>$null
git push origin main

# ── 3. Deploy to Cloud Run ──────────────────────────────────
Write-Host "`n[AURA] Deploying to Cloud Run..." -ForegroundColor Yellow
gcloud run deploy $SERVICE `
  --source . `
  --region $REGION `
  --memory 2Gi `
  --cpu 2 `
  --port 8080 `
  --allow-unauthenticated `
  --max-instances 3 `
  --min-instances 1 `
  --timeout 3600 `
  --session-affinity `
  --set-env-vars "GEMINI_API_KEY=$env:GEMINI_API_KEY"

# ── 4. Get service URL ──────────────────────────────────────
Write-Host "`n[AURA] Getting service URL..." -ForegroundColor Cyan
$SERVICE_URL = gcloud run services describe $SERVICE `
  --project $PROJECT_ID `
  --region $REGION `
  --format "value(status.url)"

Write-Host "`n============================================" -ForegroundColor Green
Write-Host "  AURA is LIVE at: $SERVICE_URL" -ForegroundColor Green
Write-Host "============================================`n" -ForegroundColor Green

# ── 5. Verify deployment ────────────────────────────────────
Write-Host "[AURA] Verifying HTTP endpoint..." -ForegroundColor Cyan
try {
    $response = Invoke-WebRequest -Uri $SERVICE_URL -UseBasicParsing -TimeoutSec 30
    Write-Host "  HTTP Status: $($response.StatusCode) - OK" -ForegroundColor Green
} catch {
    Write-Host "  HTTP check failed: $_" -ForegroundColor Red
}

Write-Host "`n[AURA] Deployment complete. Open the URL above in Chrome." -ForegroundColor Green
