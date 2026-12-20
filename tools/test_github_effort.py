import json
from datetime import datetime, timezone
from pathlib import Path
from subprocess import CompletedProcess
from unittest.mock import patch
import stat
import tempfile
import unittest

from github_effort import (EmptyRepository, ScanError, discover_org, gh_get, main,
                           pages, safe_write, scan, window, iso)

REPO = "example/module"
USER = {"type": "User", "login": "Candidate", "id": 101}
OTHER = {"type": "User", "login": "someone-else", "id": 102}
BOT = {"type": "Bot", "login": "Candidate"}
UTC = timezone.utc
NEXT_YEAR = datetime(2026, 12, 31, 21, 0, tzinfo=UTC)

def item(number, ident, date, user=USER, **extra):
    return {"id": ident, "number": number, "created_at": date, "user": user, **extra}

def rev(ident, date, user=USER, state="APPROVED"):
    return {"id": ident, "user": user, "submitted_at": date, "state": state}

class GitHubEffortTest(unittest.TestCase):
    def test_main_merge_gate_and_exact_annual_evidence_edges(self):
        root = "repos/" + REPO
        start = "2025-12-31T21:00:00Z"
        old = "2025-12-31T20:59:59Z"
        last = "2026-12-31T20:59:59Z"
        future = "2026-12-31T21:00:00Z"
        main_branch = {"ref": "main"}
        recorded = []
        pulls = [
            item(1, 1001, old, state="closed", base=main_branch),
            item(2, 1002, start, state="closed", base=main_branch, merged_at=last),
            item(3, 1003, start, state="closed", base=main_branch, merged_at=future),
            item(4, 1004, start, state="closed", base={"ref":"develop"}, merged_at=last),
            item(5, 1005, start, state="closed", base=main_branch, merged_at=None),
            item(6, 1006, start, state="open", base=main_branch, merged_at=None),
            item(7, 1007, old, OTHER, state="closed", base=main_branch, merged_at=last),
        ]
        issue = item(8, 3008, start, repository_url=f"https://api.github.com/repos/{REPO}")
        fixture = {
            root: {"default_branch": "develop"},
            root + "/branches": [{"name": "develop", "commit": {"sha": "4" * 40}},
                                 {"name": "main", "commit": {"sha": "5" * 40}}],
            root + "/pulls": pulls,
            root + "/pulls/1": {"merged_at": start},
            root + "/commits": [],
            root + "/pulls/1/reviews": [rev(2000, old), rev(2001, start), rev(2002, last),
                                       rev(2002, last), rev(2003, future), rev(2004, last, OTHER),
                                       rev(2005, last, BOT), rev(2006, last, state="DISMISSED"),
                                       rev(2007, None, state="PENDING")],
            root + "/pulls/2/reviews": [],
            root + "/pulls/7/reviews": [rev(2008, last)],
            root + "/issues/1/timeline": [{"event": "cross-referenced", "created_at": last,
                                          "source": {"type": "issue", "issue": issue}}],
            root + "/issues/2/timeline": [],
            root + "/issues/7/timeline": [],
        }
        def get(path, params):
            recorded.append((path, params))
            return fixture[path]
        report = scan(get, [REPO, REPO], "candidate", 2026, NEXT_YEAR)
        self.assertEqual(report["start_inclusive_utc"], start)
        self.assertEqual(report["end_exclusive_utc"], future)
        self.assertEqual(report["candidate_count"], 3)
        self.assertEqual(report["candidates_by_kind"], {"pull_request": 3})
        first, second, reviewed = report["candidates"]
        self.assertEqual(first["candidate_id"], REPO + "#1")
        self.assertEqual({e["github_id"] for e in first["evidence"]}, {1001, 3008, 2001, 2002})
        self.assertNotIn("opened_pull_request", {e["role"] for e in first["evidence"]})
        self.assertEqual(second["candidate_id"], REPO + "#2")
        self.assertEqual([e["role"] for e in second["evidence"]],
                         ["opened_pull_request", "merged_to_main_for_opener"])
        self.assertEqual([e["role"] for e in reviewed["evidence"]], ["submitted_review"])
        self.assertEqual(len(report["repositories"]), 1)
        self.assertNotIn("score", json.dumps(report))
        self.assertTrue(all(r["state"] == "unreviewed" for r in report["candidates"]))
        self.assertNotIn(root + "/issues", [path for path, _ in recorded])
        self.assertEqual(next(p["base"] for path, p in recorded if path.endswith("/pulls")), "main")

    def test_pinned_main_commits_dates_and_reconciliation(self):
        root = "repos/" + REPO
        visible = "2026-06-01T01:00:00Z"
        old = "2025-12-31T20:59:59Z"
        start = "2025-12-31T21:00:00Z"
        last = "2026-12-31T20:59:59Z"
        future = "2026-12-31T21:00:00Z"
        sha = lambda key: key * 40
        commits = [
            {"sha": sha(k), "author": user, "commit": {"author": {"date": when}}}
            for k, when, user in [("a", old, USER), ("b", start, USER),
                                  ("b", start, USER), ("c", last, USER),
                                  ("d", future, USER), ("e", visible, OTHER),
                                  ("f", visible, USER)]
        ]
        main = {"ref": "main", "repo": {"full_name": "Example/Module"}}
        feature = {"ref": "feature", "repo": {"full_name": REPO}}
        other_repo = {"ref": "main", "repo": {"full_name": "Other/Module"}}
        pulls = [
            item(1, 1001, old, state="closed", base=main, merged_at=visible),
            item(2, 1002, old, state="closed", base=feature, merged_at=visible),
            item(3, 1003, old, state="closed", base=main, merged_at=future),
            item(4, 1004, last, OTHER, state="closed", base=main, merged_at=last),
        ]
        fixture = {
            root: {"default_branch": "trunk", "has_issues": False},
            root + "/branches": [{"name":"trunk","commit":{"sha":sha("8")}},
                                 {"name":"main","commit":{"sha":sha("9")}}],
            root + "/pulls": pulls,
            root + "/commits": commits,
            root + "/commits/" + sha("b") + "/pulls": [pulls[0], pulls[0]],
            root + "/commits/" + sha("c") + "/pulls": [{"id": 903, "number": 90, "base": other_repo}, pulls[1]],
            root + "/commits/" + sha("f") + "/pulls": [pulls[0], pulls[3]],
        } | {root + f"/pulls/{i}/reviews": [] for i in (1, 4)}
        calls = []
        def get(path, params):
            calls.append((path, params))
            return fixture[path]
        result = scan(get, [REPO], "candidate", 2026, NEXT_YEAR)
        self.assertEqual(result["repositories"][0]["main_tip"], sha("9"))
        self.assertEqual(result["candidate_count"], 3)
        delivered, loose, ambiguous = result["candidates"]
        self.assertEqual(delivered["candidate_id"], REPO + "#1")
        self.assertEqual([e["role"] for e in delivered["evidence"]],
                         ["authored_main_commit", "merged_to_main_for_opener"])
        self.assertEqual(loose["candidate_id"], REPO + "@" + sha("c"))
        self.assertTrue(loose["requires_reconciliation"])
        self.assertEqual(ambiguous["related_qualifying_pr_numbers"], [1, 4])
        self.assertEqual(sum(path.endswith(sha("b") + "/pulls") for path, _ in calls), 1)
        self.assertEqual(next(p["sha"] for path, p in calls if path.endswith("/commits")), sha("9"))

    def test_org_discovery_paginates_and_rejects_foreign_repositories(self):
        def repo(i, owner="Example"):
            return {"id": i, "full_name": f"{owner}/r{i:03d}", "owner": {"login": owner},
                    "archived": i == 101}
        def get(path, params):
            self.assertEqual(path, "orgs/example/repos")
            self.assertEqual(params["type"], "all")
            return [repo(i) for i in range(1, 101)] if params["page"] == 1 else [repo(101)]
        result = discover_org(get, "example")
        self.assertEqual(len(result), 101)
        self.assertEqual(result[-1], "example/r101")
        with self.assertRaises(ScanError):
            discover_org(lambda *_: [repo(1, "Foreign")], "example")

    def test_org_coverage_no_main_no_fallback_and_new_repo(self):
        def get(path, _):
            fixture = {
                "repos/example/archived": {"default_branch": "trunk", "archived": True},
                "repos/example/archived/branches": [{"name":"trunk","commit":{"sha":"7" * 40}}],
                "repos/example/new": {"created_at": "2026-12-31T21:00:00Z"},
            }
            return fixture[path]
        report = scan(get, ["example/archived", "example/new"], "candidate", 2026, NEXT_YEAR, org="example")
        self.assertEqual(report["scope"], {
            "kind": "organization_visible_to_credentials", "organization": "example", "branch": "main",
            "merged_prs_only": False, "account_scope": "single_login",
            "repositories_in_scope": 2, "repositories_scanned": 0, "repositories_without_main": 1,
            "repositories_created_after_window": 1,
        })
        archived, new = report["repositories"]
        self.assertTrue(archived["archived"])
        self.assertEqual(archived["status"], "main_not_present_at_scan")
        self.assertEqual(new["status"], "created_after_window")
        self.assertIsNone(report["candidate_count"])
        self.assertNotIn("candidates", archived)

    def test_official_all_openers_qualifies_without_review_or_commit_calls(self):
        root = "repos/" + REPO
        main = {"ref": "main"}
        in_year = "2026-12-31T20:59:59Z"
        next_year = "2026-12-31T21:00:00Z"
        rows = [
            item(1, 1001, "2025-12-30T00:00:00Z", USER, base=main, state="closed", merged_at=in_year),
            item(2, 1002, in_year, {"login": "app[bot]", "type": "Bot"},
                 base=main, state="closed", merged_at=in_year, merge_commit_sha="2"*40),
            item(3, 1003, in_year, None, base=main, state="closed",
                 merged_at=in_year, merge_commit_sha="3"*40),
            item(4, 1004, in_year, OTHER, base=main, state="closed",
                 merged_at=next_year, merge_commit_sha="4"*40),
            item(5, 1005, in_year, OTHER, base={"ref":"develop"}, state="closed",
                 merged_at=in_year, merge_commit_sha="5"*40),
            item(6, 1006, in_year, OTHER, base=main, state="closed", merged_at=None),
        ]
        actors = [{"id": 9001, "login": "other-merger", "type": "User"},
                  {"id": 9002, "login": "app[bot]", "type": "Bot"}, None]
        details = {
            root + f"/pulls/{n}": {**rows[n-1], "base": {**main, "repo": {"full_name": REPO}},
                                   "merged": True, "merge_commit_sha": str(n)*40, "merged_by": actors[n-1]}
            for n in (1, 2, 3)
        }
        fixture = {root: {}, root + "/branches": [{"name": "main", "commit": {"sha": "9"*40}}],
                   root + "/pulls": rows, **details}
        # Even if the listing supplies an actor, only the detail is authoritative.
        rows[0]["merged_by"] = {"id": 9003, "login": "listing-actor", "type": "User"}
        def get(path, params):
            return fixture[path]
        report = scan(get, [REPO], None, 2026, NEXT_YEAR, merged_prs_only=True)
        self.assertIsNone(report["account"])
        self.assertEqual(report["scope"]["account_scope"], "all_openers")
        self.assertTrue(report["scope"]["merged_prs_only"])
        self.assertEqual(report["candidate_count"], 3)
        human, bot, unknown = report["candidates"]
        self.assertEqual(human["main_merge_commit"], "1"*40)
        self.assertEqual(human["github_opener_login"], "Candidate")
        self.assertEqual(human["github_opener_id"], 101)
        self.assertIsNone(unknown["github_opener_id"])
        original = fixture[root + "/pulls/1"]
        for invalid in (True, 0, -1, "101"):
            with self.subTest(invalid=invalid):
                fixture[root + "/pulls/1"] = {**original, "user": {**USER, "id": invalid}}
                result = scan(get, [REPO], None, 2026, NEXT_YEAR, merged_prs_only=True)
                self.assertIsNone(result["candidates"][0]["github_opener_id"])
        fixture[root + "/pulls/1"] = {**original, "user": OTHER}
        with self.assertRaisesRegex(ScanError, "opener identity changed"):
            scan(get, [REPO], None, 2026, NEXT_YEAR, merged_prs_only=True)
        fixture[root + "/pulls/1"] = original
        self.assertEqual(human["merger"], {"status": "github_user_candidate", "github_user_id": 9001,
                                         "login": "other-merger", "account_type": "User"})
        self.assertEqual(bot["merger"]["status"], "non_user_account")
        self.assertEqual(unknown["merger"], {"status": "unresolved", "github_user_id": None,
                                           "login": None, "account_type": None})
        for bad in ({"id": 9999}, {"number": 99}, {"base": {"ref": "develop", "repo": {"full_name": REPO}}},
                    {"base": {"ref": "main", "repo": {"full_name": "example/other"}}},
                    {"merged_at": next_year}, {"merge_commit_sha": "8"*40}, {"merged": False}):
            with self.subTest(bad=bad):
                path = root + "/pulls/2"
                saved = fixture[path]
                fixture[path] = {**saved, **bad}
                with self.assertRaisesRegex(ScanError, "Merge evidence changed"):
                    scan(get, [REPO], None, 2026, NEXT_YEAR, merged_prs_only=True)
                fixture[path] = saved
        self.assertEqual(bot["opener_attribution_status"], "bot_or_nonhuman_or_unknown_account")
        self.assertEqual(unknown["opener_attribution_status"], "missing_opener")
        self.assertTrue(all(row["requires_human_verification"] for row in report["candidates"]))
        self.assertTrue(all(row["evidence"] == [{
            "role": "verified_main_merge", "github_id": int(row["candidate_id"].split("#")[-1]) + 1000,
            "occurred_at": in_year,
        }] for row in report["candidates"]))

    def test_official_single_login_no_automatic_merger_credit(self):
        root = "repos/" + REPO
        main = {"ref":"main"}
        when = "2026-01-02T00:00:00Z"
        rows = [
            item(1, 1001, when, OTHER, base=main, state="closed", merged_at=when,
                 merged_by=USER, merge_commit_sha="1"*40),
            item(2, 1002, when, USER, base=main, state="closed", merged_at=when,
                 merged_by=OTHER, merge_commit_sha="2"*40),
        ]
        fixture = {root: {"has_issues": False}, root + "/branches": [{"name":"main","commit":{"sha":"9"*40}}],
                   root + "/pulls":rows, root + "/pulls/2/reviews":[]}
        report = scan(lambda path, _: fixture[path], [REPO], "candidate", 2026, NEXT_YEAR,
                      merged_prs_only=True)
        self.assertEqual([row["candidate_id"] for row in report["candidates"]], [REPO+"#2"])
        self.assertEqual(report["candidates"][0]["github_opener_type"], "User")
        self.assertEqual(report["scope"]["account_scope"], "single_login")

    def test_empty_repository_requires_provider_status_and_message(self):
        endpoint = "repos/example/empty/commits"
        response = 'HTTP/2.0 409 Conflict\nContent-Type: application/json\n\n{"message":"Git Repository is empty."}'
        with patch("github_effort.subprocess.run", return_value=CompletedProcess([], 1, response)):
            with self.assertRaises(EmptyRepository):
                gh_get(endpoint, {})
        wrong = response.replace("Git Repository is empty.", "Another conflict.")
        with patch("github_effort.subprocess.run", return_value=CompletedProcess([], 1, wrong)):
            with self.assertRaises(ScanError) as error:
                gh_get(endpoint, {})
            self.assertNotIsInstance(error.exception, EmptyRepository)

    def test_org_and_repo_are_mutually_exclusive(self):
        with self.assertRaises(SystemExit) as error:
            main(["--org", "example", "--repo", REPO, "--login", "candidate",
                  "--year", "2026", "--output", "/not-used"], now=NEXT_YEAR)
        self.assertEqual(error.exception.code, 2)

    def test_partial_repository_scope_does_not_return_report(self):
        present_root = "repos/example/available"
        def get(path, _):
            if path == present_root:
                return {"default_branch": "main"}
            if path.startswith(present_root + "/"):
                return []
            raise ScanError("Cannot read this repository")
        with self.assertRaises(ScanError):
            scan(get, ["example/available", "example/unavailable"], "candidate", 2026, NEXT_YEAR)

    def test_page_two_and_repeat_detection(self):
        first = [{"id": i} for i in range(100)]
        def get(_, params):
            return first if params["page"] == 1 else [{"id": 100}]
        self.assertEqual(len(list(pages(get, "fixture"))), 101)
        with self.assertRaises(ScanError):
            list(pages(lambda *_: first, "fixture"))

    def test_window_and_open_year_cli_gate(self):
        self.assertEqual(tuple(map(iso, window(2026))),
                         ("2025-12-31T21:00:00Z", "2026-12-31T21:00:00Z"))
        with self.assertRaises(SystemExit) as error:
            main(["--repo", REPO, "--login", "candidate", "--year", "2026",
                  "--output", "/not-used"], now=datetime(2026, 12, 31, 20, 59, tzinfo=UTC))
        self.assertEqual(error.exception.code, 2)

    def test_private_non_overwriting_output(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "local.json"
            safe_write(path, {"fixture": True})
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
            with self.assertRaises(FileExistsError):
                safe_write(path, {"fixture": False})
            self.assertEqual(json.loads(path.read_text()), {"fixture": True})

if __name__ == "__main__":
    unittest.main()
