"""Private NextContribution GitHub webhook and effort-score receiver.

Deployment requires a managed HTTPS gateway and a separately authorized private
GitHub ledger repository. Never point any credential or data at the public template.
"""
import base64
from datetime import datetime, timezone
import hashlib
import hmac
import json
import os
import re
from urllib import error, request

from record_effort import ORG, ROSTER, ISTANBUL, ScanError, account, apply, metadata, positive, require
from github_effort import timestamp

REPO = re.compile(r"human-centered-computing/[a-z0-9][a-z0-9_.-]{0,99}")
DIGEST = re.compile(r"sha256=[a-f0-9]{64}")
TOKEN = re.compile(r"[A-Za-z0-9_\-]{15,512}")
LIMIT = 2 * 1024 * 1024


class GitHubError(Exception):
    def __init__(self, status):
        self.status = status
        super().__init__("GitHub request failed")


class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def github(token, path, query=None, method="GET", payload=None):
    from urllib.parse import urlencode
    require(isinstance(token, str) and TOKEN.fullmatch(token), "Missing or invalid GitHub credential.")
    url = "https://api.github.com/" + path + ("?" + urlencode(query) if query else "")
    req = request.Request(url, None if payload is None else json.dumps(payload).encode("utf-8"),
                          {"Authorization": "Bearer " + token, "Accept": "application/vnd.github+json",
                           "Content-Type": "application/json", "User-Agent": "NextContribution-Effort"}, method=method)
    try:
        with request.build_opener(NoRedirect()).open(req, timeout=8) as response:
            raw = response.read(10 * LIMIT + 1)
            require(len(raw) <= 10 * LIMIT, "GitHub response too large.")
            return json.loads(raw)
    except error.HTTPError as exc:
        raise GitHubError(exc.code) from None
    except (error.URLError, TimeoutError, ValueError):
        raise GitHubError(503) from None


def slug(value):
    require(isinstance(value, str) and REPO.fullmatch(value) and not value.endswith(".git"), "Invalid HCC repository.")
    return value


