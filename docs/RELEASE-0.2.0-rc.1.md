# 0.2.0-rc.1 — local release candidate

Implemented: human/AI contribution declarations; separate effort/output/benefit profiles;
immutable review/correction/appeal history; deduplication; dedicated factory ingestion;
NextID signature/issuer/audience/role enforcement; a four-language UI with Arabic RTL;
native NextLife/NextLog shared shell and SSO; source-to-NextLedger record/revise commitments.

## Local use

- Portal: `https://nextlife.harran.edu.tr/nextcontribution`
- Independent shared UI: `http://127.0.0.1:8217/`
- API and minimal independent UI: `http://127.0.0.1:8211/`

Use an existing NextID session. A new session follows the institution's normal login/MFA policy.
Access requires exact `nextcontribution.*` roles; no implicit grant to all users. The configured
institution administrator policy reconciles these named permissions without changing passwords/MFA.

In nextconfig, prepare pinned NextLife and NextContribution sources. Install distinct credentials:

```sh
bash scripts/install-factory-credential.sh .runtime/factory
# Ledger setup is described separately in docs/NEXTLEDGER.md.
```

Run this command from the product source. The external factory credential volume is shared only
by the factory sender and contribution API. The ledger credential volume is mounted only by
NextContribution. Build/deploy NextID institution-init, NextContribution UI/API and NextLife
UI/gateway using the institution configuration; keep all existing database/validator volumes.
Standalone `compose.yaml` is an explicitly local declared-identity pilot unless OIDC is enabled.
Never expose that unauthenticated mode publicly.

## Evidence

- `mvn -B verify`: 11 passing NextContribution tests, also executed in the Java 21 Docker build.
- NextLife shared frontend: production build; 76 passing tests including identity-bound payload,
  stable retry ID, exact permission, AI authorship and chain/attribution separation regressions.
- NextDeveloper: 35 passing tests; mounted credential sent only in a header, remote receipt and
  local duplicate suppression verified with a real HTTP test server.
- [22 live API/NextID/MFA/ledger/SSO acceptance checks](MODULE-ACCEPTANCE-2026-12-02.json) passed.
  Synthetic API and cross-client SSO checks used temporary synthetic users under existing MFA policy and removed afterward.
  Two labelled synthetic contribution fixtures remain for traceability.
- All 13 pre-module contribution records and existing review/correction rows were fingerprinted
  before/after deployment and were unchanged. No historical backfill or data deletion occurred.
- The earlier ledger rollout passed 19 outage/restart/quorum checks and seven Go race tests.

Reproduce the synthetic API acceptance (creates labelled fixtures and temporary users):

```sh
python3 scripts/check-module.py --bootstrap-env /absolute/path/to/NextID/.runtime/deployment.env
```

This helper is restricted to the local Harran test deployment. It requires the configured local
bootstrap administrator file, never prints secrets, follows normal code/PKCE/MFA and cleans up
only its own temporary users. It does not change existing users or weaken MFA.

## Known limits

This candidate is for local review. Project-level privacy/membership, independent chain proofs,
key revocation/rotation and production hardening remain open. All chain nodes share one host.
No authorship, benefit, financial value or production readiness is established by chain receipts.
