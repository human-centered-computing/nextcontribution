#!/usr/bin/env python3
"""Compute a draft annual NextLifeCoin allocation from approved evidence, offline."""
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
SUPPLY = 10_000_000_000
AXES = ("effort", "human_benefit")
IDENT = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,95}")
REPO = re.compile(r"human-centered-computing/[A-Za-z0-9_.-]+")
REV = re.compile(r"[0-9a-f]{40}")


class ValidationError(ValueError):
    pass


def check(condition, msg):
    if not condition:
        raise ValidationError(msg)


def fields(obj, keys, label):
    check(isinstance(obj, dict) and set(obj) == set(keys.split()), f"Invalid {label} fields.")
    return obj


def unique_json(pairs):
    out = {}
    for key, value in pairs:
        check(key not in out, "Duplicate JSON object key.")
        out[key] = value
    return out


def token(value, label):
    check(isinstance(value, str) and IDENT.fullmatch(value), f"Invalid {label}.")
    return value


def natural(value, label, limit=10**12):
    check(type(value) is int and 0 < value <= limit, f"Invalid {label}.")
    return value


def instant(value, label):
    check(isinstance(value, str), f"Invalid {label}.")
    try:
        stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise ValidationError(f"Invalid {label}.") from None
    check(stamp.tzinfo is not None, f"Timezone required for {label}.")
    return stamp.astimezone(ZONE)


def approval(value, not_before, now, decision_ids, participants=()):
    a = fields(value, "id reviewer approved_at", "approval")
    key = token(a["id"], "approval ID").casefold()
    reviewer = token(a["reviewer"], "reviewer").casefold()
    check(key not in decision_ids, "Duplicate approval ID.")
    check(reviewer not in participants, "Reviewer cannot approve their own allocation.")
    check(not_before <= instant(a["approved_at"], "approval time") <= now,
          "Approval must follow evidence and cannot be in the future.")
    decision_ids.add(key)


def opening_supply(value):
    check(isinstance(value, str) and re.fullmatch(r"[0-9]{1,11}(?:\.[0-9]{1,18})?", value),
          "Opening supply must be a nonnegative decimal string.")
    amount = Fraction(value)
    check(amount <= SUPPLY, "Opening supply exceeds the design supply.")
    return amount


def exact(value):
    return {"numerator": str(value.numerator), "denominator": str(value.denominator)}


