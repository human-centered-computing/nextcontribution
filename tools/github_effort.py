#!/usr/bin/env python3
"""Read-only, local GitHub effort-candidate report. This is not scoring."""
import argparse
from collections import Counter
from datetime import datetime, timezone, timedelta
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from urllib.parse import urlencode
from zoneinfo import ZoneInfo

ISTANBUL = ZoneInfo("Europe/Istanbul")
UTC = timezone.utc
SLUG = re.compile(r"[A-Za-z0-9_.-]+", re.ASCII)
LOGIN = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?", re.ASCII)

class ScanError(Exception):
    pass

def iso(value):
    return value.astimezone(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")

def timestamp(value):
    if not isinstance(value, str) or not value:
        raise ValueError("Missing action timestamp")
    stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if stamp.tzinfo is None:
        raise ValueError("Missing timezone")
    return stamp.astimezone(UTC)

def window(year):
    return tuple(datetime(n, 1, 1, tzinfo=ISTANBUL).astimezone(UTC)
                 for n in (year, year + 1))

def repo_name(value):
    parts = value.lower().split("/")
    if len(parts) != 2 or any(x in (".", "..") or not SLUG.fullmatch(x) for x in parts):
        raise argparse.ArgumentTypeError("Use an explicit owner/repository slug.")
    return "/".join(parts)

def gh_get(endpoint, parameters):
    query = urlencode(parameters)
    proc = subprocess.run(
        ["gh", "api", "--hostname", "github.com", "--method", "GET",
         "-H", "Accept: application/vnd.github+json", endpoint + ("?" + query if query else "")],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, timeout=60,
        check=False,
    )
    if proc.returncode:
        raise ScanError("GitHub request failed. Check read access, existing authentication and rate limits.")
    return json.loads(proc.stdout)

def pages(get, endpoint, **params):
    # REST list limits are endpoint-specific. Use explicit pages; detect a repeated
    # full page rather than silently reporting the same evidence as new.
    previous = None
    for page in range(1, 10001):
        batch = get(endpoint, {**params, "per_page": 100, "page": page})
        if not isinstance(batch, list):
            raise ScanError("Unexpected GitHub list response.")
        ids = [row.get("id", row.get("sha")) for row in batch]
        if any(ident is None for ident in ids):
            raise ScanError("Missing GitHub page identifiers.")
        if ids and ids == previous:
            raise ScanError("GitHub paging repeated a full page; no complete report was written.")
        yield from batch
        if len(batch) < 100:
            return
        previous = ids
    raise ScanError("Page safety limit reached; no complete report was written.")

def scan(get, repos, login, year, generated_at):
    start, end = window(year)
    rows = {}
    report_repos = []
    account = login.casefold()

    def matches(item, field="user"):
        user = item.get(field) or {}
        return user.get("type") == "User" and (user.get("login") or "").casefold() == account

    def add(repo, kind, number, role, when, source_id):
        date = timestamp(when)
        if not start <= date < end:
            return
        ident = f"{repo}#{number}"
        row = rows.setdefault(ident, {
            "candidate_id": ident, "kind": kind, "state": "unreviewed",
            "url": f"https://github.com/{repo}/{'pull' if kind == 'pull_request' else 'issues'}/{number}",
            "evidence": {},
        })
        key = (role, source_id)
        row["evidence"][key] = {"role": role, "github_id": source_id,
                               "occurred_at": iso(date)}

    for repo in sorted(set(repos)):
        prefix = f"repos/{repo}"
        before = len(rows)
        default = get(prefix, {})["default_branch"]
        if not isinstance(default, str) or not default:
            raise ScanError("Missing repository default branch.")
        # Never restrict pull requests by creation year: an old PR can have a new
        # review. Scan all PRs so this does not depend on review/update coupling.
        seen_pulls = set()
        for pull in pages(get, prefix + "/pulls", state="all", sort="created", direction="asc"):
            number = int(pull["number"])
            if number in seen_pulls:
                continue
            seen_pulls.add(number)
            if matches(pull):
                add(repo, "pull_request", number, "opened_pull_request", pull["created_at"], pull["id"])
                branch = (pull.get("base") or {}).get("ref")
                if branch == default and pull.get("state") == "closed":
                    merged = pull.get("merged_at") if "merged_at" in pull else get(prefix + f"/pulls/{number}", {})["merged_at"]
                    if merged:
                        add(repo, "pull_request", number, "merged_to_default_branch", merged, pull["id"])
            for review in pages(get, prefix + f"/pulls/{number}/reviews"):
                when = review.get("submitted_at")
                if when and review.get("state") not in {"PENDING", "DISMISSED"} and matches(review):
                    add(repo, "pull_request", number, "submitted_review", when, review["id"])
        # GitHub's issues list includes PRs. The updated-since filter must not
        # constrain the end of the year; creation dates are filtered locally.
        since = iso(start - timedelta(seconds=1))
        for issue in pages(get, prefix + "/issues", state="all", since=since, sort="created", direction="asc"):
            if "pull_request" not in issue and matches(issue):
                add(repo, "issue", int(issue["number"]), "opened_issue", issue["created_at"], issue["id"])
        # The author date is local Git metadata, not verified publication time.
        # Filter locally so the API's time-filter semantics cannot omit records.
        # The author filter scopes the scan; the linked author is checked again.
        seen_commits = set()
        for commit in pages(get, prefix + "/commits", sha=default, author=login):
            if not matches(commit, "author"):
                continue
            when = commit["commit"]["author"]["date"]
            if not start <= timestamp(when) < end:
                continue
            commit_id = commit["sha"]
            if not isinstance(commit_id, str) or not re.fullmatch(r"[0-9a-f]{40}", commit_id):
                raise ScanError("Unexpected GitHub commit identity.")
            if commit_id in seen_commits:
                continue
            seen_commits.add(commit_id)
            linked = set()
            for pull in pages(get, prefix + f"/commits/{commit_id}/pulls"):
                base = pull.get("base") or {}
                base_repo = (base.get("repo") or {}).get("full_name") or ""
                if base_repo.casefold() == repo:
                    linked.add(int(pull["number"]))
            if len(linked) == 1:
                number = next(iter(linked))
                add(repo, "pull_request", number, "authored_default_branch_commit", when, commit_id)
            else:
                ident = f"{repo}@{commit_id}"
                rows[ident] = {
                    "candidate_id": ident, "kind": "default_branch_commit", "state": "unreviewed",
                    "url": f"https://github.com/{repo}/commit/{commit_id}",
                    "related_same_repository_pr_numbers": sorted(linked),
                    "requires_reconciliation": True,
                    "evidence": {("authored_default_branch_commit", commit_id): {
                        "role": "authored_default_branch_commit",
                        "github_id": commit_id, "occurred_at": iso(timestamp(when)),
                    }},
                }
        report_repos.append({"repository": repo, "default_branch": default, "candidates": len(rows) - before})
    candidates = sorted(rows.values(), key=lambda r: r["candidate_id"])
    for row in candidates:
        row["evidence"] = sorted(row["evidence"].values(), key=lambda e: (
            e["occurred_at"], e["role"], str(e["github_id"])))
    return {
        "schema": "nextcontribution.github-effort-candidates.v1",
        "year": year, "timezone": "Europe/Istanbul", "start_inclusive_utc": iso(start),
        "end_exclusive_utc": iso(end), "collected_at_utc": iso(generated_at),
        "report_status": "candidate_evidence_only", "account": login,
        "repositories": report_repos,
        "candidate_count": len(candidates),
        "candidates_by_kind": dict(Counter(row["kind"] for row in candidates)),
        "candidates": candidates,
    }

def safe_write(destination, report):
    # No stdout evidence. Write 0600 even under a permissive umask, and publish
    # by an atomic hard link after all paging succeeds. Never overwrite a file.
    parent = destination.parent
    fd, name = tempfile.mkstemp(prefix=".effort-", dir=parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(report, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
        os.link(name, destination)
    finally:
        os.unlink(name)

def main(argv=None, now=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo", type=repo_name, required=True, action="append",
                   help="Explicit authorized owner/repository; repeat for each repository.")
    p.add_argument("--login", required=True, help="GitHub username whose evidence should be collected.")
    p.add_argument("--year", type=int, help="Closed Istanbul calendar year; defaults to last year.")
    p.add_argument("--output", required=True, type=Path, help="New private JSON file outside the repository.")
    a = p.parse_args(argv)
    now = now or datetime.now(tz=UTC)
    local_year = now.astimezone(ISTANBUL).year
    year = a.year if a.year is not None else local_year - 1
    if not LOGIN.fullmatch(a.login):
        p.error("Invalid GitHub username.")
    if not 2008 <= year < local_year:
        p.error("Only closed calendar years can be collected (Europe/Istanbul).")
    if any(os.environ.get(key) for key in ("GITHUB_ACTIONS", "CI")):
        p.error("Live collection is local-only; no contributor evidence goes to CI logs or artifacts.")
    output = a.output.expanduser().resolve()
    if output.exists() or not output.parent.is_dir():
        p.error("Choose a new filename in an existing private directory.")
    if any((folder / ".git").exists() for folder in [output.parent, *output.parent.parents]):
        p.error("Write the report outside a Git checkout.")
    try:
        report = scan(gh_get, a.repo, a.login, year, now)
        safe_write(output, report)
    except (ScanError, OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        p.exit(1, "Collection incomplete or output unavailable. No new report was written. "
                  "Check GitHub authentication, repository access, rate limits and local output permissions.\n")
    print("Candidate-only report saved locally. No scores or allocations were calculated.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
