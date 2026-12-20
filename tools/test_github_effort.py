import json
from datetime import datetime, timezone
from pathlib import Path
import stat
import tempfile
import unittest

from github_effort import ScanError, main, pages, safe_write, scan, window, iso

REPO = "example/module"
USER = {"type": "User", "login": "Candidate"}
OTHER = {"type": "User", "login": "someone-else"}
BOT = {"type": "Bot", "login": "Candidate"}
UTC = timezone.utc
NEXT_YEAR = datetime(2026, 12, 31, 21, 0, tzinfo=UTC)

def item(number, ident, date, user=USER, **extra):
    return {"id": ident, "number": number, "created_at": date, "user": user, **extra}

def rev(ident, date, user=USER, state="APPROVED"):
    return {"id": ident, "user": user, "submitted_at": date, "state": state}

class GitHubEffortTest(unittest.TestCase):
    def test_historical_actions_and_exact_year_edges(self):
        root = "repos/" + REPO
        recorded = []
        pulls = [
            item(1, 1001, "2025-12-31T20:59:59Z", OTHER),
            item(2, 1002, "2025-12-31T21:00:00Z"),
            item(3, 1003, "2026-12-31T21:00:00Z"),
        ]
        fixture = {
            root: {"default_branch": "main"},
            root + "/commits": [],
            root + "/pulls": pulls,
            root + "/pulls/1/reviews": [
                rev(2000, "2025-12-31T20:59:59Z"),
                rev(2001, "2025-12-31T21:00:00Z"),
                rev(2002, "2026-12-31T20:59:59Z"),
                rev(2002, "2026-12-31T20:59:59Z"),
                rev(2003, "2026-12-31T21:00:00Z"),
                rev(2004, "2026-12-31T20:59:59Z", OTHER),
                rev(2005, "2026-12-31T20:59:59Z", BOT),
                rev(2006, "2026-12-31T20:59:59Z", state="DISMISSED"),
                rev(2007, None, state="PENDING"),
            ],
            root + "/pulls/2/reviews": [rev(2008, "2026-06-01T13:00:00Z")],
            root + "/pulls/3/reviews": [],
            root + "/issues": [
                item(2, 3002, "2025-12-31T21:00:00Z", pull_request={}),
                item(4, 3004, "2026-12-31T20:59:59Z"),
                item(5, 3005, "2026-12-31T21:00:00Z"),
                item(6, 3006, "2025-12-31T20:59:59Z"),
            ],
        }
        def get(path, params):
            recorded.append((path, params))
            return fixture[path]
        report = scan(get, [REPO, REPO], "candidate", 2026, NEXT_YEAR)
        self.assertEqual(report["start_inclusive_utc"], "2025-12-31T21:00:00Z")
        self.assertEqual(report["end_exclusive_utc"], "2026-12-31T21:00:00Z")
        self.assertEqual(report["candidate_count"], 3)
        self.assertEqual(report["candidates_by_kind"], {"pull_request": 2, "issue": 1})
        self.assertEqual([e["github_id"] for e in report["candidates"][0]["evidence"]], [2001, 2002])
        self.assertEqual([e["github_id"] for e in report["candidates"][1]["evidence"]], [1002, 2008])
        self.assertEqual(len(report["repositories"]), 1)
        self.assertEqual(next(params["since"] for path, params in recorded if path.endswith("/issues")), "2025-12-31T20:59:59Z")
        self.assertNotIn("score", json.dumps(report))
        self.assertTrue(all(r["state"] == "unreviewed" for r in report["candidates"]))

    def test_default_branch_delivery_commit_dates_and_reconciliation(self):
        root = "repos/" + REPO
        visible = "2026-06-01T01:00:00Z"
        old = "2025-12-31T20:59:59Z"
        start = "2025-12-31T21:00:00Z"
        last = "2026-12-31T20:59:59Z"
        future = "2026-12-31T21:00:00Z"
        sha = lambda key: key * 40
        commits = [
            {"sha": sha(k), "author": user, "commit": {"author": {"date": time}}}
            for k, time, user in [("a", old, USER), ("b", start, USER),
                                  ("b", start, USER), ("c", last, USER),
                                  ("d", future, USER), ("e", visible, OTHER),
                                  ("f", visible, USER)]
        ]
        main = {"ref": "trunk", "repo": {"full_name": "Example/Module"}}
        feature = {"ref": "feature", "repo": {"full_name": REPO}}
        other_repo = {"ref": "trunk", "repo": {"full_name": "Other/Module"}}
        pulls = [
            item(1, 1001, old, state="closed", base=main),
            item(2, 1002, old, state="closed", base=feature, merged_at=visible),
            item(3, 1003, old, state="closed", base=main, merged_at=future),
            item(4, 1004, last, OTHER, state="closed", base=main, merged_at=last),
        ]
        fixture = {
            root: {"default_branch": "trunk"},
            root + "/pulls": pulls,
            root + "/pulls/1": {"merged_at": visible},
            root + "/issues": [],
            root + "/commits": commits,
            root + "/commits/" + sha("b") + "/pulls": [pulls[0], pulls[0]],
            root + "/commits/" + sha("c") + "/pulls": [{"id": 903, "number": 90, "base": other_repo}],
            root + "/commits/" + sha("f") + "/pulls": [pulls[0], pulls[3]],
        } | {root + f"/pulls/{i}/reviews": [] for i in range(1, 5)}
        calls = []
        def get(path, params):
            calls.append((path, params))
            return fixture[path]
        result = scan(get, [REPO], "candidate", 2026, NEXT_YEAR)
        self.assertEqual(result["repositories"][0]["default_branch"], "trunk")
        self.assertEqual(result["candidate_count"], 3)
        delivered, loose, ambiguous = result["candidates"]
        self.assertEqual(delivered["candidate_id"], REPO + "#1")
        self.assertEqual([e["role"] for e in delivered["evidence"]],
                         ["authored_default_branch_commit", "merged_to_default_branch"])
        self.assertEqual(loose["candidate_id"], REPO + "@" + sha("c"))
        self.assertTrue(loose["requires_reconciliation"])
        self.assertEqual(ambiguous["related_same_repository_pr_numbers"], [1, 4])
        self.assertEqual(sum(path.endswith(sha("b") + "/pulls") for path, _ in calls), 1)
        self.assertEqual(next(params["sha"] for path, params in calls if path.endswith("/commits")), "trunk")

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
