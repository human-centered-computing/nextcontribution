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

def exact(value):
    return Fraction(int(value["numerator"]),int(value["denominator"]))

class TestAnnualMainEffort(unittest.TestCase):
    def test_one_pr_one_unit_denominator_and_missing_openers(self):
        r = summarize(source(), as_of=NOW)
        self.assertEqual(r["main_merged_pr_count"], 4)
        self.assertEqual(len(r["participants"]), 1)
        self.assertEqual(r["participants"][0]["account"], "synthetic-alice")
        self.assertEqual(exact(r["participants"][0]["percent_of_counted_account_units"]), 100)
        self.assertEqual(r["counted_personal_github_account_units"], 2)
        self.assertEqual(r["unresolved_openers_by_reason"],
                         {"unresolved_bot_opener": 1, "unresolved_missing_or_unknown_opener": 1})
        self.assertIn(MISSING, r["coverage_gaps"])
        self.assertEqual(r["scope_status"], "visible_scope_with_reported_gaps")

    def test_each_personal_opener_gets_one_unit_for_own_pr(self):
        src = source()
        src["candidates"][1]["github_opener_login"] = "synthetic-bob"
        r = summarize(src, as_of=NOW)
        self.assertEqual(r["counted_personal_github_account_units"], 2)
        self.assertEqual({p["account"]: (p["main_merged_pr_units"], exact(p["percent_of_counted_account_units"]))
                          for p in r["participants"]}, {"synthetic-alice": (1, 50), "synthetic-bob": (1, 50)})

    def test_windows_are_exact_and_closed(self):
        src = source()
        src["candidates"][0]["main_merged_at"] = "2025-12-31T21:00:00Z"
        src["candidates"][1]["main_merged_at"] = "2026-12-31T20:59:59Z"
        self.assertEqual(summarize(src, as_of=NOW)["main_merged_pr_count"], 4)
        src["candidates"][1]["main_merged_at"] = "2026-12-31T21:00:00Z"
        with self.assertRaisesRegex(Invalid, "outside"):
            summarize(src, as_of=NOW)
        with self.assertRaisesRegex(Invalid, "completed"):
            summarize(source(), as_of=datetime(2026, 12, 31, 20, 59, tzinfo=timezone.utc))

    def test_duplicates_no_extra_credit_and_conflicts_refuse(self):
        src = source()
        src["candidates"].append(deepcopy(src["candidates"][0]))
        src["candidate_count"] += 1
        self.assertEqual(summarize(src, as_of=NOW)["main_merged_pr_count"], 4)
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
        self.assertEqual(summarize(src, as_of=NOW)["participants"], [])

    def test_no_non_main_or_non_hcc_contamination(self):
        src = source()
        src["scope"]["branch"] = "master"
        with self.assertRaisesRegex(Invalid, "literal-main"):
            summarize(src, as_of=NOW)
        src = source()
        src["repositories"][0]["repository"] = "other/synthetic"
        with self.assertRaisesRegex(Invalid, "HCC"):
            summarize(src, as_of=NOW)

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
