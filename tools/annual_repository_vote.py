#!/usr/bin/env python3
"""Tally pre-verified HCC annual repository Yes/No ballots privately, without GitHub access."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from zoneinfo import ZoneInfo

ORG = "human-centered-computing"
TZ_NAME = "Europe/Istanbul"
TZ = ZoneInfo(TZ_NAME)
MEMBERS = "nextcontribution.annual-repository-vote-members.v1"
ELIGIBLE = "nextcontribution.annual-repository-vote-eligibility.v1"
BALLOTS = "nextcontribution.annual-repository-vote-ballots.v1"
OUTPUT = "nextcontribution.annual-repository-weights.v1"
REPO_NAME = re.compile(r"[A-Za-z0-9_.-]{1,100}", re.ASCII)
LOGIN = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?", re.ASCII)
OPAQUE = re.compile(r"[A-Za-z0-9._:-]{1,128}", re.ASCII)

class VoteError(ValueError):
    """Invalid or unresolved input; no weight manifest can be produced."""

class NoValidBallots(VoteError):
    def __init__(self, reasons):
        super().__init__("No valid ballots; no repository weight manifest.")
        self.reasons = dict(sorted(reasons.items()))

class NoYesVotes(VoteError):
    pass

def need(condition, message):
    if not condition:
        raise VoteError(message)

def schema_check(record, schema, year):
    need(isinstance(record, dict)
         and record.get("schema") == schema
         and record.get("organization") == ORG
         and record.get("timezone") == TZ_NAME
         and type(record.get("year")) is int and record["year"] == year,
         "Snapshot schema, year, organization or timezone does not match.")

def stamp(value):
    need(isinstance(value, str) and "T" in value, "Invalid ballot timestamp.")
    try:
        result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise VoteError("Invalid ballot timestamp.") from None
    need(result.tzinfo is not None, "A ballot timestamp lacks its timezone.")
    return result

def opaque(value):
    need(isinstance(value, str) and OPAQUE.fullmatch(value), "Invalid snapshot or human reference.")
    return value

def slug(value):
    need(isinstance(value, str), "Invalid repository key.")
    owner, sep, name = value.lower().partition("/")
    need(sep and owner == ORG and name not in {".", ".."} and REPO_NAME.fullmatch(name),
         "Repository is outside HCC or has an invalid name.")
    return owner + "/" + name

def repos_from(values):
    need(isinstance(values, list) and len(values) > 0, "No eligible repositories supplied.")
    names = [slug(value) for value in values]
    need(len(set(names)) == len(names), "Duplicate repository in an eligibility list.")
    return sorted(names)

def user_id(value):
    need(type(value) is int and value > 0, "Invalid GitHub member ID.")
    return value

def login(value):
    need(isinstance(value, str) and LOGIN.fullmatch(value), "Invalid GitHub member login.")
    return value.lower()

def trusted_members(snapshot):
    records = snapshot.get("members")
    need(isinstance(records, list) and records, "No verified human membership list supplied.")
    members = {}
    known_people, known_logins = set(), set()
    for member in records:
        need(isinstance(member, dict), "Invalid membership record.")
        ident = user_id(member.get("github_user_id"))
        account = login(member.get("github_login"))
        person = opaque(member.get("verified_person_key"))
        need(member.get("human_verified") is True
             and member.get("github_account_type") == "User"
             and member.get("membership_state") == "active",
             "Membership snapshot contains an account that is not a verified active human member.")
        need(ident not in members and account not in known_logins and person not in known_people,
             "Duplicate GitHub identity or verified person in the membership snapshot.")
        members[ident] = account
        known_people.add(person)
        known_logins.add(account)
    return members

def tally(membership, eligibility, ballot_bundle, year, now):
    need(type(year) is int and 2008 <= year <= 9998, "Invalid vote year.")
    need(now.tzinfo is not None, "A finalization time with timezone is required.")
    start = datetime(year, 12, 31, tzinfo=TZ)
    end = datetime(year + 1, 1, 1, tzinfo=TZ)
    need(now >= end, "The Istanbul December 31 voting window is not closed yet.")
    for obj, expected in ((membership, MEMBERS), (eligibility, ELIGIBLE), (ballot_bundle, BALLOTS)):
        schema_check(obj, expected, year)

    members = trusted_members(membership)
    repos = repos_from(eligibility.get("eligible_active_repositories"))
    need(opaque(membership.get("snapshot_id")) == opaque(ballot_bundle.get("membership_snapshot_id")),
         "Ballots do not match the verified membership snapshot.")
    need(opaque(eligibility.get("snapshot_id")) == opaque(ballot_bundle.get("eligibility_snapshot_id")),
         "Ballots do not match the final active repository snapshot.")
    need(repos == repos_from(ballot_bundle.get("eligible_active_repositories")),
         "Ballot repository list differs from the final eligible active repository list.")

    ballots = ballot_bundle.get("ballots")
    need(isinstance(ballots, list), "Invalid ballot bundle.")
    rejected = Counter()
    valid_by_person = defaultdict(list)
    for record in ballots:
        try:
            need(isinstance(record, dict), "Invalid ballot record.")
            voter = user_id(record.get("github_user_id"))
            account = login(record.get("github_login"))
        except VoteError:
            rejected["invalid_voter_identity"] += 1
            continue
        if members.get(voter) != account:
            rejected["not_verified_member"] += 1
            continue
        try:
            when = stamp(record.get("submitted_at"))
        except VoteError:
            rejected["invalid_timestamp"] += 1
            continue
        if not start <= when < end:
            rejected["outside_voting_window"] += 1
            continue
        answers = record.get("answers")
        if not isinstance(answers, dict):
            rejected["invalid_answers"] += 1
            continue
        normalized = {}
        reason = None
        for key, value in answers.items():
            try:
                repo = slug(key)
            except VoteError:
                reason = "ineligible_repository"
                break
            if repo not in repos:
                reason = "ineligible_repository"
                break
            if repo in normalized or type(value) is not bool:
                reason = "invalid_answers"
                break
            normalized[repo] = value
        if reason or set(normalized) != set(repos):
            rejected[reason or "incomplete_ballot"] += 1
            continue
        valid_by_person[voter].append(normalized)

    accepted = 0
    total = dict.fromkeys(repos, 0)
    for person_ballots in valid_by_person.values():
        if len(person_ballots) != 1:
            rejected["disputed_duplicate_ballot"] += len(person_ballots)
            continue
        accepted += 1
        for repo, yes in person_ballots[0].items():
            total[repo] += int(yes)
    if not accepted:
        raise NoValidBallots(rejected)

    denominator = sum(total.values())
    if not denominator:
        raise NoYesVotes("No Yes responses; no verified repository weights.")
    quota = {repo: divmod(yes * 10_000, denominator) for repo, yes in total.items()}
    result = {repo: bps for repo, (bps, _) in quota.items()}
    remainder = 10_000 - sum(result.values())
    # Largest-remainder DISPLAY rounding. Equal authoritative ratios stay equal.
    ordered = sorted(repos, key=lambda repo: (-quota[repo][1], repo))
    for repo in ordered[:remainder]:
        result[repo] += 1
    return {
        "schema": OUTPUT, "year": year, "timezone": TZ_NAME, "organization": ORG,
        "total_yes": denominator, "weight_basis_points_display_only": True,
        "repositories": [{"repository": repo, "yes_votes": total[repo],
                          "weight_basis_points": result[repo]} for repo in repos],
        "tally_summary": {"valid_ballots": accepted, "yes_responses": denominator,
                          "excluded_by_reason": dict(sorted(rejected.items()))},
    }

def duplicate_safe_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise VoteError("Duplicate JSON key in a source file.")
        obj[key] = value
    return obj

def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=duplicate_safe_object)

def private_path(value):
    path = value.expanduser().resolve()
    need(not any((folder / ".git").exists() for folder in [path.parent, *path.parent.parents]),
         "Keep vote data and reports outside Git checkouts.")
    return path

def write_private(path, data):
    fd, temporary = tempfile.mkstemp(prefix=".vote-", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        os.link(temporary, path)
    finally:
        os.unlink(temporary)

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--year", required=True, type=int)
    for arg in ("members", "active-repositories", "ballots", "output"):
        p.add_argument("--" + arg, required=True, type=Path)
    args = p.parse_args(argv)
    if any(os.environ.get(k) for k in ("CI", "GITHUB_ACTIONS")):
        p.error("Live vote data and weights must remain local, not in CI logs or artifacts.")
    try:
        output = private_path(args.output)
        need(output.parent.is_dir() and not output.exists(), "Choose a new report file in a private directory.")
        inputs = [read_json(private_path(path)) for path in (args.members, args.active_repositories, args.ballots)]
        result = tally(*inputs, args.year, datetime.now(timezone.utc))
        write_private(output, result)
    except NoValidBallots as err:
        p.exit(1, "No valid ballots; no weight manifest written. Exclusions: " +
               json.dumps(err.reasons, sort_keys=True) + "\n")
    except NoYesVotes:
        p.exit(1, "Valid ballots received no Yes responses; no weight manifest written.\n")
    except (OSError, ValueError):
        p.exit(1, "No weight manifest written. Check authorized snapshots, all ballot rules, "
                  "year-end closure and local output permissions.\n")
    print("Private repository weight manifest written. No participant records were printed.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
