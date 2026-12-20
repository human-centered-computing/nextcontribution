#!/usr/bin/env python3
"""Local, private recorder for an individual scored HCC main merge."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import stat
import tempfile
from datetime import datetime

from github_effort import LOGIN, UTC, ISTANBUL, ScanError, gh_get, iso, repo_name, timestamp

ORG = "human-centered-computing"
SCHEMA = "nextcontribution.effort-ledger.v1"
ROSTER = "nextcontribution.effort-scorer-roster.v1"

def require(ok, message):
    if not ok:
        raise ScanError(message)

def positive(value):
    return type(value) is int and value > 0

def account(value):
    if not isinstance(value, dict):
        return None
    login, ident = value.get("login"), value.get("id")
    if value.get("type") == "User" and isinstance(login, str) and LOGIN.fullmatch(login) and positive(ident):
        return login, ident
    return None

def private_path(path):
    path = Path(path).expanduser().absolute()
    require(not path.is_symlink(), "Private input/output cannot be a symbolic link.")
    path = path.parent.resolve(strict=True) / path.name
    parent = path.parent.stat()
    require(parent.st_uid == os.getuid() and not parent.st_mode & 0o077,
            "Use an existing directory accessible only by its owner (chmod 700).")
    require(not any((p / ".git").exists() for p in (path.parent, *path.parent.parents)),
            "Do not use a path inside any Git worktree.")
    return path

def descriptor(path, flags, mode=0o600):
    fd = os.open(path, flags | os.O_NOFOLLOW | os.O_NONBLOCK, mode)
    info = os.fstat(fd)
    if not (stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid()
            and not info.st_mode & 0o077 and info.st_nlink == 1):
        os.close(fd)
        raise ScanError("Private files must be owner-only regular files with no other links.")
    return fd

def no_duplicate_keys(pairs):
    value = {}
    for key, item in pairs:
        require(key not in value, "Duplicate JSON keys in private input.")
        value[key] = item
    return value

def read(path):
    with os.fdopen(descriptor(path, os.O_RDONLY), encoding="utf-8") as stream:
        return json.load(stream, object_pairs_hook=no_duplicate_keys)

def metadata(get, repo, number, year):
    item = get(f"repos/{repo}/pulls/{number}", {})
    require(isinstance(item, dict), "Unexpected GitHub pull detail.")
    base = item.get("base") or {}
    canonical = (base.get("repo") or {}).get("full_name")
    sha = item.get("merge_commit_sha")
    require(isinstance(canonical, str) and canonical.casefold() == repo
            and base.get("ref") == "main" and item.get("number") == number and positive(item.get("id"))
            and item.get("state") == "closed" and item.get("merged") is True
            and isinstance(sha, str) and len(sha) == 40 and all(c in "0123456789abcdef" for c in sha),
            "GitHub does not confirm this exact pull request was merged into HCC main.")
    merged = timestamp(item.get("merged_at"))
    require(merged.astimezone(ISTANBUL).year == year, "GitHub merge is not in the selected Istanbul year.")
    return item, iso(merged)

def scorer(get, merged_by, roster):
    actor = account(get("user", {}))
    require(actor is not None and merged_by is not None
            and (actor[0].casefold(), actor[1]) == (merged_by[0].casefold(), merged_by[1]),
            "Only the actual GitHub merge operator's authenticated account may score the PR.")
    require(isinstance(roster, dict) and roster.get("schema") == ROSTER
            and roster.get("organization") == ORG and isinstance(roster.get("verified_human_github_ids"), list),
            "A trusted private verified-human roster is required.")
    ids = roster["verified_human_github_ids"]
    require(all(positive(x) for x in ids) and len(set(ids)) == len(ids) and actor[1] in ids,
            "The authenticated GitHub merge operator is not on the verified-human roster.")
    return actor

def apply(ledger, repo, number, year, item, merged, now, score=None, actor=None, reason=None):
    header = {"schema": SCHEMA, "year": year, "timezone": "Europe/Istanbul",
              "organization": ORG, "target_branch": "main"}
    if ledger is None:
        ledger = {**header, "status": "private_rolling", "records": [], "pending_records": []}
    require(isinstance(ledger, dict) and all(ledger.get(k) == v for k,v in header.items())
            and type(ledger.get("year")) is int, "Wrong private ledger scope.")
    records = ledger.get("records")
    pending = ledger.get("pending_records", [])
    require(isinstance(records, list) and isinstance(pending, list), "Invalid private ledger records.")
    entries = {}
    for row in records + pending:
        require(isinstance(row, dict) and isinstance(row.get("repository"), str)
                and positive(row.get("pull_request_number")), "Malformed private ledger record.")
        key = row["repository"].casefold(), row["pull_request_number"]
        require(key not in entries, "Duplicate private ledger record.")
        entries[key] = row
    old = entries.get((repo, number))
    opener, merger = account(item.get("user")), account(item.get("merged_by"))
    source = {"repository": repo, "pull_request_number": number, "merged_at": merged,
              "github_pull_request_id": item["id"], "main_merge_commit": item["merge_commit_sha"],
              "source": f"https://github.com/{repo}/pull/{number}",
              "github_login": opener[0] if opener else None, "github_opener_id": opener[1] if opener else None,
              "merged_by": merger[0] if merger else None, "merged_by_github_user_id": merger[1] if merger else None}
    if old:
        require(all(old.get(k) == source[k] for k in ("merged_at", "github_pull_request_id", "main_merge_commit")),
                "Stored source differs from GitHub; reconcile privately before changing this entry.")
        for field in ("github_opener_id", "merged_by_github_user_id"):
            require(old.get(field) in (None, source[field]), "Stored account identity differs from GitHub.")
    when = iso(now)
    require(timestamp(merged) <= now.astimezone(UTC), "GitHub merge timestamp is in the future.")
    if score is None:
        if old:
            return ledger, "unchanged"
        ledger["pending_records"] = pending + [{**source, "status": "pending", "recorded_at": when,
            "source_history": [{"event": "recorded", "recorded_at": when, **source}]}]
        ledger["status"] = "private_rolling"
        return ledger, "pending"
    require(type(score) is int and 1 <= score <= 100, "Score must be a whole number from 1 to 100.")
    require(opener is not None and actor is not None and merger is not None and actor[1] == merger[1],
            "A valid PR opener and a verified authenticated merger are required.")
    previous = old.get("effort_score") if old else None
    if previous == score:
        return ledger, "unchanged"
    if previous is not None:
        require(isinstance(reason, str) and 0 < len(reason.strip()) <= 500, "A correction needs a reason of up to 500 characters.")
    else:
        require(reason is None, "A correction reason is only for changing an existing score.")
    history = old.get("score_history", []) if old else []
    source_history = old.get("source_history", []) if old else []
    require(isinstance(history, list) and isinstance(source_history, list), "Invalid private ledger history.")
    if previous is not None:
        require(history and history[-1].get("effort_score") == previous, "Existing score history needs reconciliation.")
    event = {"event": "corrected" if previous is not None else "scored", "previous_score": previous,
             "effort_score": score, "scored_at": when, "scored_by": actor[0], "scored_by_github_user_id": actor[1]}
    if reason:
        event["reason"] = reason.strip()
    ledger["records"] = [r for r in records if r is not old] + [{**source, **event,
        "recorded_at": old.get("recorded_at", when) if old else when,
        "score_history": history + [event], "status": "scored",
        "source_history": source_history + [{"event": "verified", "recorded_at": when, **source}]}]
    ledger["pending_records"] = [r for r in pending if r is not old]
    ledger["status"] = "private_rolling"
    return ledger, event["event"]

def transaction(path, update):
    path = private_path(path)
    lock = descriptor(path.with_name(path.name + ".lock"), os.O_RDWR | os.O_CREAT)
    try:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            original = read(path)
        except FileNotFoundError:
            original = None
        updated, status = update(original)
        if status == "unchanged":
            return status
        with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, prefix=".effort-", encoding="utf-8",
                                         delete=False) as stream:
            draft = stream.name
            try:
                json.dump(updated, stream, ensure_ascii=False, indent=2)
                stream.write("\n")
                stream.flush()
                os.fsync(stream.fileno())
                os.replace(draft, path)
                directory = os.open(path.parent, os.O_RDONLY)
                try:
                    os.fsync(directory)
                finally:
                    os.close(directory)
            finally:
                Path(draft).unlink(missing_ok=True)
        return status
    finally:
        os.close(lock)

def main():
    import sys
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo", required=True, type=repo_name)
    p.add_argument("--pr", type=int, required=True)
    p.add_argument("--year", type=int, required=True)
    p.add_argument("--ledger", type=Path, required=True)
    action = p.add_mutually_exclusive_group(required=True)
    action.add_argument("--pending", action="store_true")
    action.add_argument("--score", type=int)
    p.add_argument("--human-roster", type=Path)
    p.add_argument("--correction-reason-file", type=Path,
                   help="Owner-only text file; do not pass a private correction in shell arguments.")
    a = p.parse_args()
    try:
        require(not os.environ.get("CI") and not os.environ.get("GITHUB_ACTIONS"), "Live writes are local-only.")
        require(a.repo.startswith(ORG + "/") and positive(a.pr), "Use an HCC repository and positive PR number.")
        now = datetime.now(UTC)
        require(2008 <= a.year <= now.astimezone(ISTANBUL).year, "Use an existing Istanbul calendar year.")
        require(a.ledger.name == "effort.json" and a.ledger.parent.name == str(a.year),
                "Use the private path YEAR/effort.json to maintain one rolling ledger.")
        require((a.score is None and a.human_roster is None and a.correction_reason_file is None)
                or (a.score is not None and 1 <= a.score <= 100 and a.human_roster is not None),
                "Scoring requires 1–100 and the private human roster.")
        item, merged = metadata(gh_get, a.repo, a.pr, a.year)
        actor, reason = None, None
        if a.score is not None:
            actor = scorer(gh_get, account(item.get("merged_by")), read(private_path(a.human_roster)))
            if a.correction_reason_file is not None:
                with os.fdopen(descriptor(private_path(a.correction_reason_file), os.O_RDONLY), encoding="utf-8") as stream:
                    reason = stream.read(1000)
        result = transaction(a.ledger, lambda old: apply(old, a.repo, a.pr, a.year, item, merged, now,
                                                        score=a.score, actor=actor, reason=reason))
    except ScanError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        print("Private ledger update failed; check input format and filesystem permissions.", file=sys.stderr)
        return 1
    print(f"Private ledger: {result}.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
