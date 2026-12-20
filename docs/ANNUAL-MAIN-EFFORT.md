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
- **Account credit:** Everyone opens their own PR under their personal GitHub account. An accepted merge is assigned entirely to that PR opener's account, with no manual split or approval required for this count. The merge operator is never credited just for merging. Account-level evidence does not independently prove who performed the work. Bot or unknown openers stay visibly unresolved and are not assigned to an account.
- **Denominator:** Divide each account's units by the total units credited to known personal GitHub accounts, not by the overall number of imported merges. Show unresolved units and repository gaps separately. An all-openers report describes only scanned repositories visible to current authentication; a single-login snapshot is explicitly marked **not** an organization denominator. No claim is made that deleted or inaccessible repositories were included.

The formula and file formats are exercised by [synthetic examples](../tools/test_annual_main_effort.py). No benefit weights, financial calculation, or allocation state is involved.
