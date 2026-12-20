# Record effort for an HCC main merge

This local backend command updates one private rolling annual file, `YEAR/effort.json`, without running the closed-year calculation. It reads GitHub's pull request detail using the existing authenticated GitHub CLI. The repository must belong to `human-centered-computing`, and the PR must have really merged to literal `main` during the specified calendar year in Europe/Istanbul. It records the PR opener as the candidate account receiving effort, not the merger.

Create a directory outside all Git worktrees accessible only to its owner (`chmod 700`). Under that location create a corresponding owner-only annual subdirectory. Do not sync it to any shared or public storage. Keep the GitHub CLI authenticated locally as the person performing the operation; never share credentials. To record a pending item:

```sh
python3 tools/record_effort.py --repo human-centered-computing/example --pr 42 --year 2026 \
  --ledger "$HOME/.nextcontribution/2026/effort.json" --pending
```

To assign a score, omit `--pending` and add `--score 72 --human-roster "$HOME/.nextcontribution/humans.json"`. The authenticated GitHub account returned by `GET /user` must match the PR detail `merged_by` by stable ID and current login, and must be a `User` whose stable ID is in an independently verified human roster. An approved operator provisions and controls the roster. The example roster format is `{"schema":"nextcontribution.effort-scorer-roster.v1","organization":"human-centered-computing","verified_human_github_ids":[123]}`. GitHub `User` type by itself is not proof of a human. Without verified opener and merger evidence, leave the item pending; no fallback scorer or default score.

The calculator reads completed current entries from `records`. `pending_records` is separate and does not supply a score. An identical replay has no effect. To change a score, pass `--correction-reason-file` naming an owner-only text file. The new score supersedes the old value, and the source identifiers, score revisions, actor, time, and correction reason remain in history. Corrections are private. A lock serializes edits and the file is atomically replaced with owner-only permissions. The ledger is not a tamper-proof store: trusted operators own the directory and must retain private backups; a shared filesystem or shared workstation login is not intended.

This command is not a multi-user service, does not auto-poll, and refuses CI use. A future server should keep this backend file private, expose read views only after GitHub sign-in and fresh verification of active HCC membership, and accept scoring only from the exact authenticated human merger. It must not grant file access or leak this record in public GitHub CI, commits, attachments, or logs. No members are granted access or contacted by this tool. No benefit, repository weight, annual percentages, or coins are calculated here.