class PrivateGitHubLedger:
    def __init__(self, repo, repo_id, api):
        self.repo = slug(repo)
        require(self.repo != ORG + "/nextcontribution" and positive(repo_id), "Use a separate private ledger repository.")
        self.repo_id, self.api = repo_id, api

    def verify_destination(self):
        row = self.api("repos/" + self.repo)
        require(isinstance(row, dict) and row.get("id") == self.repo_id and row.get("private") is True
                and row.get("visibility") == "private" and row.get("default_branch") == "main"
                and row.get("full_name", "").casefold() == self.repo,
                "Ledger destination is not the configured private HCC main repository.")

    def update(self, year, change):
        require(type(year) is int and 2026 <= year <= 9999, "Invalid effort year.")
        path = f"repos/{self.repo}/contents/Efforts/{year}/efforts.json"
        for _ in range(4):
            self.verify_destination()
            sha, ledger = None, None
            try:
                raw = self.api(path, {"ref": "main"})
            except GitHubError as exc:
                if exc.status != 404:
                    raise
            else:
                require(raw.get("type") == "file" and raw.get("encoding") == "base64"
                        and re.fullmatch(r"[a-f0-9]{40}", raw.get("sha", "")), "Unexpected GitHub ledger metadata.")
                sha = raw["sha"]
                ledger = json.loads(base64.b64decode("".join(raw["content"].split()), validate=True))
            updated, result = change(ledger)
            if result == "unchanged":
                return result
            # The actor fields in each row identify people. This receipt identifies the writer.
            target = updated["pending_records"][-1] if result == "pending" else updated["records"][-1]
            target["recorded_via"] = "nextcontribution_private_effort_receiver"
            target["recorded_via_event"] = "github_pr_merge" if result == "pending" else "verified_merger_score"
            if result != "pending":
                target["self_scored"] = target["github_opener_id"] == target["scored_by_github_user_id"]
            raw = (json.dumps(updated, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
            require(len(raw) < 1024 * 1024, "Ledger exceeds safe Contents API size; stop and reconcile before writing.")
            body = {"branch": "main", "message": "Update private annual effort ledger",
                    "content": base64.b64encode(raw).decode("ascii")}
            if sha is not None:
                body["sha"] = sha
            self.verify_destination()
            try:
                reply = self.api(path, method="PUT", payload=body)
            except GitHubError as exc:
                if exc.status in (409, 422):
                    continue
                raise
            require(isinstance(reply, dict) and reply.get("commit", {}).get("sha"), "GitHub did not confirm ledger update.")
            return result
        raise GitHubError(409)


class EffortHooks:
    def __init__(self, *, source_get, ledger, webhook_secret, allowed_source_ids, roster, user_get, now=None):
        require(isinstance(webhook_secret, str) and len(webhook_secret) >= 32, "Configure a strong webhook secret.")
        require(bool(allowed_source_ids) and all(positive(x) for x in allowed_source_ids),
                "Configure an explicit set of pilot repositories.")
        require(isinstance(roster, dict) and roster.get("schema") == ROSTER and roster.get("organization") == ORG
                and isinstance(roster.get("verified_human_github_ids"), list)
                and all(positive(x) for x in roster["verified_human_github_ids"]), "Configure a verified-human roster.")
        self.source_get, self.ledger, self.secret = source_get, ledger, webhook_secret.encode()
        self.allowed, self.roster, self.user_get = set(allowed_source_ids), set(roster["verified_human_github_ids"]), user_get
        self.now = now or (lambda: datetime.now(timezone.utc))

    def source(self, repo, number):
        repo = slug(repo)
        require(repo != self.ledger.repo and positive(number), "Invalid source PR.")
        path = f"repos/{repo}/pulls/{number}"
        item = self.source_get(path, {})
        year = timestamp(item.get("merged_at")).astimezone(ISTANBUL).year
        dest = (item.get("base") or {}).get("repo") or {}
        require(dest.get("id") in self.allowed and type(dest.get("id")) is int, "The source repository is outside the pilot.")
        item, merged = metadata(lambda *_: item, repo, number, year)
        return item, merged, year

    def on_merge(self, raw, signature, event_type):
        require(isinstance(raw, bytes) and len(raw) <= LIMIT and isinstance(signature, str)
                and DIGEST.fullmatch(signature), "Invalid webhook envelope.")
        expected = "sha256=" + hmac.new(self.secret, raw, hashlib.sha256).hexdigest()
        require(hmac.compare_digest(expected, signature), "Invalid webhook signature.")
        if event_type != "pull_request":
            return "ignored"
        body = json.loads(raw)
        pr = body.get("pull_request", {})
        if body.get("action") != "closed" or pr.get("merged") is not True or (pr.get("base") or {}).get("ref") != "main":
            return "ignored"
        received = body.get("repository") or {}
        if type(received.get("id")) is not int or received["id"] not in self.allowed:
            return "ignored"
        repo, number = slug(received.get("full_name", "").casefold()), body.get("number")
        item, merged, year = self.source(repo, number)
        require(item["base"]["repo"]["id"] == received["id"] and item["id"] == pr.get("id"),
                "Webhook and GitHub PR identities differ.")
        return self.ledger.update(year, lambda orig: apply(orig, repo, number, year, item, merged, self.now()))

    def on_score(self, body, credential):
        require(isinstance(body, dict) and set(body) <= {"repository", "pull_request_number", "effort_score", "reason"},
                "Unexpected score fields.")
        repo, number, score = slug(body.get("repository")), body.get("pull_request_number"), body.get("effort_score")
        require(type(score) is int and 1 <= score <= 100, "Effort score must be an integer from 1 to 100.")
        actor = account(self.user_get(credential, "user"))
        require(actor is not None and actor[1] in self.roster, "Not a verified human scorer.")
        membership = self.user_get(credential, "user/memberships/orgs/" + ORG)
        require(isinstance(membership, dict) and membership.get("state") == "active"
                and membership.get("organization", {}).get("login", "").casefold() == ORG
                and membership.get("user", {}).get("id") == actor[1], "An active HCC membership is required.")
        item, merged, year = self.source(repo, number)
        merger = account(item.get("merged_by"))
        require(merger is not None and merger[1] == actor[1], "Only the actual merger may score.")
        return self.ledger.update(year, lambda orig: apply(orig, repo, number, year, item, merged, self.now(),
                                                            score, actor, body.get("reason")))


def make_wsgi(hooks):
    def endpoint(env, send):
        status, result = "400 Bad Request", {"status": "invalid_request"}
        try:
            path = env.get("PATH_INFO")
            if env.get("REQUEST_METHOD") != "POST" or path not in ("/webhooks/github", "/effort/score"):
                status, result = "404 Not Found", {"status": "not_found"}
            else:
                size = int(env.get("CONTENT_LENGTH") or 0)
                require(0 < size <= LIMIT, "Invalid request size.")
                raw = env["wsgi.input"].read(size)
                require(len(raw) == size, "Incomplete body.")
                if path == "/webhooks/github":
                    state = hooks.on_merge(raw, env.get("HTTP_X_HUB_SIGNATURE_256"), env.get("HTTP_X_GITHUB_EVENT"))
                else:
                    header = env.get("HTTP_AUTHORIZATION", "")
                    require(header.startswith("Bearer ") and TOKEN.fullmatch(header[7:]), "Invalid GitHub session credential.")
                    state = hooks.on_score(json.loads(raw), header[7:])
                status, result = "200 OK", {"status": state}
        except GitHubError:
            status, result = "503 Service Unavailable", {"status": "github_or_ledger_unavailable"}
        except (ScanError, TypeError, ValueError, KeyError, AttributeError):
            pass
        payload = json.dumps(result).encode()
        send(status, [("Content-Type", "application/json"), ("Cache-Control", "no-store"),
                      ("Content-Length", str(len(payload)))])
        return [payload]
    return endpoint


def application_from_env():
    from record_effort import private_path, read
    ledger_repo = os.environ["EFFORT_LEDGER_REPO"]
    ledger_id = int(os.environ["EFFORT_LEDGER_REPO_ID"])
    roster = read(private_path(os.environ["EFFORT_VERIFIED_ROSTER"]))
    allowed = {int(value) for value in os.environ["EFFORT_SOURCE_REPO_IDS"].split(",")}
    require(ledger_id not in allowed, "Ledger repo cannot be an event source.")
    def source_get(path, query):
        return github(os.environ["EFFORT_SOURCE_GITHUB_TOKEN"], path, query)
    def sink_api(path, query=None, **kwargs):
        return github(os.environ["EFFORT_LEDGER_GITHUB_TOKEN"], path, query, **kwargs)
    sink = PrivateGitHubLedger(ledger_repo, ledger_id, sink_api)
    sink.verify_destination()
    return make_wsgi(EffortHooks(source_get=source_get, ledger=sink,
                                  webhook_secret=os.environ["EFFORT_WEBHOOK_SECRET"], allowed_source_ids=allowed,
                                  roster=roster, user_get=github))


if __name__ == "__main__":
    from wsgiref.simple_server import WSGIRequestHandler, make_server

    class QuietHandler(WSGIRequestHandler):
        def log_message(self, format, *args):
            pass

    # Reference worker only. Deploy behind a managed HTTPS proxy; never bind it publicly.
    with make_server("127.0.0.1", int(os.environ.get("EFFORT_PORT", "8093")), application_from_env(),
                     handler_class=QuietHandler) as server:
        server.serve_forever()
