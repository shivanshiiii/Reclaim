#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
[[ $# == 1 && "$1" =~ ^[A-Za-z0-9][A-Za-z0-9.-]+\.[A-Za-z]{2,}$ ]] || { echo "Usage: $0 public-domain.example"; exit 2; }
if [[ -e .env ]]; then echo '.env already exists; refusing to overwrite data keys. Review it manually.'; exit 1; fi
umask 077
secret(){ openssl rand -hex 32; }
{
  printf 'DOMAIN=%s\nPUBLIC_URL=https://%s\n' "$1" "$1"
  for k in DB_PASSWORD RABBIT_PASSWORD REDIS_PASSWORD MINIO_PASSWORD JWT_SECRET DATA_SECRET SERVICE_TOKEN; do printf '%s=%s\n' "$k" "$(secret)"; done
  printf 'COOKIE_SECURE=true\nENCODER_MODE=neural\nNEURAL_BUILD=true\n'
} > .env
echo 'Production .env created with mode 600. Retain an encrypted backup; do not commit it.'
