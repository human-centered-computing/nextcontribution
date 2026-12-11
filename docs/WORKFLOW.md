# NextContribution · Evidence-based attribution and correction

[English](WORKFLOW.md) · [Türkçe](WORKFLOW.tr.md) · [Module page](../README.md)

Documented executable local candidate. Records human and AI-assisted work with independent review; production and independent cryptographic proof verification are not claimed.

![Workflow and stop condition](../assets/workflow.en.svg)

## Algorithm

1. **Register the work and its revision.** Link the project, activity and exact evidence reference. Separate original authors, maintainers, reviewers and AI-assisted contributors.
2. **Separate effort, output and impact.** Do not award credit by upload identity, commit count or unreviewed telemetry. Label the different evidence types and uncertainty.
3. **Independently review attribution.** An authorized independent reviewer checks attributable work and accepts, returns or flags contested claims. An ingestion credential cannot approve.
4. **Dispute or append a correction.** Let the contributor inspect and contest. Record a reviewed correction as an appended event; retain the original record.
5. **Publish only an approved summary.** Limit summary to information authorized for publication. Optional integrity anchoring is not proof of authorship or benefit and contains no person scores.

## Stop conditions

Unreviewed claims remain unverified. Never publish private snapshots, personal data or scores automatically.

## Proposed acceptance checks

- Uploader and named author are treated separately.
- The ingestion identity cannot approve an attribution claim.
- A correction is linked to its prior record without overwriting it.

This documentation change is not evidence of a new runtime test or deployment.

## Sources and scope

- Reviewed `main` commit: `deaa915573ce5a8c6efbeec4d89749f7796b3a80`.
- [ARCHITECTURE.md](ARCHITECTURE.md)
- [RELEASE-0.2.0-rc.1.md](RELEASE-0.2.0-rc.1.md)
