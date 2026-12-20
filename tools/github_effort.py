#!/usr/bin/env python3
"""Read-only, local GitHub effort-candidate report. This is not scoring."""
import argparse
from collections import Counter
from datetime import datetime, timezone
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

class EmptyRepository(ScanError):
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
         "--include", "-H", "Accept: application/vnd.github+json",
         endpoint + ("?" + query if query else "")],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, timeout=60,
        check=False,
    )
    # GitHub CLI includes the HTTP status line and headers with --include.
    # Do not print provider metadata, error response bodies or endpoint paths.
    headers, separator, payload = proc.stdout.partition("\n\n")
    status = re.match(r"HTTP/\S+\s+(\d{3})\b", headers)
    if not separator or not status:
        raise ScanError("Missing GitHub response status.")
    state = int(status[1])
    if state == 409 and re.fullmatch(r"repos/[^/]+/[^/]+/commits", endpoint):
        body = json.loads(payload)
        message = body.get("message") if isinstance(body, dict) else None
        if isinstance(message, str) and message.strip().casefold() == "git repository is empty.":
            raise EmptyRepository("GitHub confirmed empty commit history.")
    if proc.returncode or not 200 <= state < 300:
        raise ScanError("GitHub request failed. Check read access, existing authentication and rate limits.")
    return json.loads(payload)

def pages(get, endpoint, *, row_identity=None, **params):
    # REST list limits are endpoint-specific. Use explicit pages; detect a repeated
    # full page rather than silently reporting the same evidence as new.
    previous = None
    for page in range(1, 10001):
        batch = get(endpoint, {**params, "per_page": 100, "page": page})
        if not isinstance(batch, list):
            raise ScanError("Unexpected GitHub list response.")
        ids = [row_identity(row) if row_identity else row.get("id", row.get("sha")) for row in batch]
        if any(ident is None for ident in ids):
            raise ScanError("Missing GitHub page identifiers.")
        if ids and ids == previous:
            raise ScanError("GitHub paging repeated a full page; no complete report was written.")
        yield from batch
        if len(batch) < 100:
            return
        previous = ids
    raise ScanError("Page safety limit reached; no complete report was written.")

def discover_org(get, org):
    found = set()
    for record in pages(get, f"orgs/{org}/repos", type="all", sort="full_name", direction="asc"):
        owner = (record.get("owner") or {}).get("login") or ""
        if owner.casefold() != org:
            raise ScanError("GitHub returned a repository outside the selected organization.")
        slug = repo_name(record["full_name"])
        if not slug.startswith(f"{org}/"):
            raise ScanError("GitHub returned a repository outside the selected organization.")
        found.add(slug)
    if not found:
        raise ScanError("No organization-owned repositories visible to the current credentials.")
    return sorted(found)

def github_account_id(account):
    value = account.get("id") if isinstance(account, dict) else None
    return value if type(value) is int and value > 0 else None

def merger_identity(value):
    account = value if isinstance(value, dict) else {}
    github_id = github_account_id(account)
    login = account.get("login")
    account_type = account.get("type")
    login = login if isinstance(login, str) and login.strip() else None
    account_type = account_type if isinstance(account_type, str) and account_type.strip() else None
    status = "unresolved"
    if account_type == "User" and github_id and login and LOGIN.fullmatch(login):
        status = "github_user_candidate"
    elif account_type and account_type != "User":
        status = "non_user_account"
    return {"status": status, "github_user_id": github_id,
            "login": login, "account_type": account_type}

