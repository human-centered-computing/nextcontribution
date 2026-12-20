#!/usr/bin/env python3
"""Summarize annual HCC main-merge effort evidence on a private runner.

One qualifying merged PR is one provisional work unit, not one point per
commit, an award, a merit grade, or automatic proof of human authorship.
"""
import argparse
from collections import defaultdict
from datetime import datetime, timezone
from fractions import Fraction
import json
import os
from pathlib import Path
import re
import tempfile
from zoneinfo import ZoneInfo

ZONE = ZoneInfo("Europe/Istanbul")
ORG = "human-centered-computing"
CANDIDATE_SCHEMA = "nextcontribution.github-main-effort-candidates.v1"
REVIEW_SCHEMA = "nextcontribution.reviewed-main-attribution.v1"
PR_KEY = re.compile(r"human-centered-computing/([A-Za-z0-9_.-]+)#([1-9][0-9]*)")
REPOSITORY = re.compile(r"human-centered-computing/[A-Za-z0-9_.-]+")
ACCOUNT = re.compile(r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,37}[a-zA-Z0-9])?")
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,95}")
SHA = re.compile(r"[a-f0-9]{40}")


class Invalid(ValueError):
    pass


def require(ok, message):
    if not ok:
        raise Invalid(message)


def unique_json(pairs):
    d = {}
    for k, v in pairs:
        require(k not in d, "Duplicate JSON key.")
        d[k] = v
    return d


def login(value):
    require(isinstance(value, str) and ACCOUNT.fullmatch(value), "Invalid GitHub account handle.")
    return value.casefold()


def event_time(value):
    require(isinstance(value, str), "Missing source event timestamp.")
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        require(dt.tzinfo is not None, "Source event time needs a timezone.")
    except ValueError:
        raise Invalid("Invalid source event timestamp or timezone.") from None
    return dt.astimezone(ZONE)


def exact(value):
    n, d = value.numerator, value.denominator
    return {"numerator": str(n), "denominator": str(d)}


def safe_id(value, error):
    require(isinstance(value, str) and ID.fullmatch(value), error)
    return value.casefold()


def object_fields(value, names, error):
    require(isinstance(value, dict) and set(value) == set(names.split()), error)
    return value


def private(value):
    path = Path(value).expanduser().resolve()
    require(path.parent.is_dir(), "Choose an existing owner-controlled directory.")
    require(not any((p / ".git").exists() for p in (path.parent, *path.parent.parents)),
            "Keep live records and reports outside Git checkouts.")
    return path


def read(value):
    with private(value).open(encoding="utf-8") as f:
        return json.load(f, object_pairs_hook=unique_json)


def save(path, payload):
    fd, tmp = tempfile.mkstemp(prefix=".main-effort-", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2, sort_keys=True)
            f.write("\n")
        os.link(tmp, path)  # atomic and creates an owner-only file without overwriting
    finally:
        os.unlink(tmp)


def read_reviewed(reviewed, year, merges, now):
    reviews = {}
    ids = set()
    if reviewed is None:
        return reviews
    review = object_fields(reviewed, "schema year decisions", "Invalid reviewed attribution document.")
    require(review["schema"] == REVIEW_SCHEMA and review["year"] == year, "Attribution year/schema mismatch.")
    require(isinstance(review["decisions"], list), "Attribution decisions must be a list.")
    for row in review["decisions"]:
        r = object_fields(row, "work_key approval_id reviewer approved_at credits", "Invalid attribution decision.")
        key = r["work_key"]
        require(isinstance(key, str) and key in merges and key not in reviews,
                "Attribution must name an imported main merge exactly once.")
        ident = safe_id(r["approval_id"], "Invalid attribution approval ID.")
        require(ident not in ids, "Attribution approvals cannot be reused.")
        ids.add(ident)
        reviewer = login(r["reviewer"])
        require(isinstance(r["credits"], list) and r["credits"], "Attribution needs credited participants.")
        credits = {}
        for c in r["credits"]:
            x = object_fields(c, "account share_bps", "Invalid reviewed credit.")
            name, share = login(x["account"]), x["share_bps"]
            require(name not in credits and name != reviewer, "Repeated credit or reviewer is a credited person.")
            require(type(share) is int and 0 < share <= 10000, "Invalid credit share.")
            credits[name] = Fraction(share, 10000)
        require(sum(credits.values()) == 1, "One approved work unit must total exactly 10,000 basis points.")
        require(merges[key]["timestamp"] <= event_time(r["approved_at"]) <= now,
                "Approval must follow the merge and cannot be in the future.")
        reviews[key] = {"approval_id": r["approval_id"], "credits": credits}
    return reviews


