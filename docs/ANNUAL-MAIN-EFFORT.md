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

## How to read the private report

- **One accepted task proxy:** One distinct observed HCC repository/PR key on `main` is one provisional unit. Repeated records do not count again. Conflicting records or two PRs with the same merge revision in one repository block the report until reconciled.
- **Attribution:** GitHub's opener is a provisional first reference, not proof of who did the work. The merge operator is never credited just for merging. Bot or unknown openers stay unattributed unless reviewed. A human review can replace, but never add to, the one-unit credit.
- **Denominators:** Reviewed percentages divide only by independently resolved units. Until the first review, these shares are undefined and shown as null. A distinctly labeled preview uses the sum of provisional opener and reviewed credits, excluding bot/missing openers. All imported merges, unattributed units, and repository gaps remain visible for reconciliation. An all-openers report describes only scanned repositories visible to current authentication; a single-login snapshot is explicitly marked **not** an organization denominator. No claim is made that deleted or inaccessible repositories were included.
- **Optional review overlay:** Supply `--reviewed <owner-controlled JSON>`. Use schema `nextcontribution.reviewed-main-attribution.v1` with `year` and `decisions`. Each decision has `work_key` (canonical `owner/repo#number`), unique `approval_id`, independent `reviewer` login, timezone-aware `approved_at` (not before the merge or in the future) and `credits` entries `{ "account": "...", "share_bps": 7000 }`. The shares per work must sum to 10,000 and the reviewer cannot receive a share of that work. The input must already be verified by authorized people; the CLI validates structure, not the accuracy of the attribution.

The formula and file formats are exercised by [synthetic examples](../tools/test_annual_main_effort.py). No benefit weights, financial calculation, or allocation state is involved.
