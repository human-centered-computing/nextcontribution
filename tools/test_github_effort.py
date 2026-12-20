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
        self.assertEqual(recorded[-1][1]["since"], "2025-12-31T20:59:59Z")
        self.assertNotIn("score", json.dumps(report))
        self.assertTrue(all(r["state"] == "unreviewed" for r in report["candidates"]))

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