def calculate(manifest, as_of=None):
    now = (as_of or datetime.now(timezone.utc)).astimezone(ZONE)
    m = fields(manifest, "schema year opening_supply policy records", "manifest")
    check(m["schema"] == "nextcontribution.approved-year.v1", "Unsupported input schema.")
    year = m["year"]
    check(type(year) is int and 2008 <= year < now.year, "Only closed Istanbul calendar years are eligible.")
    start, end = (datetime(y, 1, 1, tzinfo=ZONE) for y in (year, year+1))
    opening = opening_supply(m["opening_supply"])
    pool = opening / 10
    p = fields(m["policy"], "effort_bps human_benefit_bps approval", "pool policy")
    effort, benefit = [natural(p[f"{axis}_bps"], f"{axis} split", 9999) for axis in AXES]
    check(effort + benefit == 10000, "The two approved pool shares must total 10,000 basis points.")
    decisions = set()
    approval(p["approval"], datetime(2008, 1, 1, tzinfo=ZONE), now, decisions)
    portions = dict(zip(AXES, (Fraction(effort, 10000), Fraction(benefit, 10000))))
    weights = {axis: defaultdict(Fraction) for axis in AXES}
    claim_keys, evidence_keys, effort_sources = set(), set(), set()
    check(isinstance(m["records"], list) and len(m["records"]) <= 100000, "Invalid records list.")
    for row in m["records"]:
        r = fields(row, "claim_id evidence_id axis points observed_at source credits approval", "approved record")
        axis = r["axis"]
        check(isinstance(axis, str) and axis in AXES, "Invalid assessment axis.")
        claim = (axis, token(r["claim_id"], "claim ID").casefold())
        check(claim not in claim_keys, "Duplicate claim within assessment axis.")
        claim_keys.add(claim)
        evidence = (axis, token(r["evidence_id"], "approved evidence ID").casefold())
        check(evidence not in evidence_keys, "Duplicate evidence within assessment axis.")
        evidence_keys.add(evidence)
        weight = natural(r["points"], "approved points")
        observed = instant(r["observed_at"], "assessment event time")
        check(start <= observed < end, "Assessment event is outside the requested Istanbul year.")
        s = fields(r["source"], "repository branch kind locator revision main_at", "main evidence reference")
        repo = s["repository"]
        check(isinstance(repo, str) and REPO.fullmatch(repo) and repo.split("/")[1] not in (".", ".."),
              "Source must be an HCC repository.")
        check(s["branch"] == "main", "Only literal main branches are eligible.")
        check(isinstance(s["revision"], str) and REV.fullmatch(s["revision"]), "Full main revision required.")
        kind, locator = s["kind"], s["locator"]
        if kind == "merged_pr":
            natural(locator, "merged PR number")
        else:
            check(kind == "direct_commit" and locator == s["revision"], "Invalid main event; use merged PR or direct commit.")
        main_time = instant(s["main_at"], "reviewed main-entry time")
        check(main_time <= observed, "The linked main event cannot follow the assessment event.")
        if axis == "effort":
            check(main_time == observed, "Effort is attributed to the verified main-entry date.")
            # One grouped effort assessment per main change; common squash-merge
            # commits cannot also create their own effort assessment.
            keys = {(repo.casefold(), "revision", s["revision"]), (repo.casefold(), kind, str(locator))}
            check(not keys.intersection(effort_sources), "Duplicate main change in effort assessment.")
            effort_sources.update(keys)
        check(isinstance(r["credits"], list) and r["credits"], "Approved participant shares are required.")
        credits = {}
        for c in r["credits"]:
            entry = fields(c, "account share_bps", "participant credit")
            account = token(entry["account"], "account handle").casefold()
            check(account not in credits, "Duplicate participant in one approval.")
            credits[account] = natural(entry["share_bps"], "participant credit", 10000)
        check(sum(credits.values()) == 10000, "Approved participant credits must total 10,000 basis points.")
        approval(r["approval"], observed, now, decisions, credits)
        for account, percent in credits.items():
            weights[axis][account] += Fraction(weight * percent, 10000)
    totals = {k: sum(weights[k].values(), Fraction()) for k in AXES}
    check(all(totals[k] > 0 for k in AXES), "Both axis totals must be positive; no redistribution or draft output.")
    accounts = sorted(set().union(*(weights[k] for k in AXES)))
    results = []
    for account in accounts:
        detail, amount = {}, Fraction()
        for axis in AXES:
            w = weights[axis].get(account, Fraction())
            share = w / totals[axis]
            coins = pool * portions[axis] * share
            detail[axis] = {"weight": exact(w), "share_of_axis": exact(share), "draft_coins": exact(coins)}
            amount += coins
        results.append({"account": account, **detail, "draft_total_coins": exact(amount)})
    check(sum((Fraction(int(x["draft_total_coins"]["numerator"]), int(x["draft_total_coins"]["denominator"]))
               for x in results), Fraction()) == pool, "Reconciliation failed.")
    return {"schema": "nextcontribution.nextlifecoin-draft.v1", "status": "draft_not_an_authorization",
            "year": year, "timezone": "Europe/Istanbul", "window_start_inclusive": start.isoformat(),
            "window_end_exclusive": end.isoformat(), "opening_supply": exact(opening), "annual_pool": exact(pool),
            "closing_supply_if_distributed": exact(opening - pool), "policy_approval_id": p["approval"]["id"],
            "axes": {k: {"approved_pool_share": exact(portions[k]), "approved_weight_total": exact(totals[k]),
                         "draft_pool": exact(pool * portions[k])} for k in AXES},
            "approved_record_count": len(m["records"]), "participants": results}


def private_path(value):
    path = Path(value).expanduser().resolve()
    check(path.parent.is_dir(), "Private output directory must exist.")
    check(not any((parent / ".git").exists() for parent in (path.parent, *path.parent.parents)),
          "Keep private records outside Git checkouts.")
    return path


def save_private(path, data):
    descriptor, tmp = tempfile.mkstemp(prefix=".annual-draft-", dir=path.parent)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, sort_keys=True)
            f.write("\n")
        os.link(tmp, path)  # Atomic, owner-only creation; never overwrite a prior draft.
    finally:
        os.unlink(tmp)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--approved", required=True, help="Owner-controlled JSON reviewed manifest outside Git.")
    p.add_argument("--output", required=True, help="New owner-only draft JSON outside Git.")
    a = p.parse_args(argv)
    try:
        check(not any(os.environ.get(k) for k in ("CI", "GITHUB_ACTIONS")),
              "Real calculation is local-only; public CI runs synthetic tests.")
        source = private_path(a.approved)
        target = private_path(a.output)
        with source.open(encoding="utf-8") as f:
            manifest = json.load(f, object_pairs_hook=unique_json)
        save_private(target, calculate(manifest))
    except (ValueError, OSError) as error:
        if isinstance(error, ValidationError):
            p.exit(1, f"{error} No new draft was written.\n")
        p.exit(1, "Unable to read the approved manifest or create a new draft. No new draft was written.\n")
    print("Private draft saved. No allocation or issuance was authorized.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
