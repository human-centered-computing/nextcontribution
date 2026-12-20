from copy import deepcopy
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path
import stat
import tempfile
import unittest
from annual_main_effort import Invalid, summarize, save

NOW = datetime(2027, 1, 2, tzinfo=timezone.utc)
REPO = "human-centered-computing/synthetic-effort"
MISSING = "human-centered-computing/synthetic-no-main"

def item(number, name, kind="User", date="2026-02-15T12:00:00Z", digit="1"):
    return {"candidate_id": f"{REPO}#{number}", "kind": "pull_request", "requires_human_verification": True,
            "main_merged_at": date, "main_merge_commit": digit * 40,
            "github_opener_login": name, "github_opener_type": kind,
            "merged_by": {"login": "synthetic-maintainer"}}

def source():
    rows = [item(1, "Synthetic-Alice"), item(2, "synthetic-alice", digit="2"),
            item(3, None, kind=None, digit="3"), item(4, "synthetic[bot]", kind="Bot", digit="4")]
    return {"schema": "nextcontribution.github-main-effort-candidates.v1", "year": 2026,
            "timezone": "Europe/Istanbul", "start_inclusive_utc": "2025-12-31T21:00:00Z",
            "end_exclusive_utc": "2026-12-31T21:00:00Z", "collected_at_utc": "2027-01-01T15:00:00Z",
            "account": None, "scope": {"organization": "human-centered-computing", "branch": "main",
            "merged_prs_only": True, "account_scope": "all_openers"},
            "repositories": [{"repository": REPO, "branch": "main", "status": "scanned", "main_tip": "a"*40},
                             {"repository": MISSING, "branch": "main", "status": "main_not_present_at_scan"}],
            "candidate_count": len(rows), "candidates": rows}

def reviews():
    return {"schema": "nextcontribution.reviewed-main-attribution.v1", "year": 2026,
            "decisions": [{"work_key": f"{REPO}#1", "approval_id": "synthetic-approval-1",
                           "reviewer": "synthetic-reviewer", "approved_at": "2027-01-01T09:00:00Z",
                           "credits": [{"account": "synthetic-alice", "share_bps": 3000},
                                       {"account": "synthetic-bob", "share_bps": 7000}]}]}

def exact(value):
    return Fraction(int(value["numerator"]),int(value["denominator"]))

class TestAnnualMainEffort(unittest.TestCase):
    def test_one_pr_one_unit_denominator_and_missing_openers(self):
        r = summarize(source(), as_of=NOW)
        self.assertEqual(r["main_merged_pr_denominator"], 4)
        self.assertEqual(len(r["participants"]), 1)
        self.assertIsNone(r["participants"][0]["reviewed_share_of_resolved_units"])
        self.assertEqual(r["participants"][0]["account"], "synthetic-alice")
        self.assertEqual(exact(r["participants"][0]["preview_percent_of_attributed_units"]), 100)
        self.assertEqual(exact(r["unattributed_share_of_imported_merges"]), Fraction(1,2))
        self.assertEqual(r["unresolved_openers_by_reason"],
                         {"unresolved_bot_opener": 1, "unresolved_missing_or_unknown_opener": 1})
        self.assertIn(MISSING, r["coverage_gaps"])
        self.assertEqual(r["scope_status"], "visible_scope_with_reported_gaps")

    def test_review_replaces_not_adds_to_opener_baseline(self):
        r = summarize(source(), reviews(), as_of=NOW)
        p = {x["account"]: x for x in r["participants"]}
        self.assertEqual(exact(p["synthetic-alice"]["reviewed_units"]), Fraction(3,10))
        self.assertEqual(exact(p["synthetic-alice"]["provisional_units"]), 1)
        self.assertEqual(exact(p["synthetic-bob"]["reviewed_units"]), Fraction(7,10))
        self.assertEqual(exact(p["synthetic-bob"]["preview_share_of_attributed_units"]), Fraction(7,20))
        self.assertEqual(exact(p["synthetic-bob"]["reviewed_share_of_resolved_units"]), Fraction(7,10))
        self.assertNotIn("synthetic-maintainer", p)

    def test_windows_are_exact_and_closed(self):
        src = source()
        src["candidates"][0]["main_merged_at"] = "2025-12-31T21:00:00Z"
        src["candidates"][1]["main_merged_at"] = "2026-12-31T20:59:59Z"
        self.assertEqual(summarize(src, as_of=NOW)["main_merged_pr_denominator"], 4)
        src["candidates"][1]["main_merged_at"] = "2026-12-31T21:00:00Z"
        with self.assertRaisesRegex(Invalid, "outside"):
            summarize(src, as_of=NOW)
        with self.assertRaisesRegex(Invalid, "completed"):
            summarize(source(), as_of=datetime(2026, 12, 31, 20, 59, tzinfo=timezone.utc))

    def test_duplicates_no_extra_credit_and_conflicts_refuse(self):
        src = source()
        src["candidates"].append(deepcopy(src["candidates"][0]))
        src["candidate_count"] += 1
        self.assertEqual(summarize(src, as_of=NOW)["main_merged_pr_denominator"], 4)
        src["candidates"][-1]["github_opener_login"] = "different-opener"
        with self.assertRaisesRegex(Invalid,"Conflicting"):
            summarize(src, as_of=NOW)
        src["candidates"][-1]["candidate_id"] = f"{REPO}#10"
        with self.assertRaisesRegex(Invalid, "same main merge revision"):
            summarize(src, as_of=NOW)

    def test_partial_scope_and_empty_denominator(self):
        src = source()
        src.update(account="synthetic-alice", candidate_count=2, candidates=src["candidates"][:2])
        src["scope"]["account_scope"] = "single_login"
        r = summarize(src, as_of=NOW)
        self.assertEqual(r["scope_status"], "single_login_not_an_org_denominator")
        src.update(candidate_count=0, candidates=[])
        self.assertIsNone(summarize(src, as_of=NOW)["unattributed_share_of_imported_merges"])

    def test_no_non_main_and_independent_review_must_reconcile(self):
        src = source()
        src["scope"]["branch"] = "master"
        with self.assertRaisesRegex(Invalid, "literal-main"):
            summarize(src, as_of=NOW)
        src["scope"]["branch"] = "main"
        review = reviews()
        review["decisions"][0]["credits"][0]["share_bps"] = 4000
        with self.assertRaisesRegex(Invalid, "10,000"):
            summarize(src, review, as_of=NOW)
        review["decisions"][0]["reviewer"] = "synthetic-bob"
        with self.assertRaisesRegex(Invalid, "credited person"):
            summarize(src, review, as_of=NOW)

    def test_private_output_does_not_overwrite(self):
        try:
            td = tempfile.TemporaryDirectory()
        except (FileNotFoundError, PermissionError):
            self.skipTest("Writable temporary directory unavailable")
        with td as base:
            p = Path(base) / "synthetic.json"
            save(p, {"synthetic": True})
            self.assertEqual(stat.S_IMODE(p.stat().st_mode), 0o600)
            with self.assertRaises(FileExistsError):
                save(p, {})

if __name__ == "__main__":
    unittest.main()
