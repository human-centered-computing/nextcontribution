#!/usr/bin/env python3
"""Summarize annual HCC main-merge effort evidence on a private runner.

Raw merges are evidence, not points. Weighted effort uses authorized
1–100 scores for qualifying personal-account PRs, without coin allocation.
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
PR_KEY = re.compile(r"human-centered-computing/([A-Za-z0-9_.-]+)#([1-9][0-9]*)")
REPOSITORY = re.compile(r"human-centered-computing/[A-Za-z0-9_.-]+")
ACCOUNT = re.compile(r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,37}[a-zA-Z0-9])?")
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


def weights_for(manifest, year, active_repos):
    require(isinstance(manifest, dict)
            and manifest.get("schema") == "nextcontribution.annual-repository-weights.v1"
            and type(manifest.get("year")) is int and manifest["year"] == year
            and manifest.get("timezone") == "Europe/Istanbul"
            and manifest.get("weight_basis_points_display_only") is True,
            "Repository weight manifest must match the completed Istanbul year.")
    total_yes = manifest.get("total_yes")
    require(type(total_yes) is int and total_yes > 0, "A positive exact total Yes count is required.")
    rows = manifest.get("repositories")
    require(isinstance(rows, list) and rows, "A nonempty repository weight list is required.")
    weights = {}
    for row in rows:
        require(isinstance(row, dict), "Invalid repository weight row.")
        name, bps = row.get("repository"), row.get("weight_basis_points")
        require(isinstance(name, str) and REPOSITORY.fullmatch(name), "Invalid repository weight key.")
        name = name.casefold()
        require(name not in weights, "Duplicate repository weight.")
        require(type(bps) is int and 0 <= bps <= 10000, "Repository weights must be nonnegative whole basis points.")
        yes = row.get("yes_votes")
        require(type(yes) is int and 0 <= yes <= total_yes, "Repository Yes count must be a nonnegative integer.")
        weights[name] = (yes, bps)
    require(set(weights) == set(active_repos),
            "Weights must cover exactly the active repositories; missing or inactive entries found.")
    require(sum(yes for yes, _ in weights.values()) == total_yes, "Repository Yes counts do not match total Yes.")
    require(sum(bps for _, bps in weights.values()) == 10000, "Display basis points must total 10000.")
    return total_yes, weights


def merger_identity(body):
    if not isinstance(body, dict) or body.get("status") != "github_user_candidate":
        return None
    numeric_id, user = body.get("github_user_id"), body.get("login")
    require(body.get("account_type") == "User" and type(numeric_id) is int and numeric_id > 0,
            "Invalid GitHub User merger identity.")
    return (login(user), numeric_id)


def valid_id(value):
    return type(value) is int and value > 0


def score_ledger(ledger, year, merges):
    eligible = {key: row for key, row in merges.items() if row["opener_id"] is not None}
    unresolved = sorted(key for key, row in eligible.items() if row["merger"] is None)
    if ledger is None:
        return {"status": "not_supplied", "scored_pr_count": 0, "missing_work_keys": sorted(eligible),
                "unresolved_merger_work_keys": unresolved}, {}
    require(isinstance(ledger, dict) and ledger.get("schema") == "nextcontribution.effort-ledger.v1"
            and type(ledger.get("year")) is int and ledger["year"] == year
            and ledger.get("timezone") == "Europe/Istanbul" and ledger.get("target_branch") == "main"
            and ledger.get("organization") == ORG, "Effort score ledger must match the closed HCC main year.")
    rows = ledger.get("records")
    require(isinstance(rows, list), "Effort score records must be a list.")
    scores = {}
    for row in rows:
        require(isinstance(row, dict), "Invalid effort score record.")
        repo, number = row.get("repository"), row.get("pull_request_number")
        require(isinstance(repo, str) and REPOSITORY.fullmatch(repo) and type(number) is int and number > 0,
                "Invalid effort score PR key.")
        key = f"{repo.casefold()}#{number}"
        require(key not in scores, "Duplicate or conflicting score for the same PR.")
        require(key in eligible, "Score record does not match an eligible personal-opener main merge.")
        expected = eligible[key]
        login(row.get("github_login"))  # display label, not identity; GitHub logins can change
        opener_id = row.get("github_opener_id")
        require(valid_id(opener_id) and opener_id == expected["opener_id"]
                and event_time(row.get("merged_at")) == expected["timestamp"],
                "Score account ID or merge timestamp does not match the main merge evidence.")
        merger = expected["merger"]
        require(merger is not None, "Score cannot be accepted without a GitHub User merger.")
        require(login(row.get("scored_by")) == merger[0], "Score author does not match the GitHub merger.")
        scorer_id = row.get("scored_by_github_user_id")
        if scorer_id is not None:
            require(type(scorer_id) is int and scorer_id == merger[1],
                    "Score author stable ID does not match the GitHub merger.")
        score = row.get("effort_score")
        require(type(score) is int and 1 <= score <= 100, "Effort score must be an integer from 1 to 100.")
        scores[key] = score
    missing = sorted(eligible.keys() - scores.keys())
    return {"status": "incomplete" if missing else "complete", "scored_pr_count": len(scores),
            "missing_work_keys": missing, "unresolved_merger_work_keys": unresolved}, scores


def weighted_report(manifest, year, repo_totals, org_snapshot, gaps, score_status, labels, unresolved_ids):
    if manifest is None:
        return {"status": "not_calculated_no_annual_weights", "participants": []}
    total_yes, weights = weights_for(manifest, year, repo_totals)
    blockers = []
    if not org_snapshot:
        blockers.append("not_organization_all_openers")
    if gaps:
        blockers.append("reported_repository_coverage_gaps")
    if unresolved_ids:
        blockers.append("unresolved_personal_opener_ids")
    if score_status != "complete":
        blockers.append("approved_effort_scores_incomplete")
    if any(weights[repo][0] and not data["counted_personal_github_account_units"]
           for repo, data in repo_totals.items()):
        blockers.append("active_repository_has_no_counted_personal_accounts")
    rows = [{"repository": repo, "yes_votes": yes, "weight_basis_points": bps,
             "exact_repository_weight": exact(Fraction(yes, total_yes))}
            for repo, (yes, bps) in sorted(weights.items())]
    if blockers:
        return {"status": "blocked", "reasons": blockers, "total_yes": total_yes, "weight_basis_points_display_only": True, "repositories": rows, "participants": []}
    accounts = defaultdict(Fraction)
    breakdown = defaultdict(list)
    for repo, (yes, _) in sorted(weights.items()):
        data = repo_totals[repo]
        counted = sum(data["effort_points_by_account"].values())
        if not yes and not counted:
            continue
        for account, units in sorted(data["effort_points_by_account"].items()):
            share = Fraction(units * yes, counted * total_yes)
            accounts[account] += share
            breakdown[account].append({"repository": repo, "weighted_share": exact(share)})
    require(sum(accounts.values(), Fraction()) == 1, "Weighted shares do not reconcile.")
    return {"status": "calculated_visible_scope_only", "total_yes": total_yes, "repositories": rows,
            "participants": [{"account": labels[account][2], "github_opener_id": int(account), "weighted_share": exact(share),
                              "weighted_percent": exact(100 * share), "components": breakdown[account]}
                             for account, share in sorted(accounts.items(), key=lambda item: (labels[item[0]][2], int(item[0])))]}


def summarize(source, as_of=None, repository_weights=None, effort_ledger=None):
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
            if item["status"] not in {"scanned", "created_after_window", "main_not_present_at_scan"}}
    excluded = {name: item["status"] for name, item in repos.items()
                if item["status"] in {"created_after_window", "main_not_present_at_scan"}}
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
        actor_id = None
        if row.get("github_opener_type") == "User":
            raw_login, raw_id = row.get("github_opener_login"), row.get("github_opener_id")
            actor = login(raw_login) if isinstance(raw_login, str) and ACCOUNT.fullmatch(raw_login) else None
            if valid_id(raw_id) and actor is not None:
                actor_id = raw_id
                status = "github_personal_account_opener"
            else:
                status = "unresolved_personal_opener_identity"
        elif row.get("github_opener_type") == "Bot":
            actor, status = None, "unresolved_bot_opener"
        else:
            actor, status = None, "unresolved_missing_or_unknown_opener"
        if actor_filter is not None:
            require(actor == actor_filter, "Single-login snapshot includes a different or unidentified opener.")
        rec = {"timestamp": timestamp, "sha": sha, "opener": actor, "opener_id": actor_id, "status": status,
               "merger": merger_identity(row.get("merger"))}
        if key in merges:
            require(merges[key] == rec, "Conflicting copies of the same main merge.")
            continue
        rev_key = (repo.casefold(), sha)
        require(rev_key not in revisions, "Two PRs reference the same main merge revision; reconcile before reporting.")
        revisions[rev_key] = key
        merges[key] = rec
    score_status, scores = score_ledger(effort_ledger, year, merges)
    accounts = defaultdict(int)
    unresolved = defaultdict(int)
    labels = {}
    unresolved_ids = []
    repo_totals = {}
    details = []
    for key in sorted(merges):
        r = merges[key]
        repo = key.rsplit("#", 1)[0]
        totals = repo_totals.setdefault(repo, {"main_merged_pr_count": 0,
            "counted_personal_github_account_units": 0, "units_by_account": {}, "unresolved_openers_by_reason": {},
            "effort_points_by_account": {}, "total_recorded_effort_points": 0})
        totals["main_merged_pr_count"] += 1
        line = {"work_key": key, "merged_at": r["timestamp"].isoformat(),
                "main_merge_commit": r["sha"], "attribution": r["status"]}
        if r["opener_id"] is None:
            if r["status"] == "unresolved_personal_opener_identity":
                unresolved_ids.append(key)
            unresolved[r["status"]] += 1
            reasons = totals["unresolved_openers_by_reason"]
            reasons[r["status"]] = reasons.get(r["status"], 0) + 1
        else:
            actor_key = str(r["opener_id"])
            label = (r["timestamp"], key, r["opener"])
            labels[actor_key] = max(labels.get(actor_key, label), label)
            accounts[actor_key] += 1
            totals["counted_personal_github_account_units"] += 1
            units_by_account = totals["units_by_account"]
            units_by_account[actor_key] = units_by_account.get(actor_key, 0) + 1
            line["account"] = r["opener"]
            line["github_opener_id"] = r["opener_id"]
            if key in scores:
                score = scores[key]
                line["recorded_effort_score"] = score
                points = totals["effort_points_by_account"]
                points[actor_key] = points.get(actor_key, 0) + score
                totals["total_recorded_effort_points"] += score
        details.append(line)
    imported, counted = len(merges), sum(accounts.values())
    require(counted + sum(unresolved.values()) == imported, "Imported work units do not reconcile.")
    return {"schema": "nextcontribution.annual-main-effort-summary.v1", "status": "automatic_github_account_count",
            "year": year, "timezone": "Europe/Istanbul", "organization_discovery": org,
            "account_scope": account_scope, "visible_scope_only": True,
            "scope_status": ("single_login_not_an_org_denominator" if actor_filter else
                             "visible_scope_with_reported_gaps" if gaps else "all_openers_in_scanned_repositories"),
            "repositories": repos, "coverage_gaps": gaps, "excluded_repositories": excluded, "main_merged_pr_count": imported,
            "counted_personal_github_account_units": counted,
            "unresolved_openers_by_reason": dict(unresolved),
            "participants": [{"account": labels[account][2], "github_opener_id": int(account),
                              "main_merged_pr_units": amount,
                              "share_of_counted_account_units": exact(Fraction(amount, counted)),
                              "percent_of_counted_account_units": exact(Fraction(100 * amount, counted))}
                             for account, amount in sorted(accounts.items(), key=lambda item: (labels[item[0]][2], int(item[0])))],
            "active_repository_counts": repo_totals, "effort_scoring": score_status,
            "unresolved_personal_opener_id_work_keys": unresolved_ids,
            "repository_weighting": weighted_report(
                repository_weights, year, repo_totals,
                account_scope == "all_openers" and org == ORG
                and scope.get("kind") == "organization_visible_to_credentials", gaps, score_status["status"], labels, unresolved_ids),
            "work_units": details}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--candidates", required=True, help="Private scanner output, merged-PR-only mode.")
    p.add_argument("--repository-weights", help="Private approved annual repository weights JSON; omitted for raw counts.")
    p.add_argument("--effort-ledger", help="Private trusted 1–100 effort scores for qualifying merges.")
    p.add_argument("--output", required=True, help="New private annual summary filename.")
    a = p.parse_args(argv)
    try:
        require(not any(os.environ.get(k) for k in ("CI", "GITHUB_ACTIONS")),
                "Public CI accepts only synthetic tests; use an authorized private runner for reports.")
        weights = read(a.repository_weights) if a.repository_weights else None
        require(not a.repository_weights or isinstance(weights, dict), "Invalid repository weight manifest.")
        ledger = read(a.effort_ledger) if a.effort_ledger else None
        require(not a.effort_ledger or isinstance(ledger, dict), "Invalid effort score ledger.")
        report = summarize(read(a.candidates), repository_weights=weights, effort_ledger=ledger)
        save(private(a.output), report)
    except (Invalid, OSError, ValueError) as e:
        p.exit(1, (str(e) if isinstance(e, Invalid) else "Invalid input or private output is unavailable.")
               + " No new effort report was written.\n")
    print("Private GitHub account effort count saved. No benefit or allocation was calculated.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
