# GitHub main-branch effort evidence: annual backfill

This **candidate-evidence collector** serves the existing NextContribution review workflow. It does not award points, calculate human benefit, infer individual authorship, or issue NextLifeCoin.

For NextLifeCoin, the eligible scope is independently verified annual work linked to GitHub records under [human-centered-computing](https://github.com/human-centered-computing). The literal GitHub branch **main** is the reference; a configured default branch with another name is not a substitute. This rule does not change the separate general-purpose NextContribution registry. Offline materials may corroborate a qualifying GitHub record, but do not create a standalone allocation.

## Calendar window

Run the actual 2026 close in **2027**, after the 2026 Europe/Istanbul calendar year ends. The CLI defaults to the previous closed year and refuses a current or future year. For 2026, the exact UTC window is **2025-12-31 21:00:00 inclusive** to **2026-12-31 21:00:00 exclusive**.

A PR qualifies only if GitHub shows an actual merge to main inside the year. A PR opened before the year can qualify at its later in-year merge. An unmerged PR, a merge to another branch, or a merge after the year does not qualify. Review submission and related issue dates are filtered separately. A merge identifies a delivered item, not the time the work took place or the identity of its human author; the merge operator is not assigned authorship.

## Private execution

Run with Python 3.10+ (system IANA zoneinfo, including Europe/Istanbul), an already authenticated GitHub CLI on GitHub.com, and an explicit scope. No GitHub writes and no credential scope expansion. Never add tokens to the command, commits, configs or public workflows. Example, in 2027:

    mkdir -p -m 700 "$HOME/.nextcontribution"
    python3 tools/github_effort.py --year 2026 --org human-centered-computing \
      --merged-prs-only --all-openers --output "$HOME/.nextcontribution/effort-2026.json"

For a single-account report, replace --all-openers with --login followed by the chosen GitHub username; its candidate range is not the organization denominator. For a narrower repository scan, omit --org and repeat --repo owner/repository. Modes are mutually exclusive and both use literal main. Organization discovery includes visible archived repositories; it makes no claim about hidden, deleted or historically transferred repositories. Compare the returned coverage with your authorized inventory.

A paginated branch listing identifies main and pins its head for commit collection. If main is not present, the coverage row is explicitly marked, with no fallback and no zero effort claim. Repositories created after the window are listed separately. API errors (including access and rate limits) prevent a purported complete report. Diagnose large scope failures by splitting explicit repository lists and reconciling coverage before any decision; a partial subset does not represent the organization.

The report file is created with permissions 0600 only after successful collection, outside a Git checkout, and never overwrites an old run. It contains private account, repository, timestamp and ID/links, but no titles, narratives, emails or patch text. Do not commit it, publish it or upload it to public Actions. Public CI runs synthetic fixtures only. An authorized private local scheduler can run the same command; this change does not deploy or enable a scheduler.

## Official merged-PR mode

The scope above uses the official merged-PR-only mode: it opens one candidate per in-year main-merged pull request, records its exact GitHub merge commit, and reports the GitHub opener as an **attribution candidate only**. A bot, missing opener, or unresolved human authorship stays flagged for human verification. It is not automatically assigned to the merger or to a person. The all-openers mode checks GitHub’s pull request detail for each qualifying PR (one extra request per qualifying PR). This verifies the ID, number, base repository and literal main branch, merge time and any merge SHA supplied by the listing. It records `merger` (`github_user_id`, `login`, `account_type`, `status`) exclusively from detail `merged_by`: the actual GitHub merge operator, distinct from the opener. `github_user_candidate` is a typed User with stable ID and login, not a human verification; `non_user_account` and `unresolved` stay in the raw count but cannot support scorer assignment. Never substitute a commit author, reviewer, opener, or presumed maintainer. The downstream scoring process must separately verify the merge operator is human. All-openers makes no per-account review, issue or commit scans. Check the existing GitHub rate limit before a full scan; access, rate limit, or inconsistent merge metadata errors fail the report rather than silently omitting rows. The single-login merged-PR mode only includes PRs opened by that account; related timely evidence may corroborate those rows, never create new official candidates. Both modes exclude standalone commits. Human approval and scoring are separate; benefit and allocation are deferred.

## Broader evidence mode (not the official calculation)

Without --merged-prs-only, a single-login evidence review may also collect:

- One unreviewed candidate per qualifying PR per queried account. In-year PR opening, merge delivery for the opener, submitted non-dismissed review, and cross-reference from an in-year same-repo issue are separate evidence roles, not separate candidates. Issue evidence requires a GitHub cross-reference on the qualifying PR, not just an issue with a similar title. This does not prove the PR closed the issue. Standalone issues and reviews on PRs not merged into main within the year cannot create records. Disabled issue sources are recorded as coverage limits.
- Commits must be reachable from the pinned main head, linked to the queried GitHub account, and in the year by **Git author timestamp**. A Git author timestamp can be set by a contributor and is **not GitHub push or acceptance time**; a later backfill does not prove that an in-year-authored commit landed that year. These are explicitly provisional evidence, not accepted allocations. One unique related qualifying same-repo PR gets the commit as support; unlinked and ambiguously related commits require reviewer reconciliation.
- Work spanning issues, PRs, repositories, Git authorship aliases, and human–AI collaboration still needs independent human attribution and duplicate checks. The report has no scores. Reviewers keep effort separate from proven human benefit. An eventual normalized effort share divides the person's approved weight by total approved annual effort weight; human benefit uses its own verified weights and denominator. The proposed 30% effort / 70% benefit split and rules for a zero denominator are not implemented.

The official readiness gate requires `scope.merged_prs_only=true`, `scope.account_scope=all_openers` and verified annual coverage for organization totals. The JSON schema identifier is `nextcontribution.github-main-effort-candidates.v1`. Treat `candidate_id` (repository plus PR number or commit identifier) as a reconciliation key, not an allocation ID. Each candidate contains timestamped `evidence` entries and an unreviewed state. `scope` and `repositories` describe coverage; a report with no scanned main branch has an unknown (`null`) candidate count. Keep this candidate input separate from the later independently approved annual scoring record.

API references: [Organization repositories](https://docs.github.com/en/rest/repos/repos#list-organization-repositories), [Branches](https://docs.github.com/en/rest/branches/branches#list-branches), [Pull requests](https://docs.github.com/en/rest/pulls/pulls#list-pull-requests), [Reviews](https://docs.github.com/en/rest/pulls/reviews#list-reviews-for-a-pull-request), [Issue timeline](https://docs.github.com/en/rest/issues/timeline#list-timeline-events-for-an-issue), [Commits and associated PRs](https://docs.github.com/en/rest/commits/commits).
