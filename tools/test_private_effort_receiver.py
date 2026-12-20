import base64
from datetime import datetime, timezone
from hashlib import sha256
import hmac
import json
import unittest
from copy import deepcopy

from private_effort_receiver import EffortHooks, GitHubError, PrivateGitHubLedger, ORG, ROSTER, ScanError

SOURCE = ORG + "/synthetic-project"
VAULT = ORG + "/synthetic-private-ledger"
PR = {"id": 51001, "number": 7, "state": "closed", "merged": True, "merged_at": "2026-12-31T20:59:59Z",
      "merge_commit_sha": "a"*40, "user": {"type": "User", "login": "ExampleOpener", "id": 501},
      "merged_by": {"type": "User", "login": "OldName", "id": 902},
      "base": {"ref": "main", "repo": {"full_name": SOURCE, "id": 101}}}
EVENT = {"action": "closed", "number": 7, "repository": {"id": 101, "full_name": SOURCE}, "pull_request": PR}
SECRET = "synthetic-test-only-value-xxxxxxxxxxx"


class FakeGitHub:
    def __init__(self):
        self.content = None
        self.private = True
        self.puts = 0
        self.fail_once = False

    def __call__(self, path, query=None, method="GET", payload=None):
        if path == "repos/" + VAULT:
            return {"id": 202, "private": self.private, "visibility": "private" if self.private else "public",
                    "default_branch": "main", "full_name": VAULT}
        assert path == f"repos/{VAULT}/contents/Efforts/2026/efforts.json", path
        if method == "PUT":
            self.puts += 1
            if self.fail_once:
                self.fail_once = False
                raise GitHubError(409)
            if self.content is not None:
                assert payload["sha"] == "a"*40
            assert payload["branch"] == "main"
            self.content = json.loads(base64.b64decode(payload["content"]))
            return {"commit": {"sha": "b"*40}}
        if self.content is None:
            raise GitHubError(404)
        return {"sha": "a"*40, "type": "file", "encoding": "base64",
                "content": base64.b64encode(json.dumps(self.content).encode()).decode()}


class ReceiverTests(unittest.TestCase):
    def setUp(self):
        self.remote = FakeGitHub()
        self.actor = 902
        self.pr = deepcopy(PR)
        self.member = "active"
        self.hooks = EffortHooks(source_get=lambda *_: self.pr,
            ledger=PrivateGitHubLedger(VAULT, 202, self.remote), webhook_secret=SECRET, allowed_source_ids={101},
            roster={"schema": ROSTER, "organization": ORG, "verified_human_github_ids": [902, 903]},
            user_get=self.user_get, now=lambda: datetime(2027, 1, 1, tzinfo=timezone.utc))

    def user_get(self, _, route):
        return ({"type": "User", "login": "NewName", "id": self.actor} if route == "user" else
                {"state": self.member, "organization": {"login": ORG}, "user": {"id": self.actor}})

    def hook(self, event=EVENT, good=True):
        raw = json.dumps(event).encode()
        signature = "sha256=" + (hmac.new(SECRET.encode(), raw, sha256).hexdigest() if good else "0" * 64)
        return self.hooks.on_merge(raw, signature, "pull_request")

    def score(self, value=34, **extra):
        return self.hooks.on_score({"repository": SOURCE, "pull_request_number": 7, "effort_score": value, **extra}, "fixture")

    def test_pending_score_and_replay(self):
        self.assertEqual(self.hook(), "pending")
        pending = self.remote.content["pending_records"][0]
        self.assertEqual(pending["merged_by_github_user_id"], 902)
        self.assertEqual(pending["recorded_via_event"], "github_pr_merge")
        self.assertEqual(self.hook(), "unchanged")
        self.assertEqual(self.score(), "scored")
        self.assertEqual(self.hook(), "unchanged")
        row = self.remote.content["records"][0]
        self.assertEqual((row["github_opener_id"], row["merged_by"], row["merged_by_github_user_id"],
                          row["scored_by"], row["scored_by_github_user_id"], row["effort_score"]),
                         (501, "OldName", 902, "NewName", 902, 34))
        self.assertEqual(row["recorded_via_event"], "verified_merger_score")
        self.assertEqual(self.remote.content["year"], 2026)
        self.assertEqual(self.remote.puts, 2)

    def test_wrong_actor_or_membership_does_not_write(self):
        self.actor = 903
        with self.assertRaisesRegex(ScanError, "actual merger"):
            self.score()
        self.actor = 902
        self.member = "pending"
        with self.assertRaisesRegex(ScanError, "active HCC"):
            self.score()
        self.assertEqual(self.remote.puts, 0)

    def test_forged_non_merge_or_non_main_do_not_write(self):
        with self.assertRaisesRegex(ScanError, "signature"):
            self.hook(good=False)
        self.assertEqual(self.hook({**EVENT, "pull_request": {**PR, "merged": False}}), "ignored")
        self.assertEqual(self.hook({**EVENT, "pull_request": {**PR, "base": {**PR["base"], "ref": "dev"}}}), "ignored")
        self.assertEqual(self.remote.puts, 0)

    def test_fail_closed_on_public_destination_or_invalid_score(self):
        self.remote.private = False
        with self.assertRaisesRegex(ScanError, "private HCC main"):
            self.hook()
        with self.assertRaisesRegex(ScanError, "integer"):
            self.score(True)
        self.assertEqual(self.remote.puts, 0)

    def test_single_maintainer_self_score_is_explicit(self):
        self.pr["user"] = {"type": "User", "login": "NewName", "id": 902}
        self.hook()
        self.score()
        row = self.remote.content["records"][0]
        self.assertTrue(row["self_scored"])
        self.assertEqual([row[k] for k in ("github_opener_id", "merged_by_github_user_id", "scored_by_github_user_id")],
                         [902, 902, 902])

    def test_conflict_retry_and_private_audit(self):
        self.remote.fail_once = True
        self.hook()
        self.score()
        self.assertEqual(self.score(72, reason="Verified correction"), "corrected")
        self.assertEqual([x["effort_score"] for x in self.remote.content["records"][0]["score_history"]], [34,72])


if __name__ == "__main__":
    unittest.main()
