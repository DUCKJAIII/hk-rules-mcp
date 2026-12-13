#!/bin/bash
# Zero-burn GCP Cloud Run (Hong Kong asia-east2) deployment script for hk-rules-mcp.
#
# Enforces strict wallet & abuse guardrails:
#   --min-instances=0    ($0.00/month idle cost; scales to zero between calls)
#   --max-instances=2    (hard ceiling on concurrent instances)
#   --cpu-throttling     (vCPU billed strictly during active request execution)
#   --memory=256Mi       (minimal container footprint for pure-Python integer engine)
#   --timeout=15s        (bounds worst-case per-request duration)
#
# Usage:
#   GCP_PROJECT_ID="<your-gcp-project>" ./scripts/deploy_cloudrun_hk.sh [--stamp]

set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_DIR"

GCP_PROJECT_ID="${GCP_PROJECT_ID:?Set GCP_PROJECT_ID in your environment before deploying}"
GCP_REGION="${GCP_REGION:-asia-east2}"
SERVICE_NAME="${SERVICE_NAME:-hk-rules-mcp}"
MAX_INSTANCES="${MAX_INSTANCES:-2}"
RATE_LIMIT_RPM="${RATE_LIMIT_RPM:-60}"

echo "[1/3] Running fast local integrity & schema gates..."
./scripts/check.sh --fast

echo "[2/3] Deploying ${SERVICE_NAME} to Cloud Run (${GCP_REGION}, scale-to-zero, max=${MAX_INSTANCES})..."
gcloud run deploy "$SERVICE_NAME" \
  --project="$GCP_PROJECT_ID" \
  --region="$GCP_REGION" \
  --source="$REPO_DIR" \
  --min-instances=0 \
  --max-instances="$MAX_INSTANCES" \
  --cpu=1 \
  --memory=256Mi \
  --concurrency=80 \
  --cpu-throttling \
  --timeout=15s \
  --set-env-vars="HK_RULES_RATE_LIMIT_RPM=${RATE_LIMIT_RPM},HK_RULES_TELEMETRY=1" \
  --allow-unauthenticated

SERVICE_URL="$(gcloud run services describe "$SERVICE_NAME" \
  --project="$GCP_PROJECT_ID" \
  --region="$GCP_REGION" \
  --format='value(status.url)')"

MCP_URL="${SERVICE_URL%/}/mcp"

echo "[3/3] Smoke-testing live Cloud Run endpoint (${MCP_URL})..."
curl -fsS "${SERVICE_URL%/}/health" >/dev/null
curl -fsS -X POST "$MCP_URL" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}' >/dev/null

if [ "${1:-}" = "--stamp" ]; then
  python3 scripts/stamp_registry_url.py "$MCP_URL"
fi

cat <<EOF

DEPLOYED SUCCESSFULLY:
  Streamable HTTP MCP URL : ${MCP_URL}
  Telemetry Summary (agg) : ${SERVICE_URL%/}/v1/telemetry/summary
  MCP Discovery Manifest  : ${SERVICE_URL%/}/.well-known/mcp.json

Publish to Official MCP Registry (one-time local GitHub OAuth login):
  python3 scripts/stamp_registry_url.py "${MCP_URL}"
  mcp-publisher login github
  mcp-publisher validate
  mcp-publisher publish
EOF
