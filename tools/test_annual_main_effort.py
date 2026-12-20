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
            "github_opener_id": {"synthetic-alice": 11, "synthetic-bob": 12, "synthetic-charlie": 13}.get((name or "").lower()),
            "merger": {"status": "github_user_candidate", "account_type": "User",
                       "github_user_id": 101, "login": "synthetic-maintainer"}}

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

def make_ledger(src, changes=None):
    changes = changes or {}
    records = []
    for r in src["candidates"]:
        if r["github_opener_type"] != "User" or not r["github_opener_login"]:
            continue
        key = r["candidate_id"]
        repo, number = key.rsplit("#", 1)
        records.append({"repository": repo, "pull_request_number": int(number),
                        "github_login": r["github_opener_login"], "github_opener_id": r["github_opener_id"],
                        "merged_at": r["main_merged_at"],
                        "effort_score": changes.get(key, 42), "scored_by": "Synthetic-Maintainer",
                        "scored_by_github_user_id": 101})
    return {"schema": "nextcontribution.effort-ledger.v1", "year": src["year"],
            "timezone": "Europe/Istanbul", "target_branch": "main",
            "organization": "human-centered-computing", "records": records}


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
        self.assertEqual(r["excluded_repositories"][MISSING], "main_not_present_at_scan")
        self.assertEqual(r["scope_status"], "all_openers_in_scanned_repositories")

    def test_each_personal_opener_gets_one_unit_for_own_pr(self):
        src = source()
        src["candidates"][1].update(github_opener_login="synthetic-bob", github_opener_id=12)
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

    def two_repos(self):
        src = source()
        src["scope"]["kind"] = "organization_visible_to_credentials"
        two = "human-centered-computing/second-synthetic"
        src["repositories"][1] = {"repository": two, "branch": "main", "status": "scanned", "main_tip": "b"*40}
        src["candidates"][1].update(github_opener_login="synthetic-bob", github_opener_id=12)
        src["candidates"].append({**item(1, "synthetic-alice"), "candidate_id": f"{two}#1"})
        src["candidate_count"] = len(src["candidates"])
        weights = {"schema": "nextcontribution.annual-repository-weights.v1", "year": 2026,
                   "timezone": "Europe/Istanbul", "total_yes": 10, "weight_basis_points_display_only": True,
                   "repositories": [
                       {"repository": REPO, "weight_basis_points": 3000, "yes_votes": 3},
                       {"repository": two, "weight_basis_points": 7000, "yes_votes": 7}]}
        return src, weights

    def test_exact_weighted_share_and_raw_counts(self):
        src, weights = self.two_repos()
        raw = summarize(src, as_of=NOW)
        self.assertEqual(raw["repository_weighting"]["status"], "not_calculated_no_annual_weights")
        self.assertEqual(raw["active_repository_counts"][REPO]["main_merged_pr_count"], 4)
        self.assertEqual(raw["active_repository_counts"][REPO]["counted_personal_github_account_units"], 2)
        report = summarize(src, as_of=NOW, repository_weights=weights, effort_ledger=make_ledger(src))["repository_weighting"]
        self.assertEqual(report["status"], "calculated_visible_scope_only")
        self.assertEqual({r["account"]: exact(r["weighted_percent"]) for r in report["participants"]},
                         {"synthetic-alice": 85, "synthetic-bob": 15})
        self.assertEqual(len(report["participants"][0]["components"]), 2)

    def test_weight_manifest_validation(self):
        edits = [("completed Istanbul year", lambda w: w.update(year=2025)),
                 ("nonempty", lambda w: w["repositories"].clear()),
                 ("exactly", lambda w: w["repositories"].pop()),
                 ("Duplicate", lambda w: w["repositories"].append(dict(w["repositories"][0]))),
                 ("total", lambda w: w["repositories"][0].update(weight_basis_points=2999)),
                 ("nonnegative", lambda w: w["repositories"][0].update(weight_basis_points=True)),
                 ("exactly", lambda w: w["repositories"][0].update(repository=MISSING))]
        for message, edit in edits:
            with self.subTest(message=message):
                src, weights = self.two_repos()
                edit(weights)
                with self.assertRaisesRegex(Invalid, message):
                    summarize(src, as_of=NOW, repository_weights=weights, effort_ledger=make_ledger(src))

    def test_refuse_weighting_after_a_reported_gap_or_zero_eligible(self):
        src, weights = self.two_repos()
        src["repositories"].append({"repository": MISSING, "branch": "main", "status": "main_not_present_at_scan"})
        valid = summarize(src, as_of=NOW, repository_weights=weights, effort_ledger=make_ledger(src))
        self.assertEqual(valid["excluded_repositories"][MISSING], "main_not_present_at_scan")
        self.assertEqual(valid["repository_weighting"]["status"], "calculated_visible_scope_only")
        src["repositories"][-1]["status"] = "unknown_coverage"
        report = summarize(src, as_of=NOW, repository_weights=weights, effort_ledger=make_ledger(src))["repository_weighting"]
        self.assertEqual(report["reasons"], ["reported_repository_coverage_gaps"])
        self.assertEqual(report["participants"], [])
        src["repositories"].pop()
        src["candidates"][-1].update(github_opener_type="Bot", github_opener_login="synthetic[bot]")
        report = summarize(src, as_of=NOW, repository_weights=weights, effort_ledger=make_ledger(src))["repository_weighting"]
        self.assertEqual(report["reasons"], ["active_repository_has_no_counted_personal_accounts"])
        self.assertEqual(report["participants"], [])
        src["scope"]["kind"] = "explicit_repository_allowlist"
        reasons = summarize(src, as_of=NOW, repository_weights=weights, effort_ledger=make_ledger(src))["repository_weighting"]["reasons"]
        self.assertIn("not_organization_all_openers", reasons)

    def test_zero_weight_allowed_even_if_no_personal_opener(self):
        src, weights = self.two_repos()
        src["candidates"][-1].update(github_opener_type="Bot", github_opener_login="synthetic[bot]")
        weights["repositories"][0]["weight_basis_points"] = 10000
        weights["repositories"][1]["weight_basis_points"] = 0
        weights["repositories"][0]["yes_votes"] = 10
        weights["repositories"][1]["yes_votes"] = 0
        r = summarize(src, as_of=NOW, repository_weights=weights, effort_ledger=make_ledger(src))["repository_weighting"]
        self.assertEqual(r["status"], "calculated_visible_scope_only")
        self.assertEqual([exact(v["weighted_percent"]) for v in r["participants"]], [50, 50])

    def test_equal_yes_yields_equal_exact_weights_despite_display_rounding(self):
        src, weights = self.two_repos()
        third = "human-centered-computing/third-synthetic"
        src["repositories"].append({"repository": third, "branch": "main", "status": "scanned", "main_tip": "c"*40})
        src["candidates"][1].update(github_opener_login="synthetic-alice", github_opener_id=11)
        src["candidates"][-1].update(github_opener_login="synthetic-bob", github_opener_id=12)
        src["candidates"].append({**item(1, "synthetic-charlie"), "candidate_id": f"{third}#1"})
        src["candidate_count"] += 1
        weights["total_yes"] = 3
        weights["repositories"].append({"repository": third})
        for row, bps in zip(weights["repositories"], (3334, 3333, 3333)):
            row.update(weight_basis_points=bps, yes_votes=1)
        result = summarize(src, as_of=NOW, repository_weights=weights, effort_ledger=make_ledger(src))["repository_weighting"]
        self.assertEqual([exact(r["weighted_share"]) for r in result["participants"]], [Fraction(1,3)] * 3)
        self.assertEqual([exact(r["exact_repository_weight"]) for r in result["repositories"]], [Fraction(1,3)] * 3)
        weights["repositories"][0]["yes_votes"] = 2
        with self.assertRaisesRegex(Invalid, "do not match"):
            summarize(src, as_of=NOW, repository_weights=weights, effort_ledger=make_ledger(src))

    def test_scored_units_not_pr_count_drive_official_effort_share(self):
        src, weights = self.two_repos()
        ledger = make_ledger(src, {f"{REPO}#1": 25, f"{REPO}#2": 75})
        r = summarize(src, as_of=NOW, repository_weights=weights, effort_ledger=ledger)
        self.assertEqual(r["effort_scoring"]["status"], "complete")
        self.assertEqual(r["active_repository_counts"][REPO]["total_recorded_effort_points"], 100)
        self.assertEqual([exact(p["weighted_percent"]) for p in r["repository_weighting"]["participants"]],
                         [Fraction(155,2), Fraction(45,2)])
        self.assertEqual([p["main_merged_pr_units"] for p in r["participants"]], [2, 1])

    def test_incomplete_or_absent_ledger_never_yields_weighted_participants(self):
        src, weights = self.two_repos()
        ledger = make_ledger(src)
        del ledger["records"][0]
        for value in (None, ledger):
            r = summarize(src, as_of=NOW, repository_weights=weights, effort_ledger=value)
            self.assertIn(f"{REPO}#1", r["effort_scoring"]["missing_work_keys"])
            self.assertEqual(r["repository_weighting"]["participants"], [])
            self.assertIn("approved_effort_scores_incomplete", r["repository_weighting"]["reasons"])
            self.assertTrue(r["participants"])

    def test_score_ledger_rejects_conflicts_mismatch_and_bad_scores(self):
        src, weights = self.two_repos()
        edits = [
            ("closed HCC main year", lambda l: l.update(year=2025)),
            ("Duplicate", lambda l: l["records"].append({**l["records"][0], "effort_score": 99})),
            ("does not match", lambda l: l["records"][0].update(pull_request_number=3)),
            ("does not match", lambda l: l["records"][0].update(github_opener_id=1234)),
            ("does not match", lambda l: l["records"][0].pop("github_opener_id")),
            ("does not match", lambda l: l["records"][0].update(merged_at="2026-02-15T12:30:00Z")),
            ("does not match the GitHub merger", lambda l: l["records"][0].update(scored_by="other-person")),
            ("stable ID", lambda l: l["records"][0].update(scored_by_github_user_id=102)),
            ("Invalid GitHub account handle", lambda l: l["records"][0].pop("scored_by")),
            ("1 to 100", lambda l: l["records"][0].update(effort_score=0)),
            ("1 to 100", lambda l: l["records"][0].update(effort_score=101)),
            ("1 to 100", lambda l: l["records"][0].update(effort_score=True)),
        ]
        for message, edit in edits:
            with self.subTest(message=message):
                ledger = make_ledger(src)
                edit(ledger)
                with self.assertRaisesRegex(Invalid, message):
                    summarize(src, as_of=NOW, repository_weights=weights, effort_ledger=ledger)

    def test_missing_or_bot_merger_is_pending_and_cannot_score(self):
        for merger in (None, {"status": "non_user_account", "account_type": "Bot", "github_user_id": 99}):
            src, weights = self.two_repos()
            ledger = make_ledger(src)
            src["candidates"][0]["merger"] = merger
            with self.assertRaisesRegex(Invalid, "without a GitHub User merger"):
                summarize(src, as_of=NOW, repository_weights=weights, effort_ledger=ledger)
            del ledger["records"][0]
            r = summarize(src, as_of=NOW, repository_weights=weights, effort_ledger=ledger)
            self.assertEqual(r["effort_scoring"]["unresolved_merger_work_keys"], [f"{REPO}#1"])
            self.assertEqual(r["repository_weighting"]["participants"], [])

    def test_history_is_audit_metadata_not_independent_score(self):
        src, weights = self.two_repos()
        ledger = make_ledger(src)
        baseline = summarize(src, as_of=NOW, repository_weights=weights, effort_ledger=ledger)
        ledger["records"][0].update(score_history=[{"effort_score": 1}, {"effort_score": 100}])
        self.assertEqual(summarize(src, as_of=NOW, repository_weights=weights, effort_ledger=ledger), baseline)

    def test_same_id_across_rename_and_reused_login_are_separate(self):
        src, weights = self.two_repos()
        ledger = make_ledger(src)
        # Alice is renamed after the trusted ledger was written; Bob may now use her old login.
        src["candidates"][1].update(github_opener_login="synthetic-alice")
        src["candidates"][-1].update(github_opener_login="synthetic-renamed",
                                       main_merged_at="2026-03-01T12:00:00Z")
        ledger["records"][-1]["merged_at"] = src["candidates"][-1]["main_merged_at"]
        r = summarize(src, as_of=NOW, repository_weights=weights, effort_ledger=ledger)
        self.assertEqual({row["github_opener_id"]: (row["account"], row["main_merged_pr_units"])
                          for row in r["participants"]},
                         {11: ("synthetic-renamed", 2), 12: ("synthetic-alice", 1)})
        self.assertEqual({row["github_opener_id"]: exact(row["weighted_percent"])
                          for row in r["repository_weighting"]["participants"]}, {11: 85, 12: 15})

    def test_missing_and_corrupt_personal_id_block_weighting(self):
        for invalid in (None, 0, -1, True, "11", 11.0):
            with self.subTest(invalid=invalid):
                src, weights = self.two_repos()
                ledger = make_ledger(src)
                del ledger["records"][0]
                src["candidates"][0]["github_opener_id"] = invalid
                r = summarize(src, as_of=NOW, repository_weights=weights, effort_ledger=ledger)
                self.assertEqual(r["main_merged_pr_count"], 5)
                self.assertEqual(r["unresolved_personal_opener_id_work_keys"], [f"{REPO}#1"])
                self.assertIn("unresolved_personal_opener_ids", r["repository_weighting"]["reasons"])
                self.assertEqual(r["repository_weighting"]["participants"], [])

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
