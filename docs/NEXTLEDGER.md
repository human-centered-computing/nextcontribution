# NextContribution → NextLedger local integration

Date: 2026-12-02. Optional adapter; standalone default remains disabled. This is a local synthetic
pilot, not independent institutional or production security acceptance.

## Behavior

A new contribution, recorded review or correction/appeal now commits its source changes and a
versioned snapshot/nonce/outbox entry in the **same PostgreSQL transaction**. Historical rows
are not automatically backfilled. Source records, actor identities, review rationale, exact
snapshot bytes, random nonces and the mapping to chain events remain off-chain in NextContribution.
The chain receives only a random opaque event ID, registered application ID, randomized SHA-256
commitment, source signature and optional preceding transaction ID.

A worker signs the exact canonical NextLedger v1 envelope with the dedicated NextContribution
Ed25519 key. It tries four configured independent node APIs with distinct private node credentials.
It does not possess the chain administrator key or derive new source snapshots/nonces on retry.
A pending predecessor must commit before its correction can be submitted as `revise`; old receipts
remain unchanged. A blocked predecessor does not starve other eligible contributions.

Node acceptance means SUBMITTED/PENDING, not finality. COMMITTED is recorded only after the
node's committed response matches the exact source chain, application, event, kind, commitment,
predecessor and payload digest. Nonmatching/rejected receipts receive no transaction credit.
Unavailability leaves a stable durable retry item. Source and node restarts cannot change its
event/commitment or manufacture another contribution. New conflicting source event replays
return 409; legacy pre-migration records have no stored request digest and keep legacy deduplication.

## API

- Existing contribution responses add `ledgerAnchors`, including snapshot number, opaque event,
  pending/committed/rejected status, commitment and returned receipt/transaction ID.
- `GET /api/v1/contributions/{id}/ledger` returns anchor history and current-source integrity.
  `currentSnapshotMatches` compares the current semantic source snapshot using its stored nonce;
  `integrityAnchored` additionally requires the newest anchor to be COMMITTED.
- `GET /api/v1/status` discloses whether the adapter is enabled. Every proof flag remains false:
  receipts are compared with locally trusted node responses, not independently verified against
  signed header/result proofs.
- A chain receipt never changes `verificationStatus`, human benefit status or scoring policy.
  DECLARED_UNVERIFIED attribution remains unverified even when its commitment is committed.

The institution deployment now verifies NextID JWTs and exact operation roles; see
[the current authentication and scope boundary](ARCHITECTURE.md). Standalone declared-identity
mode remains explicitly local. Historical claims are preserved and not retroactively verified.
NextLife's read-only NextLedger dashboard shows source names and aggregate transaction counts;
the contribution registry itself requires its own authenticated API permissions.

## Setup

Use an already authorized local synthetic NextLedger runtime. Build the NextContribution image
before installing credentials. From this repository:

```sh
python3 scripts/prepare-nextledger.py --ledger-source /absolute/nextledger --ledger-runtime /absolute/nextledger/deploy/local/.runtime --output .runtime/ledger
bash scripts/install-ledger-credentials.sh .runtime/ledger
```

The operator helper executes in NextLedger's Go module, creates a dedicated PKCS#8 application
key and submits an administrator-signed registration **once**. The administrator key is read only
by this local setup helper and is never copied into the source service. Existing registration/key
files are retained for safe retry; contradictory/incomplete bindings fail instead of overwriting.
All generated files are ignored by Git and excluded from Docker build contexts.

NextConfig mounts a mode-restricted named credentials volume read-only at `/run/nextledger` for
UID 10003. It holds only source.pk8, binding.json, nodes.json and per-node relay tokens. Deployment
uses `NEXTCONTRIBUTION_LEDGER_ENABLED=true`; default false preserves the disconnected service.
No global identity/cloud credentials or source chain administrator key are mounted into the service.
Keys, queue data and private source snapshots require restricted backups and retention policies.
The pilot does not implement key revocation/rotation or large-log storage scaling.

## Actual local validation

- Six Java tests passed, including five new integration regressions: signature verification,
  off-chain-only source content, transactional rollback/outbox, replay deduplication, recovery
  from unavailability, linked corrections, changed-source detection and forged receipt rejection.
- Java 21 Docker build passed; V2 migration retains all earlier source rows.
- **19 live source/chain checks passed** on the existing real four-node local testnet: record,
  replay/conflict, correction, no false finality at two validators, source service restart with
  pending outbox recovery, quorum recovery and identical receipt commitments on all four nodes.
- Existing **11 records were fingerprint-compared before/after and remained unchanged**. Two
  explicitly synthetic acceptance contributions were added; three source snapshots committed
  (initial, linked correction, outage/recovery example). No historical backfill was performed.
- NextLedger's source summary/dashboard query passed its seven Go race tests and go vet; it
  displays `nextcontribution` and aggregate committed chain transaction totals.

The prior sample source remains on the same chain. All four validators are still on one host;
this does not establish independent institutional fault domains, source truth or human benefit.
Rollback restores the saved source image/configuration; preserve the additive V2 tables, keys and
queue. Never delete the database volume or regenerate validator signing homes as rollback.
