# Annual NextLifeCoin draft calculator

This offline calculation follows the annual NextContribution review, not the raw GitHub scan. The only qualifying work reference is an approved **literal `main`** change in a repository owned by [Human Centered Computing](https://github.com/human-centered-computing). Use the previous completed Europe/Istanbul calendar year (in 2027, evaluate 2026 from its opening midnight inclusive to the 2027 opening midnight exclusive).

## Private year-end workflow

1. In an authorized private environment, collect HCC main merges and direct main commits. Review the accepted change, main-entry date and actual role(s); do not count commits, reviews, or issues as extra work where already included. Reconcile incomplete coverage before finalizing the reviewed manifest. Use actual GitHub `merged_at` for merged PRs; a Git author timestamp on a direct commit may be a candidate signal but is not proof of when it reached main. Resolve that date before approving the row.
2. Group duplicate evidence into stable claim and evidence IDs. Record contribution weights and participant splits only after independent human verification. An approved human-benefit row may be corroborated outside GitHub but must trace back to an approved HCC main change. Use an observed benefit event date in the requested year, which may be later than the linked change; do not count forecasts. Keep underlying evidence and participant records private.
3. Freeze the approved manifest outside Git. Record the reconciled year-opening supply independently. Specify both pool shares in basis points, with a separate approval. **30/70 is a synthetic example, not an automatic production choice.**
4. For each closed year, run this command locally or from an authorized private **non-CI** scheduler. The runner must receive a separately approved manifest, not fabricate approvals from candidate rows. No schedule or production runner is activated by this change.

```sh
umask 077
python3 tools/annual_allocation.py \
  --approved "$HOME/.nextcontribution/approved-2026.json" \
  --output "$HOME/.nextcontribution/draft-2026.json"
```

This command requires Python 3.10+ with IANA timezone data. The CLI refuses live work in a CI environment, refuses files inside Git checkouts, and creates a new owner-only output (0600) without replacing an earlier draft. Run in an owner-controlled directory. Public GitHub Actions uses synthetic tests only. The source is suitable for a separately authorized private/local scheduler; do not place live manifests, outputs, or credentials in public repositories, logs, or artifacts.

## Reviewed manifest fields

- Top-level `schema` = `nextcontribution.approved-year.v1`, integer `year`, exact nonnegative decimal string `opening_supply` (up to 18 fractional digits), `policy`, and `records`.
- Policy: `effort_bps` and `human_benefit_bps` are positive integers totaling 10,000; `approval` names a distinct approved decision ID, reviewer, and timezone-aware `approved_at`.
- Each already approved assessment has `claim_id`, `evidence_id`, `axis` (`effort` or `human_benefit`), positive integer `points`, timezone-aware `observed_at`, `source`, `credits`, and its own independent `approval`. Claim IDs and evidence IDs must be unique **per axis**. A bundled effort claim is scored once; distinct benefits need independently verified nonduplicate evidence IDs.
- Source: `repository` (canonical HCC owner/name), `branch` (`main`), `kind` (`merged_pr` or `direct_commit`), `locator` (integer PR number or full commit revision respectively), full lowercase 40-character `revision`, and independently verified timezone-aware `main_at`. For effort, `observed_at` is the same instant as `main_at`. Human benefit may be measured later. For a merged PR, use the main merge/release commit represented by the reviewed source; a direct commit equal to that revision is rejected as another effort claim.
- Credits: a list of unique account handles (case-insensitive), each with integer `share_bps`, collectively summing to 10,000. Approval objects contain `id`, `reviewer`, and `approved_at`. The reviewed manifest must come from an authorized controller. The calculator validates schema, dates, consistency, and overlaps it can see; it does not prove authorship, reviewer identity, factual impact, Git ancestry, or that two different IDs represent different real work.

See [the synthetic test manifest](../tools/test_annual_allocation.py) for fully populated examples, including a one-PR/one-direct-commit overlap.

## Exact draft calculation

The annual pool is **exactly 10% of the approved opening remaining supply**. Effort and human-benefit scores are never combined into a single score. For each axis, divide each person's sum of approved attributed weights by the sum of all approved weights on that axis. Multiply that share by the axis pool; then add the resulting coin amounts. When either axis has no approved positive weight, no draft is generated and no pool is reassigned. Clearing this case requires an approved project rule.

The JSON draft contains both denominators, both annual pools, each person's separate shares and amounts, the policy approval ID and full pool reconciliation. Exact rational outputs use decimal-string numerator/denominator pairs so no value is rounded or lost by JSON number parsing. The results are **not authorization**, do not set operational rounding, and cannot issue or distribute any units. Authorize rounding and review all records separately before any future live step.
