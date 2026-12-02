#!/usr/bin/env bash
# A single ingestion-only credential, distinct from ledger signing credentials.
set -euo pipefail
private_dir="${1:-.runtime/factory}"
mkdir -p "$private_dir"
chmod 700 "$private_dir"
if [[ ! -f "$private_dir/token" ]]; then
  (umask 077; openssl rand -hex 32 > "$private_dir/token")
fi
chmod 600 "$private_dir/token"
private_dir="$(cd "$private_dir" && pwd)"
volume=hcc-nextcontribution_factory_credentials
docker volume create "$volume" >/dev/null
docker run --rm --network none --user 0 --entrypoint sh \
  -v "$private_dir:/input:ro" -v "$volume:/credentials" postgres:17-alpine@sha256:f9cf3e1f0066f0eb0c48707d864f0ac5941e9ff454a072077d97a4d278d07d73 \
  -ec 'if [ -f /credentials/token ]; then cmp -s /input/token /credentials/token || { echo "Existing credential differs; explicit coordinated rotation required" >&2; exit 1; }; else cp /input/token /credentials/token; fi; chmod 555 /credentials; chmod 444 /credentials/token'
echo 'Factory ingestion credential installed; no ledger signing key shared.'
