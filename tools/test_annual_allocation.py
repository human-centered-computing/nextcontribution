from copy import deepcopy
from datetime import datetime, timezone
from fractions import Fraction
import json
from pathlib import Path
import stat
import tempfile
import unittest

from annual_allocation import ValidationError, calculate, save_private, unique_json

NOW = datetime(2027, 1, 2, tzinfo=timezone.utc)
FIRST = "2025-12-31T21:00:00Z"
LAST = "2026-12-31T20:59:59Z"
EVIDENCE = "2026-04-10T12:00:00+03:00"


def approval(ident):
    return {"id": ident, "reviewer": "reviewer-example", "approved_at": "2027-01-01T12:00:00+03:00"}


def credit(account, bps=10000):
    return {"account": account, "share_bps": bps}


def row(ident, axis, score, credits, pr, revision, observed=EVIDENCE, source_date=EVIDENCE):
    return {"claim_id": f"claim-{ident}", "evidence_id": f"evidence-{ident}", "axis": axis,
            "points": score, "observed_at": observed, "credits": credits,
            "source": {"repository": "human-centered-computing/synthetic-example", "branch": "main",
                       "kind": "merged_pr", "locator": pr, "revision": revision * 40, "main_at": source_date},
            "approval": approval(f"approved-{ident}")}


def manifest():
    return {"schema": "nextcontribution.approved-year.v1", "year": 2026, "opening_supply": "10000",
            "policy": {"effort_bps": 3000, "human_benefit_bps": 7000, "approval": approval("rule-example")},
            "records": [row("effort1", "effort", 8, [credit("example-alice")], 1, "a"),
                        row("effort2", "effort", 2, [credit("example-bob")], 2, "b"),
                        row("benefit1", "human_benefit", 3, [credit("example-alice")], 1, "a"),
                        row("benefit2", "human_benefit", 7, [credit("example-bob")], 2, "b")]}


def amount(pair):
    return Fraction(int(pair["numerator"]), int(pair["denominator"]))


class AnnualAllocationTests(unittest.TestCase):
    def must_fail(self, m, message, now=NOW):
        with self.assertRaisesRegex(ValidationError, message):
            calculate(m, now)

    def test_exact_proposal_example_and_reconciliation(self):
        r = calculate(manifest(), NOW)
        self.assertEqual(r["status"], "draft_not_an_authorization")
        self.assertEqual(amount(r["annual_pool"]), 1000)
        self.assertEqual(r["window_end_exclusive"], "2027-01-01T00:00:00+03:00")
        self.assertEqual({p["account"]: amount(p["draft_total_coins"]) for p in r["participants"]},
                         {"example-alice": 450, "example-bob": 550})
        self.assertEqual(amount(r["participants"][0]["effort"]["draft_coins"]), 240)
        self.assertEqual(amount(r["participants"][0]["human_benefit"]["draft_coins"]), 210)

    def test_approved_split_is_explicit_and_totals_100_percent(self):
        m = manifest()
        m["policy"]["effort_bps"] = 5000
        self.must_fail(m, "must total")
        m["policy"]["human_benefit_bps"] = 5000
        self.assertEqual(amount(calculate(m, NOW)["participants"][0]["draft_total_coins"]), 550)

    def test_closed_year_and_exact_istanbul_window(self):
        m = manifest()
        self.must_fail(m, "Only closed", datetime(2026, 12, 31, 20, 59, tzinfo=timezone.utc))
        m["records"][0]["observed_at"] = m["records"][0]["source"]["main_at"] = FIRST
        m["records"][1]["observed_at"] = m["records"][1]["source"]["main_at"] = LAST
        self.assertEqual(len(calculate(m, NOW)["participants"]), 2)
        m["records"][1]["observed_at"] = "2026-12-31T21:00:00Z"
        self.must_fail(m, "outside")

    def test_no_fallback_outside_hcc_or_to_default_non_main(self):
        m = manifest()
        m["records"][0]["source"]["branch"] = "master"
        self.must_fail(m, "literal main")
        m["records"][0]["source"]["branch"] = "main"
        m["records"][0]["source"]["repository"] = "someone-else/example"
        self.must_fail(m, "HCC")

    def test_later_benefit_is_distinct_from_earlier_effort(self):
        m = manifest()
        m["records"][2]["source"]["main_at"] = "2025-06-01T12:30:00+03:00"
        r = calculate(m, NOW)
        self.assertEqual(r["approved_record_count"], 4)
        m["records"][0]["source"]["main_at"] = "2025-06-01T12:30:00+03:00"
        self.must_fail(m, "verified main-entry")

    def test_group_credit_partial_and_exact_fractional_weights(self):
        m = manifest()
        m["opening_supply"] = "10.1"
        m["records"][0]["credits"] = [credit("EXAMPLE-ALICE", 3333), credit("example-bob", 6667)]
        r = calculate(m, NOW)
        self.assertEqual(amount(r["annual_pool"]), Fraction(101, 100))
        self.assertEqual(amount(r["participants"][0]["effort"]["weight"]), Fraction(3333, 1250))
        self.assertEqual(sum(amount(x["draft_total_coins"]) for x in r["participants"]), Fraction(101, 100))
        m["records"][0]["credits"][1]["share_bps"] -= 1
        self.must_fail(m, "credits must total")

    def test_duplicate_claim_evidence_and_pr_commit_overlap(self):
        m = manifest()
        m["records"].append(deepcopy(m["records"][0]))
        self.must_fail(m, "Duplicate claim")
        d = m["records"][-1]
        d["claim_id"] = "different"
        self.must_fail(m, "Duplicate evidence")
        d["evidence_id"] = "different"
        d["source"]["kind"] = "direct_commit"
        d["source"]["locator"] = d["source"]["revision"]
        self.must_fail(m, "Duplicate main change")

    def test_zero_total_and_self_approval_block(self):
        m = manifest()
        m["records"] = m["records"][:2]
        self.must_fail(m, "Both axis totals")
        m["records"][0]["approval"]["reviewer"] = "EXAMPLE-ALICE"
        self.must_fail(m, "their own allocation")

    def test_strict_json_and_order_independent_results(self):
        with self.assertRaisesRegex(ValidationError, "Duplicate JSON"):
            json.loads('{"year": 2026, "year": 2027}', object_pairs_hook=unique_json)
        m = manifest()
        baseline = calculate(m, NOW)
        m["records"].reverse()
        self.assertEqual(baseline, calculate(m, NOW))

    def test_private_non_overwriting_output(self):
        try:
            td = tempfile.TemporaryDirectory()
        except (PermissionError, FileNotFoundError):
            self.skipTest("Writable temp directory unavailable")
        with td as path:
            dest = Path(path) / "synthetic.json"
            save_private(dest, {"synthetic": True})
            self.assertEqual(stat.S_IMODE(dest.stat().st_mode), 0o600)
            with self.assertRaises(FileExistsError):
                save_private(dest, {"synthetic": False})
            self.assertEqual(json.loads(dest.read_text()), {"synthetic": True})


if __name__ == "__main__":
    unittest.main()
