# Previous-year HCC main-merge effort summary

This report covers **only effort evidence from pull requests that actually merged into the literal `main` branch** of accessible repositories in the Human Centered Computing organization within the previous completed Europe/Istanbul calendar year. In 2027, report 2026. A PR's opening date, closed-without-merge date, commit count, merge operator, and changes on other branches are not work units. Direct commits, review-only activity and issue records are outside this baseline. This is not an evaluation of usefulness, a point score, a coin calculation or an authorization.

## Run in a private environment

Use Python 3.10+, IANA timezone data and an already authenticated, read-only GitHub CLI for the collector. Confirm the private folder and authorized GitHub scope before use. This consumer reads the collector's `nextcontribution.github-main-effort-candidates.v1` from its **merged-PR-only** mode. Collector PR #10 and this normalizer are separate changes; both must be available on the selected checkout for the following.

```sh
umask 077
mkdir -p "$HOME/.nextcontribution"
python3 tools/github_effort.py --org human-centered-computing --merged-prs-only \
  --all-openers --year 2026 --output "$HOME/.nextcontribution/2026-main-merges.json"
python3 tools/annual_main_effort.py \
  --candidates "$HOME/.nextcontribution/2026-main-merges.json" \
  --output "$HOME/.nextcontribution/2026-effort-summary.json"
```

The annual candidate run belongs on 1 January (Istanbul) after the prior year closes. Run the 2026 example on or after 1 January 2027. The normalizer has no network access or output uploads and refuses live CLI work in CI. Public CI runs synthetic tests only. Connect the two commands using a separately authorized local/private runner and keep real files outside Git. This change does not enable a recurring production run or publish person-level records.

## How to read the private account count

- **One accepted task proxy:** One distinct observed HCC repository/PR key on `main` is one provisional unit. Repeated records do not count again. Conflicting records or two PRs with the same merge revision in one repository block the report until reconciled.
- **Account credit:** Everyone opens their own PR under their personal GitHub account. An accepted merge is assigned entirely to that PR opener's stable numeric GitHub account ID, with no manual split or approval required for this count. The merge operator is never credited just for merging. Account-level evidence does not independently prove who performed the work. Bot or unknown openers stay visibly unresolved and are not assigned to an account.
- **Denominator:** Divide each account's units by the total units credited to known personal GitHub accounts, not by the overall number of imported merges. Show unresolved units and repository gaps separately. An all-openers report describes only scanned repositories visible to current authentication; a single-login snapshot is explicitly marked **not** an organization denominator. No claim is made that deleted or inaccessible repositories were included.

The formula and file formats are exercised by [synthetic examples](../tools/test_annual_main_effort.py). No benefit weights, financial calculation, or allocation state is involved.

## Official effort share: private scores and repository weights

Omit `--repository-weights` to get only raw counts and diagnostic percentages. The report includes counts and unresolved accounts **by repository**. For a weighted result, both a trusted private score ledger and a private weight manifest are required. Provide the weight manifest for the completed year. This can be produced from the authorized 31 December HCC member poll: each eligible member submits one ballot covering all repositories with Yes/No answers. The tally and live poll are separate from this reporting tool. Example (synthetic repository names and weights, not a default or recommendation):

```json
{
  "schema": "nextcontribution.annual-repository-weights.v1",
  "year": 2026,
  "timezone": "Europe/Istanbul",
  "total_yes": 10,
  "weight_basis_points_display_only": true,
  "repositories": [
    {"repository": "human-centered-computing/example-a", "yes_votes": 3, "weight_basis_points": 3000},
    {"repository": "human-centered-computing/example-b", "yes_votes": 7, "weight_basis_points": 7000}
  ]
}
```

