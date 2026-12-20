import json
from datetime import datetime, timezone
from pathlib import Path
import stat
import tempfile
import unittest

from github_effort import ScanError
from record_effort import ORG, ROSTER, apply, metadata, scorer, transaction

REPO = ORG + "/synthetic"
WHEN = "2026-12-31T20:59:59Z"
NOW = datetime(2027, 1, 1, tzinfo=timezone.utc)
MERGER = {"id": 11, "login": "synthetic-merger", "type": "User"}
OPENER = {"id": 12, "login": "synthetic-opener", "type": "User"}
ROSTER_ROW = {"schema": ROSTER, "organization": ORG, "verified_human_github_ids": [11]}
PR = {"id": 13, "number": 1, "merged": True, "state": "closed", "merged_at": WHEN,
      "merge_commit_sha": "0" * 40, "base": {"repo": {"full_name": REPO}, "ref": "main"},
      "user": OPENER, "merged_by": MERGER}

def update(old=None, **kwargs):
    return apply(old, REPO, 1, 2026, PR, WHEN, NOW, **kwargs)

class RecorderTest(unittest.TestCase):
    def test_metadata_authenticates_main_and_istanbul_year(self):
        self.assertEqual(metadata(lambda *_: PR, REPO, 1, 2026)[1], WHEN)
        for changes in ({"merged": False}, {"merged_at": "2026-12-31T21:00:00Z"}, {"number": 2},
                        {"base": {"ref": "develop", "repo": {"full_name": REPO}}},
                        {"base": {"ref": "main", "repo": {"full_name": ORG + "/other"}}}):
            with self.subTest(changes=changes), self.assertRaises(ScanError):
                metadata(lambda *_: {**PR, **changes}, REPO, 1, 2026)

    def test_scorer_checks_authenticated_stable_id_and_human_roster(self):
        auth = ("synthetic-merger", 11)
        self.assertEqual(scorer(lambda *_: MERGER, auth, ROSTER_ROW), auth)
        for who, merger, roster in ((OPENER, auth, ROSTER_ROW), ({**MERGER, "id": 20}, auth, ROSTER_ROW),
                ({**MERGER, "type": "Bot"}, auth, ROSTER_ROW), (MERGER, None, ROSTER_ROW),
                (MERGER, auth, {**ROSTER_ROW, "verified_human_github_ids": [12]})):
            with self.subTest(who=who, merger=merger, roster=roster), self.assertRaises(ScanError):
                scorer(lambda *_: who, merger, roster)

    def test_pending_is_not_a_score_and_scores_go_to_opener(self):
        ledger, status = update()
        self.assertEqual(status, "pending")
        self.assertEqual(ledger["records"], [])
        self.assertEqual(update(ledger)[1], "unchanged")
        ledger, status = update(ledger, score=80, actor=("synthetic-merger", 11))
        self.assertEqual(status, "scored")
        self.assertEqual(ledger["pending_records"], [])
        row = ledger["records"][0]
        self.assertEqual(row["github_login"], "synthetic-opener")
        self.assertEqual(row["scored_by"], "synthetic-merger")
        self.assertEqual(row["scored_by_github_user_id"], 11)
        self.assertEqual([x["event"] for x in row["source_history"]], ["recorded", "verified"])
        self.assertEqual(update(ledger, score=80, actor=("synthetic-merger", 11))[1], "unchanged")
        with self.assertRaises(ScanError):
            update(ledger, score=90, actor=("synthetic-merger", 11))
        ledger, status = update(ledger, score=90, actor=("synthetic-merger", 11), reason="Better estimate")
        self.assertEqual(status, "corrected")
        self.assertEqual([x["effort_score"] for x in ledger["records"][0]["score_history"]], [80, 90])
        self.assertEqual(ledger["records"][0]["score_history"][-1]["reason"], "Better estimate")

    def test_invalid_scores_and_mutated_source_rejected(self):
        for value in (0, 101, True, 1.5):
            with self.subTest(value=value), self.assertRaises(ScanError):
                update(score=value, actor=("synthetic-merger", 11))
        ledger, _ = update()
        ledger["pending_records"][0]["main_merge_commit"] = "1" * 40
        with self.assertRaises(ScanError):
            update(ledger)

    def test_filesystem_transaction_and_no_shared_git_or_symlink(self):
        with tempfile.TemporaryDirectory() as private:
            root = Path(private)
            path = root / "effort.json"
            self.assertEqual(transaction(path, update), "pending")
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
            self.assertEqual(transaction(path, update), "unchanged")
            self.assertEqual(len(json.loads(path.read_text())["pending_records"]), 1)
            alias = root / "alias.json"
            alias.symlink_to(path)
            with self.assertRaises(ScanError):
                transaction(alias, update)
            (root / ".git").mkdir()
            with self.assertRaises(ScanError):
                transaction(path, update)

if __name__ == "__main__":
    unittest.main()