def summarize(source, reviewed=None, as_of=None):
    now = (as_of or datetime.now(timezone.utc)).astimezone(ZONE)
    require(isinstance(source, dict) and source.get("schema") == CANDIDATE_SCHEMA,
            "Use a GitHub-main effort candidate snapshot.")
    year = source.get("year")
    require(type(year) is int and 2008 <= year < now.year and source.get("timezone") == "Europe/Istanbul",
            "Only a completed Istanbul year is eligible.")
    start, end = (datetime(y, 1, 1, tzinfo=ZONE) for y in (year, year + 1))
    require(event_time(source.get("start_inclusive_utc")) == start
            and event_time(source.get("end_exclusive_utc")) == end, "Source window does not match the requested year.")
    require(end <= event_time(source.get("collected_at_utc")) <= now,
            "Source snapshot must have been collected after closing.")
    scope = source.get("scope")
    require(isinstance(scope, dict) and scope.get("branch") == "main"
            and scope.get("merged_prs_only") is True, "Source must be the merged-PR-only literal-main mode.")
    account_scope = scope.get("account_scope")
    require(account_scope in ("all_openers", "single_login"), "Source account scope is unknown.")
    if account_scope == "all_openers":
        require(source.get("account") is None, "An all-openers snapshot cannot be restricted to one account.")
        actor_filter = None
    else:
        actor_filter = login(source.get("account"))
    org = scope.get("organization")
    require(org in (None, ORG), "Unexpected organization scope.")
    require(isinstance(source.get("repositories"), list), "Repository coverage is required.")
    repos = {}
    for row in source["repositories"]:
        require(isinstance(row, dict) and row.get("branch") == "main", "Repository coverage must identify main.")
        name, status = row.get("repository"), row.get("status")
        require(isinstance(name, str) and REPOSITORY.fullmatch(name) and name.split("/")[1] not in (".", ".."),
                "Source must be from an HCC repository.")
        name = name.casefold()
        require(name not in repos and isinstance(status, str), "Duplicate or invalid repository coverage.")
        if status == "scanned":
            require(isinstance(row.get("main_tip"), str) and SHA.fullmatch(row["main_tip"]),
                    "Scanned main branch must have a pinned tip.")
        repos[name] = {"status": status}
        if "main_tip" in row:
            repos[name]["main_tip"] = row["main_tip"]
    scanned = {name for name, item in repos.items() if item["status"] == "scanned"}
    gaps = {name: item["status"] for name, item in repos.items()
            if item["status"] not in {"scanned", "created_after_window"}}
    require(bool(scanned), "No accessible main branch was scanned.")
    require(isinstance(source.get("candidates"), list), "Source merge candidates must be a list.")
    require(type(source.get("candidate_count")) is int and source["candidate_count"] == len(source["candidates"]),
            "Source candidate count does not reconcile.")
    merges, revisions = {}, {}
    for row in source["candidates"]:
        require(isinstance(row, dict) and row.get("kind") == "pull_request"
                and row.get("requires_human_verification") is True, "Only unverified main-merge candidates are expected.")
        key = row.get("candidate_id")
        require(isinstance(key, str) and PR_KEY.fullmatch(key), "Invalid HCC PR key.")
        repo, _ = key.rsplit("#", 1)
        key = key.casefold()
        require(repo.casefold() in scanned, "Main merge has no scanned repository coverage.")
        timestamp = event_time(row.get("main_merged_at"))
        require(start <= timestamp < end, "Merge outside the target Istanbul year.")
        sha = row.get("main_merge_commit")
        require(isinstance(sha, str) and SHA.fullmatch(sha), "Main merge revision is missing or invalid.")
        if row.get("github_opener_type") == "User" and row.get("github_opener_login"):
            actor = login(row["github_opener_login"])
            status = "provisional_github_opener"
        elif row.get("github_opener_type") == "Bot":
            actor, status = None, "unresolved_bot_opener"
        else:
            actor, status = None, "unresolved_missing_or_unknown_opener"
        if actor_filter is not None:
            require(actor == actor_filter, "Single-login snapshot includes a different or unidentified opener.")
        rec = {"timestamp": timestamp, "sha": sha, "opener": actor, "status": status}
        if key in merges:
            require(merges[key] == rec, "Conflicting copies of the same main merge.")
            continue
        rev_key = (repo.casefold(), sha)
        require(rev_key not in revisions, "Two PRs reference the same main merge revision; reconcile before reporting.")
        revisions[rev_key] = key
        merges[key] = rec
    reviews = read_reviewed(reviewed, year, merges, now)
    own = defaultdict(lambda: {"provisional": Fraction(), "reviewed": Fraction()})
    unresolved = defaultdict(int)
    details = []
    for key in sorted(merges):
        r = merges[key]
        line = {"work_key": key, "merged_at": r["timestamp"].isoformat(), "main_merge_commit": r["sha"]}
        if key in reviews:
            approved = reviews[key]
            for name, share in approved["credits"].items():
                own[name]["reviewed"] += share
            line.update({"attribution": "reviewed_override", "approval_id": approved["approval_id"],
                         "credits": {k: exact(v) for k, v in sorted(approved["credits"].items())}})
        elif r["opener"] is not None:
            own[r["opener"]]["provisional"] += 1
            line.update({"attribution": r["status"], "account": r["opener"]})
        else:
            unresolved[r["status"]] += 1
            line["attribution"] = r["status"]
        details.append(line)
    denom = len(merges)
    attributed = sum((sum(v.values()) for v in own.values()), Fraction())
    require(attributed + sum(unresolved.values()) == denom, "Imported work units do not reconcile.")
    confirmed = sum((x["reviewed"] for x in own.values()), Fraction())
    participants = []
    for name, sides in sorted(own.items()):
        weight = sum(sides.values())
        share = weight / attributed
        approved_share = sides["reviewed"] / confirmed if confirmed else None
        participants.append({"account": name, "reviewed_units": exact(sides["reviewed"]),
                             "provisional_units": exact(sides["provisional"]), "attributed_units": exact(weight),
                             "preview_share_of_attributed_units": exact(share),
                             "preview_percent_of_attributed_units": exact(100 * share),
                             "reviewed_share_of_resolved_units": exact(approved_share) if approved_share is not None else None,
                             "reviewed_percent_of_resolved_units": exact(100 * approved_share) if approved_share is not None else None})
    return {"schema": "nextcontribution.annual-main-effort-summary.v1", "status": "provisional_evidence_not_a_score",
            "year": year, "timezone": "Europe/Istanbul", "organization_discovery": org,
            "account_scope": account_scope, "visible_scope_only": True,
            "scope_status": ("single_login_not_an_org_denominator" if actor_filter else
                             "visible_scope_with_reported_gaps" if gaps else "all_openers_in_scanned_repositories"),
            "repositories": repos, "coverage_gaps": gaps, "main_merged_pr_denominator": denom,
            "reviewed_attribution_count": len(reviews), "resolved_units": exact(confirmed),
            "preview_attributed_units": exact(attributed), "unresolved_openers_by_reason": dict(unresolved),
            "unattributed_share_of_imported_merges": exact(Fraction(sum(unresolved.values()), denom)) if denom else None,
            "participants": participants, "work_units": details}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--candidates", required=True, help="Private scanner output, merged-PR-only mode.")
    p.add_argument("--reviewed", help="Optional independently reviewed private attribution overrides.")
    p.add_argument("--output", required=True, help="New private annual summary filename.")
    a = p.parse_args(argv)
    try:
        require(not any(os.environ.get(k) for k in ("CI", "GITHUB_ACTIONS")),
                "Public CI accepts only synthetic tests; use an authorized private runner for reports.")
        report = summarize(read(a.candidates), read(a.reviewed) if a.reviewed else None)
        save(private(a.output), report)
    except (Invalid, OSError, ValueError) as e:
        p.exit(1, (str(e) if isinstance(e, Invalid) else "Invalid input or private output is unavailable.")
               + " No new effort report was written.\n")
    print("Private effort summary saved. No scores, benefits, or allocations were calculated.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
