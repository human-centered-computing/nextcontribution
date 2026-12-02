#!/usr/bin/env bash
set -euo pipefail
source_dir="$(cd "${1:?Pass the private binding directory}" && pwd)"
volume="${NEXTCONTRIBUTION_LEDGER_CREDENTIALS_VOLUME:-hcc-nextcontribution_nextledger_credentials}"
image="${NEXTCONTRIBUTION_IMAGE:-hcc/nextcontribution:harran-local}"
for file in source.pk8 binding.json nodes.json node0.token node1.token node2.token node3.token; do
  test -f "$source_dir/$file"
done
docker volume create "$volume" >/dev/null
docker run --rm --network none --user 0:0 --entrypoint /bin/sh \
  -v "$source_dir:/input:ro" -v "$volume:/credentials" "$image" -ec '
    if [ -f /credentials/source.pk8 ]; then cmp /input/source.pk8 /credentials/source.pk8; fi
    if [ -f /credentials/binding.json ]; then cmp /input/binding.json /credentials/binding.json; fi
    cp /input/source.pk8 /input/binding.json /input/nodes.json /input/node0.token /input/node1.token /input/node2.token /input/node3.token /credentials/
    chown -R 10003:10003 /credentials
    chmod 700 /credentials
    chmod 600 /credentials/*
  '
echo 'Source credentials installed read-only for the NextContribution runtime; administrator key excluded.'
