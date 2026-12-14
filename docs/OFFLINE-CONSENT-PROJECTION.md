# Offline consent projection prototype

This pure Java building block models separate affirmative decisions for source
institution display and a minimal cross-institution display. It is not wired to
Spring, existing records, accounts, any permission registry, or a transport.

- Source display is denied by default without a current affirmative internal
  consent bound to the source and record.
- A cross-institution display requires the internal decision plus a distinct
  affirmative external consent for the participating institution network and the
  exact closed display shape. The recipient must be a different verified
  participant. The shape contains only a category and human/AI-assisted type.
  It excludes names, contact data, evidence, project IDs and free text. A routed
  message adds opaque institution identifiers, a recipient-specific opaque share
  ID and revision; none is shown as attribution content by this prototype.
- The recipient accepts state only for its own address and for the separately
  verified sender in a fixture membership snapshot. Duplicate or stale
  revisions are no-ops. Withdrawal drops display and keeps a revision
  tombstone, even if it arrives before the original message. A withdrawn share
  ID is terminal; a new lifecycle needs a separately authorized fresh share ID.

Issuing share IDs, proving consent identity and authorization, trusted recipient
registry validation, real delivery (including withdrawals after membership
changes), durable replay/withdrawal state, audit, deletion, and release policies
remain out of scope. This is volatile in-memory state, not a crash-safe privacy
guarantee. Do not deploy it or treat it as approval to share externally. The
examples use three neutral fixtures, not actual institutional membership.
