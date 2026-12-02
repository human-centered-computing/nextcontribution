# NextContribution Local Attribution Pilot (NCT-A01)

- Contract version: `nct-v1-pilot`
- Mode: `OFF_CHAIN_POSTGRES_REGISTRY_VISIBILITY_BEFORE_SCORING_NO_NUMERICAL_SCORES`
- Status: Local synthetic pilot implementing the NCT-A01 three-part visibility model (Effort, Contribution, Human Benefit), uploader vs contributor separation, human–AI work division, idempotent deduplication, independent human review (prohibiting self-review and AI review), and correction/appeal history.

## Local verification
```bash
mvn -B test
```

## NextLedger adapter — 2026-12-02

Implemented and tested locally: [atomic source outbox, signing, linked correction and restart recovery](docs/NEXTLEDGER.md). Source registration and chain integrity do not change attribution verification or scoring.
