#!/bin/bash
set -euo pipefail

echo "=================================================="
echo "  🔐 Starting Secure Model Gateway"
echo "  URL   : http://127.0.0.1:8080"
echo "  Upstream model URL is read from MODEL_BASE_URL"
echo "=================================================="
echo ""

uvicorn secure_gateway:app \
  --host 127.0.0.1 \
  --port 8080 \
  --proxy-headers \
  --forwarded-allow-ips="127.0.0.1"