Add `--repository-weights "$HOME/.nextcontribution/2026-repository-weights.json"` to the normalizer command. For each repository, divide an account's recorded effort points by all eligible recorded effort points in the repository, then multiply by the repository's exact weight, computed as its Yes count divided by the total Yes count across repositories. An account's overall weighted share is the sum of those contributions. For example, 25 of 100 points in the 30% repository and every point in the 70% repository gives 77.5%, regardless of PR counts. Do not mistake raw organization-visible percentages for weighted shares.

A manifest must cover exactly the repositories with at least one observed actual main merge that year, once each; nonnegative integer Yes counts must sum to the positive exact total Yes. Nonnegative integer basis points are display-only and must sum to 10,000. Equal Yes counts produce equal exact weights even when display rounding differs. A zero-weight repository is still included in the manifest and raw counts, but contributes no weighted share. Weights are never guessed, inherited, or derived from PR volume. If repository discovery is not organization-wide for all openers, an unknown repository coverage gap is reported, or a positive-weight active repository has no eligible personal opener, the output retains raw counts but supplies no weighted participants. Even a successful weighted result is labeled for the visible scope only; credentials cannot establish inclusion of repositories invisible to them. Bots and unknown openers remain separate, not silently assigned. This calculation does not determine human benefit, eligibility for a payout, or coin amounts.

A repository proven to lack literal `main` at scan time by the collector's paginated branch query, or created only after the reporting window, is explicitly listed as excluded rather than treated as an active weighting entry. This does not reconstruct a `main` branch deleted before the scan. Authorization and rate-limit failures are collector errors, not proof a branch is absent.

## Private score ledger

Record the actual GitHub `User` account merger's explicit 1–100 integer effort score for each eligible personal-account PR as it is merged into literal `main`. The routine does not guess a score, assign one point per PR, give scoring authority to a substitute, or evaluate human benefit. The scorer must be the `merged_by` GitHub User from the verified pull-request detail. This checks provenance against the GitHub account record; it does not independently prove who controlled that account or who wrote a local ledger.

```json
{
  "schema": "nextcontribution.effort-ledger.v1",
  "year": 2026,
  "timezone": "Europe/Istanbul",
  "target_branch": "main",
  "organization": "human-centered-computing",
  "records": [
    {
      "github_login": "synthetic-alice",
      "github_opener_id": 202,
      "repository": "human-centered-computing/example-a",
      "pull_request_number": 12,
      "merged_at": "2026-05-01T11:00:00Z",
      "effort_score": 25,
      "scored_by": "synthetic-maintainer"
    }
  ]
}
```

Pass `--effort-ledger "$HOME/.nextcontribution/2026-effort-ledger.json"` alongside the repository weights. The normalizer compares the repository, PR number, personal opener’s numeric GitHub account ID and exact merge instant to the collector; duplicate, conflicting, mismatched and out-of-scope scores are rejected. `scored_by` must match the merge actor case-insensitively; if optional `scored_by_github_user_id` is present, it must also match. Scorer metadata remains in the ledger, not the output. Bot, missing or historic unverified merger fields cannot authorize scores; those PRs stay pending. Missing records remain missing, including in zero-weight repositories. While any eligible scores are missing, the report exposes raw counts and missing PR keys but cannot produce official weighted participant shares. Collect and record during 2026; calculate the closed-year report in 2027, starting January 1 (Istanbul).

Keep one continuous private annual JSON ledger (one current completed record per PR). A trusted recorder may append revisions to per-record `score_history` for audit. This calculator is read-only: it uses only the current validated `effort_score`, never sums or selects historical revisions, and doesn't rewrite the ledger. History is not included in the report.

The totals use `github_opener_id`, a positive GitHub number, as the identity key; each displayed login is the one associated with that ID on the most recent included merge in the snapshot. Login-only legacy data cannot support weighted results. A known personal-opener merge with a missing or corrupt identity remains unresolved, retaining the raw merge count and blocking weighted shares until re-collected. A renamed account keeps its score and a reused login cannot transfer points between accounts. Private per-repository account maps use the decimal string of the numeric ID as the JSON key.
