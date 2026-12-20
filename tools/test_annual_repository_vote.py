import json
from datetime import datetime, timezone
from pathlib import Path
import stat
import tempfile
import unittest
from unittest.mock import patch

from annual_repository_vote import (
    BALLOTS, ELIGIBLE, MEMBERS, ORG, OUTPUT, TZ_NAME, NoValidBallots, VoteError,
    duplicate_safe_object, main, tally, write_private,
)

YR = 2026
CLOSED = datetime(2026, 12, 31, 21, 0, tzinfo=timezone.utc)
PRE_CLOSE = datetime(2026, 12, 31, 20, 59, 59, tzinfo=timezone.utc)
START = "2026-12-30T21:00:00Z"
LAST = "2026-12-31T20:59:59.999999Z"
A, B, C, D = [f"{ORG}/{name}" for name in ("alpha", "beta", "gamma", "unused")]

def input_record(schema, **extra):
    return {"schema": schema, "organization": ORG, "year": YR, "timezone": TZ_NAME, **extra}

def member(i):
    return {"github_user_id": i, "github_login": f"synthetic-{i}", "verified_person_key": f"opaque-{i}",
            "github_account_type": "User", "membership_state": "active", "human_verified": True}

def ballot(i, points, at=START, **attrs):
    return {"github_user_id": i, "github_login": f"synthetic-{i}", "submitted_at": at,
            "points": points} | attrs

def closed_inputs(ballots):
    repos = [D, B, A, C]
    m = input_record(MEMBERS, snapshot_id="frozen-people", members=[member(i) for i in range(1, 9)])
    e = input_record(ELIGIBLE, snapshot_id="frozen-active", eligible_active_repositories=repos)
    b = input_record(BALLOTS, eligibility_snapshot_id="frozen-active", membership_snapshot_id="frozen-people",
                     eligible_active_repositories=list(reversed(repos)), ballots=ballots)
    return m, e, b

class RepositoryVoteTest(unittest.TestCase):
    def test_equal_ballots_deterministic_largest_remainder_and_zero(self):
        inputs = closed_inputs([ballot(3, {B: 100}), ballot(2, {C: 100}), ballot(1, {A.upper(): 100})])
        result = tally(*inputs, YR, CLOSED)
        self.assertEqual(result["schema"], OUTPUT)
        self.assertEqual(result["tally_summary"], {"valid_ballots": 3, "excluded_by_reason": {}})
        self.assertEqual({x["repository"]: x["weight_basis_points"] for x in result["repositories"]},
                         {A: 3334, B: 3333, C: 3333, D: 0})
        self.assertNotIn("synthetic-", json.dumps(result))
        self.assertNotIn("opaque-", json.dumps(result))
        inputs[2]["ballots"].reverse()
        self.assertEqual(tally(*inputs, YR, CLOSED), result)

    def test_istanbul_window_is_inclusive_start_exclusive_end(self):
        inputs = closed_inputs([ballot(1, {A: 100}, START), ballot(2, {B: 100}, LAST),
                                ballot(3, {B: 100}, "2026-12-30T20:59:59Z"),
                                ballot(4, {B: 100}, "2026-12-31T21:00:00Z"),
                                ballot(5, {B: 100}, "2026-12-31T23:59:00")])
        result = tally(*inputs, YR, CLOSED)
        self.assertEqual(result["tally_summary"], {
            "valid_ballots": 2, "excluded_by_reason": {"invalid_timestamp": 1, "outside_voting_window": 2}})
        with self.assertRaisesRegex(VoteError, "not closed"):
            tally(*inputs, YR, PRE_CLOSE)

    def test_invalid_votes_are_excluded_without_affecting_valid_voters(self):
        inputs = closed_inputs([
            ballot(1,{A: 100}), ballot(2,{B: 100}), ballot(2,{B: 100}), ballot(9,{B: 100}),
            ballot(3,{f"{ORG}/inactive": 100}), ballot(4,{A: True,B: 99}),
            ballot(5,{A: 100.0}), ballot(6,{A: 99}), ballot(7,{B: 100},github_login="wrong-person"),
            ballot(8,{A: 50,A.upper(): 50}),
        ])
        result = tally(*inputs, YR, CLOSED)
        self.assertEqual(result["tally_summary"], {"valid_ballots": 1, "excluded_by_reason": {
            "disputed_duplicate_ballot":2, "ineligible_repository":1, "invalid_points":4, "not_verified_member":2,
        }})
        self.assertEqual([i["weight_basis_points"] for i in result["repositories"]], [10000,0,0,0])

    def test_empty_result_never_creates_weights(self):
        with self.assertRaises(NoValidBallots):
            tally(*closed_inputs([]), YR, CLOSED)
        with self.assertRaises(NoValidBallots) as failure:
            tally(*closed_inputs([ballot(9,{A:100})]), YR, CLOSED)
        self.assertEqual(failure.exception.reasons, {"not_verified_member": 1})

    def test_scope_and_global_snapshot_integrity(self):
        m,e,b = closed_inputs([ballot(1,{A:100})])
        b["eligible_active_repositories"] = [A,B,C]
        with self.assertRaisesRegex(VoteError, "repository list differs"):
            tally(m,e,b,YR,CLOSED)
        m,e,b = closed_inputs([ballot(1,{A:100})])
        b["eligibility_snapshot_id"] = "unfrozen"
        with self.assertRaisesRegex(VoteError, "final active repository snapshot"):
            tally(m,e,b,YR,CLOSED)
        m,e,b = closed_inputs([ballot(1,{A:100})])
        b["membership_snapshot_id"] = "unfrozen"
        with self.assertRaisesRegex(VoteError, "verified membership snapshot"):
            tally(m,e,b,YR,CLOSED)

    def test_bot_alias_and_inactive_roster_refused(self):
        for modification in [{"github_account_type":"Bot"}, {"human_verified":False},
                             {"membership_state":"pending"}, {"verified_person_key":"opaque-2"}]:
            with self.subTest(modification=modification):
                m,e,b = closed_inputs([ballot(1,{A:100})])
                m["members"][0].update(modification)
                with self.assertRaises(VoteError):
                    tally(m,e,b,YR,CLOSED)

    def test_duplicate_raw_json_keys_refused(self):
        with self.assertRaisesRegex(VoteError, "Duplicate JSON key"):
            json.loads('{"points":{"repo":100,"repo":0}}', object_pairs_hook=duplicate_safe_object)

    def test_ci_refuses_live_cli(self):
        with patch.dict("os.environ", {"GITHUB_ACTIONS":"true"}), self.assertRaises(SystemExit) as failure:
            main(["--year","2026","--members","unused.json","--active-repositories","unused.json",
                  "--ballots","unused.json","--output","unused.json"])
        self.assertEqual(failure.exception.code, 2)

    def test_private_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "weights.json"
            write_private(out, {"ok": True})
            self.assertEqual(stat.S_IMODE(out.stat().st_mode), 0o600)
            with self.assertRaises(FileExistsError):
                write_private(out, {"ok": False})
            self.assertEqual(json.loads(out.read_text()), {"ok": True})

if __name__ == "__main__":
    unittest.main()
