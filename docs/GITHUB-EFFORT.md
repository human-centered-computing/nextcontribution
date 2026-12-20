# GitHub effort evidence: annual backfill

This **candidate-evidence collector** belongs to the existing NextContribution review workflow. It does not award points, calculate human benefit, infer individual authorship, or issue NextLifeCoin. A GitHub username shows who took an action under that account, not necessarily who supplied the intellectual or practical work. NextContribution still needs independent verification and a corrections/appeal path.

## Calendar window

Run the actual 2026 close in **2027**, after the 2026 Europe/Istanbul calendar year ends. The CLI defaults to the previous closed year and refuses a current or future year. For 2026, the exact UTC window is **2025-12-31 21:00:00 inclusive** to **2026-12-31 21:00:00 exclusive**, corresponding to January 1 midnight to the next January 1 midnight in Türkiye. A row is selected using its action timestamp, never the last update date. A review of a 2025 PR submitted in 2026 is 2026 review evidence; the earlier opening isn't. A PR actually merged into the repository's current default branch uses its merge timestamp as a separate delivery signal under the opener account; it does not credit the merge operator as author. A close without merge or a merge into another branch is not a delivery signal. The default branch is normally main, but is read from GitHub for each repository.

## Private execution

Run with Python 3.10+ (system IANA zoneinfo, including Europe/Istanbul), an already authenticated GitHub CLI on GitHub.com, and an explicit allowlist of repositories you are authorized to inspect. No GitHub writes and no credential scope expansion. Never add authentication tokens to the command, config, commits or public workflows.

From an authenticated computer, **in 2027**:

    mkdir -p -m 700 "$HOME/.nextcontribution"
    python3 tools/github_effort.py --year 2026 --repo example-org/example-module \
      --login example-user --output "$HOME/.nextcontribution/effort-2026.json"

Replace the example identifiers with the intended account and each authorized repository (repeat --repo). The report file is created with permissions 0600, only after every page succeeds, outside a Git working tree, and never overwrites an old run. The collector writes no titles, descriptions, comments, emails or commit content. The report still contains account, repository, timestamps and ID/links: do not commit it, publish it or upload it to a public Actions workflow. Scheduling the same command in an authorized **private** runner/local scheduler is possible, but not enabled by this change. The public CI workflow runs synthetic fixtures and has no report upload step.

## Coverage and de-duplication

- The version collects issue openings, PR openings, submitted non-dismissed PR reviews, default-branch merge evidence, and linked-account commits on the repository's default branch. GitHub PR-shaped rows from the issue endpoint are ignored.
- One candidate per repository item for the chosen account; repeated review IDs and commit identifiers are deduplicated. A default-branch commit with one known associated PR in the same repository is supporting evidence in that PR record, not another candidate. Unlinked or ambiguous commits require reconciliation before review; their counts are not effort points. Excluding a commit's associated PR from the report does not establish authorship. Review records make up evidence within the candidate, not score units. Related issue/PR pairs, multi-PR work, co-authorship, offline work and human/AI division still require human regrouping and correction. The tool intentionally does not infer cross-item identity from titles or actor metadata.
- It scans all PR creation dates and each PR's review pages so a historical PR's annual review is not lost. Larger repositories may hit API limits; a request error or interrupted scan does not result in a purported complete report. Only GitHub-visible evidence in the named repositories is included. GitHub can change records while pages are being read; the report is a readout of the collection, not an immutable historical snapshot. Git author dates can be set by contributors: they are not GitHub push, acceptance or verified work dates. Branches other than the current default, unlinked Git author identities, comments, informal review, references outside the repository allowlist, deleted evidence, and benefit measurements are not covered.
- Review independently: group candidate work, resolve attribution, determine approved **effort** weights and capture **human benefit** separately only when demonstrated. A later-year benefit can be reviewed then without re-counting earlier effort. If policies are adopted, the annual normalized effort share is the person's approved annual weight divided by the total approved effort weight for that year. Benefit share uses its own separately approved weights and denominator. Apply any eventual annual pool split only after approval; proposed 30% effort / 70% benefit is not implemented. If a denominator is zero, report undefined and resolve the policy rather than silently redistributing.

API references: [List pull requests](https://docs.github.com/en/rest/pulls/pulls#list-pull-requests), [List reviews](https://docs.github.com/en/rest/pulls/reviews#list-reviews-for-a-pull-request), [List repository issues](https://docs.github.com/en/rest/issues/issues#list-repository-issues), [List commits and commit-to-PR associations](https://docs.github.com/en/rest/commits/commits).