def scan(get, repos, login, year, generated_at, org=None, merged_prs_only=False):
    start, end = window(year)
    rows = {}
    report_repos = []
    all_openers = login is None
    if all_openers and not merged_prs_only:
        raise ScanError("All openers requires merged PRs only.")
    account = login.casefold() if login is not None else None

    def own_in_year(when):
        return bool(when) and start <= timestamp(when) < end

    def matches(item, field="user"):
        user = item.get(field) or {}
        return user.get("type") == "User" and (user.get("login") or "").casefold() == account

    def add_pull(repo, number, role, when, source_id):
        if not own_in_year(when):
            return
        ident = f"{repo}#{number}"
        row = rows.setdefault(ident, {
            "candidate_id": ident, "kind": "pull_request", "state": "unreviewed",
            "url": f"https://github.com/{repo}/pull/{number}",
            "evidence": {},
        })
        row["evidence"][(role, source_id)] = {
            "role": role, "github_id": source_id, "occurred_at": iso(timestamp(when)),
        }

    def timeline_identity(event):
        issue = (event.get("source") or {}).get("issue") or {}
        return (event.get("event"), event.get("id"), event.get("node_id"),
                event.get("created_at"), issue.get("id"))

    for repo in sorted(set(repos)):
        prefix = f"repos/{repo}"
        before = len(rows)
        metadata = get(prefix, {})
        reported = {"repository": repo, "archived": bool(metadata.get("archived")), "branch": "main"}
        created = metadata.get("created_at")
        if created and timestamp(created) >= end:
            report_repos.append({**reported, "status": "created_after_window"})
            continue
        # Branch list gives a positive main match or paginated evidence of its
        # absence even if the repository's configured default is another branch.
        main_branch = next((b for b in pages(get, prefix + "/branches",
                                            row_identity=lambda row: row["name"])
                            if b["name"] == "main"), None)
        if main_branch is None:
            report_repos.append({**reported, "status": "main_not_present_at_scan"})
            continue
        tip = main_branch["commit"]["sha"]
        if not isinstance(tip, str) or not re.fullmatch(r"[0-9a-f]{40}", tip):
            raise ScanError("Invalid main branch tip.")

        qualified = {}
        related_issues = not all_openers and metadata.get("has_issues") is not False
        # The date for a qualifying merged PR is the server's merged_at, not
        # its creation date, closed_at, author date or the identity of the merger.
        for pull in pages(get, prefix + "/pulls", state="closed", base="main", sort="created", direction="asc"):
            number = int(pull["number"])
            if number in qualified or (pull.get("base") or {}).get("ref") != "main" or pull.get("state") != "closed":
                continue
            opener_matches = matches(pull)
            if merged_prs_only and not all_openers and not opener_matches:
                continue
            detail = pull if "merged_at" in pull else get(prefix + f"/pulls/{number}", {})
            merged = detail["merged_at"]
            if not own_in_year(merged):
                continue
            merge_sha = detail.get("merge_commit_sha")
            merger = None
            if all_openers:
                if detail is pull:
                    detail = get(prefix + f"/pulls/{number}", {})
                base = detail.get("base") or {}
                detail_repo = (base.get("repo") or {}).get("full_name")
                detail_sha = detail.get("merge_commit_sha")
                if (detail.get("id") != pull["id"] or detail.get("number") != number
                        or detail.get("state") != "closed" or detail.get("merged") is not True
                        or base.get("ref") != "main" or not isinstance(detail_repo, str)
                        or detail_repo.casefold() != repo.casefold()
                        or detail.get("merged_at") != merged
                        or (merge_sha is not None and detail_sha != merge_sha)):
                    raise ScanError("Merge evidence changed during collection.")
                merge_sha = detail_sha
                merger = merger_identity(detail.get("merged_by"))
            elif merged_prs_only and merge_sha is None and detail is pull:
                detail = get(prefix + f"/pulls/{number}", {})
                if detail.get("merged_at") != merged or (detail.get("base") or {}).get("ref") != "main":
                    raise ScanError("Merge evidence changed during collection.")
                merge_sha = detail.get("merge_commit_sha")
            if merged_prs_only and (not isinstance(merge_sha, str) or not re.fullmatch(r"[0-9a-f]{40}", merge_sha)):
                raise ScanError("No valid merge commit identity for a qualifying pull request.")
            opener = (detail if all_openers else pull).get("user")
            opener = opener if isinstance(opener, dict) else {}
            if all_openers:
                listed_id = github_account_id(pull.get("user"))
                detail_id = github_account_id(opener)
                if listed_id is not None and detail_id is not None and listed_id != detail_id:
                    raise ScanError("Pull request opener identity changed during collection.")
            qualified[number] = (iso(timestamp(merged)), merge_sha, opener, merger)
            if opener_matches:
                add_pull(repo, number, "opened_pull_request", pull["created_at"], pull["id"])
                add_pull(repo, number, "merged_to_main_for_opener", merged, pull["id"])
            if all_openers:
                add_pull(repo, number, "verified_main_merge", merged, pull["id"])
                continue
            for review in pages(get, prefix + f"/pulls/{number}/reviews"):
                when = review.get("submitted_at")
                if when and review.get("state") not in {"PENDING", "DISMISSED"} and matches(review):
                    add_pull(repo, number, "submitted_review", when, review["id"])
            if related_issues:
                for event in pages(get, prefix + f"/issues/{number}/timeline", row_identity=timeline_identity):
                    source = event.get("source") or {}
                    issue = source.get("issue") or {}
                    if (event.get("event") == "cross-referenced" and source.get("type") == "issue"
                            and "pull_request" not in issue and own_in_year(event.get("created_at"))
                            and (issue.get("repository_url") or "").casefold() == f"https://api.github.com/repos/{repo}"
                            and matches(issue)):
                        add_pull(repo, number, "opened_cross_referencing_issue",
                                 issue["created_at"], issue["id"])

        # Filter Git commit author dates locally. These dates are not verified
        # push/merge dates. Reachability is relative to the pinned main tip.
        seen_commits = set()
        for commit in (() if merged_prs_only else pages(get, prefix + "/commits", sha=tip, author=login)):
            if not matches(commit, "author"):
                continue
            when = commit["commit"]["author"]["date"]
            if not own_in_year(when):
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
                number = int(pull["number"])
                if base_repo.casefold() == repo and number in qualified:
                    linked.add(number)
            if len(linked) == 1:
                add_pull(repo, next(iter(linked)), "authored_main_commit", when, commit_id)
            else:
                ident = f"{repo}@{commit_id}"
                rows[ident] = {
                    "candidate_id": ident, "kind": "main_commit", "state": "unreviewed",
                    "url": f"https://github.com/{repo}/commit/{commit_id}",
                    "related_qualifying_pr_numbers": sorted(linked), "requires_reconciliation": True,
                    "evidence": {("authored_main_commit", commit_id): {"role": "authored_main_commit",
                                 "github_id": commit_id, "occurred_at": iso(timestamp(when))}},
                }
        for number, (merged, merge_sha, opener, merger) in qualified.items():
            row = rows.get(f"{repo}#{number}")
            if row is not None:
                row["main_merged_at"] = merged
                if merged_prs_only:
                    row["main_merge_commit"] = merge_sha
                    if all_openers:
                        row["merger"] = merger
                    row["github_opener_id"] = github_account_id(opener)
                    row["github_opener_login"] = opener.get("login") or None
                    row["github_opener_type"] = opener.get("type") or None
                    row["requires_human_verification"] = True
                    row["opener_attribution_status"] = (
                        "missing_opener" if not row["github_opener_login"] else
                        "opener_not_verified" if row["github_opener_type"] == "User" else
                        "bot_or_nonhuman_or_unknown_account"
                    )
        report_repos.append({**reported, "status": "scanned", "main_tip": tip,
                             "related_issue_timeline": ("not_requested_all_openers" if all_openers else
                                                        "scanned" if related_issues else "disabled_by_repository"),
                             "candidates": len(rows) - before})
    candidates = sorted(rows.values(), key=lambda r: r["candidate_id"])
    for row in candidates:
        row["evidence"] = sorted(row["evidence"].values(), key=lambda e: (
            e["occurred_at"], e["role"], str(e["github_id"])))
    missing_main = sum(repo["status"] == "main_not_present_at_scan" for repo in report_repos)
    scanned = sum(repo["status"] == "scanned" for repo in report_repos)
    return {
        "schema": "nextcontribution.github-main-effort-candidates.v1",
        "year": year, "timezone": "Europe/Istanbul", "start_inclusive_utc": iso(start),
        "end_exclusive_utc": iso(end), "collected_at_utc": iso(generated_at),
        "report_status": "candidate_evidence_only_with_coverage_gaps" if missing_main else "candidate_evidence_only",
        "account": login,
        "scope": {
            "kind": "organization_visible_to_credentials" if org else "explicit_repository_allowlist",
            "organization": org, "branch": "main", "merged_prs_only": merged_prs_only,
            "account_scope": "all_openers" if all_openers else "single_login",
            "repositories_in_scope": len(report_repos),
            "repositories_scanned": scanned, "repositories_without_main": missing_main,
            "repositories_created_after_window": sum(repo["status"] == "created_after_window" for repo in report_repos),
        },
        "repositories": report_repos,
        "candidate_count": len(candidates) if scanned else None,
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
    scope = p.add_mutually_exclusive_group(required=True)
    scope.add_argument("--repo", type=repo_name, action="append",
                       help="Explicit authorized owner/repository; repeat for each repository.")
    scope.add_argument("--org", help="Organization slug; scans only its repos visible to this credential.")
    accounts = p.add_mutually_exclusive_group(required=True)
    accounts.add_argument("--login", help="GitHub username whose evidence should be collected.")
    accounts.add_argument("--all-openers", action="store_true",
                          help="All in-year main-merged PR openers, without review or commit requests.")
    p.add_argument("--year", type=int, help="Closed Istanbul calendar year; defaults to last year.")
    p.add_argument("--merged-prs-only", action="store_true",
                   help="Only your in-year main-merged PR candidates; no standalone commit scan.")
    p.add_argument("--output", required=True, type=Path, help="New private JSON file outside the repository.")
    a = p.parse_args(argv)
    now = now or datetime.now(tz=UTC)
    local_year = now.astimezone(ISTANBUL).year
    year = a.year if a.year is not None else local_year - 1
    if a.org and not LOGIN.fullmatch(a.org):
        p.error("Invalid GitHub organization slug.")
    if a.all_openers and not a.merged_prs_only:
        p.error("--all-openers requires --merged-prs-only.")
    if a.login is not None and not LOGIN.fullmatch(a.login):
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
        org = a.org.casefold() if a.org else None
        repos = discover_org(gh_get, org) if org else a.repo
        report = scan(gh_get, repos, a.login, year, now, org=org, merged_prs_only=a.merged_prs_only)
        safe_write(output, report)
    except (ScanError, argparse.ArgumentTypeError, OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        p.exit(1, "Collection incomplete or output unavailable. No new report was written. "
                  "Check GitHub authentication, repository access, rate limits and local output permissions.\n")
    print("Candidate-only report saved locally. No scores or allocations were calculated.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
