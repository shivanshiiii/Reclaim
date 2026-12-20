#!/usr/bin/env bash
set -euo pipefail
# Execute from project root. Encrypt and upload backups separately; restrict directory access.
umask 077
mkdir -p backups
docker compose exec -T postgres pg_dump -U reclaim -d reclaim -Fc > "backups/reclaim-$(date -u +%Y%m%dT%H%M%SZ).dump"
