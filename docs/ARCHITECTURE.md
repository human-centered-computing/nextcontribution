# NextContribution 0.2.0-rc.1 architecture

This is an executable local release candidate, not a production authorization or a scoring system.
Original framework material, migrations and existing contribution records are preserved.

## Runtime

NextLife's shared Angular shell (the same shell used by NextLog) → NextID authorization code / S256 PKCE → signed JWT → Spring Boot API → PostgreSQL / Flyway.
The portal loads the native NextContribution page inside its existing sidebar, topbar, institution
branding, language selector and authentication guards. Its current NextLife token includes the
`nextcontribution-api` audience; no second sign-in button is required. The independent UI at
loopback port 8217 uses the same shell with `nextcontribution-web`. The minimal API-hosted UI
at 8211 also redirects automatically to NextID and refreshes tokens in memory.
No passwords or access/refresh tokens are stored in localStorage. The shared shell owns token
refresh and logout; an active NextID session supplies SSO across clients. No identity is copied
from an unverified browser profile or request body.

The API verifies signature, issuer, expiry and audience. Human mutation identities must match the
signed subject and an allowed human web client (`nextlife-web` / `nextcontribution-web`). Exact
realm permissions control institution-wide operations: `nextcontribution.view`, `.create`,
`.update`, `.review`. Reviewer permission does not waive the prohibition on self-review.
Correction requests require a contributor/uploader identity or independent reviewer permission.
These roles do not implement project membership or cross-institution sharing.

NextDeveloper sends attribution envelopes with a separate, mounted ingestion-only credential.
That credential cannot list, read, review or amend contributions and never grants human authorship.
It is distinct from the source's Ed25519 ledger key. The factory's existing fallback receipt
behavior is retained; failed delivery is not an exactly-once guarantee.

## Attribution and state

The uploader and actual contributor segments are separate. Human/AI actor counts and work-segment
counts describe declarations, not effort percentages, verified legal authorship or personal worth.
Effort (input), contribution (output), and human benefit (outcome) remain separate. Benefit evidence
status is a declaration; an attribution review does not establish observed human benefit.
Source event IDs deduplicate identical new requests and reject conflicting payloads. Historical
rows without request digests retain their earlier deduplication behavior.
Independent human review records a rationale. Corrections and appeals append history and preserve
the original declaration. Review/correction writes lock the parent row before changing state.
Old claimed actor aliases are retained; identity migration requires reviewed alias mappings.
There is no hard-delete endpoint or numerical person scoring.

## Ledger boundary

See [NextLedger protocol and operations](NEXTLEDGER.md). A transactionally written durable outbox
holds randomized snapshot commitments. The worker signs and retries record/revise transactions;
linked revisions retain previous receipts. Private content, snapshots, nonces and source secrets
stay off-chain. Historic records are not automatically backfilled. Local trusted-node receipts
are checked against the signed payload; independent cryptographic inclusion/execution proofs
are not implemented. A COMMITTED snapshot never upgrades attribution or benefit verification.

## Deployment and limits

The Harran configuration lives in the independent nextconfig repository. Images run locally,
source/API and UI ports bind only to loopback, and only the authenticated API is proxied through
NextLife. Existing database and validator volumes must be retained. Four validators currently
share one machine; this is synthetic local resilience testing, not independent institutions.
Production work includes reviewed project/retention policy, bounded pagination, alias migration,
external security review, independent chain proofs and credential rotation/revocation operations.
