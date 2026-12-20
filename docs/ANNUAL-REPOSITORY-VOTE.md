# Annual repository weight vote — private offline tally

Voting takes place **December 31, Europe/Istanbul**, from local midnight inclusive to January 1 midnight exclusive. Finalization is allowed only after the window closes. For the 2026 vote the UTC interval is December 30 at 21:00 inclusive to December 31 at 21:00 exclusive.

Each independently verified, active human member of the **human-centered-computing** GitHub organization can submit one equal, optional ballot. For **each** eligible active repository it asks: **Was the work produced by this repository this year useful?** Voters answer **Yes** or **No** to every item and can answer Yes to multiple repositories. A missing answer invalidates the ballot rather than being treated as No. Nonvoters and invalid ballots contribute no Yes or No responses. Repository eligibility and person/account mapping must be established outside this tool by an authorized reviewer and frozen as trusted snapshots. A GitHub account is not itself proof of a human or of voting authority.

## Inputs (local trusted files)

All three JSON documents carry the same year, timezone and organization. Below are synthetic examples only. The approved snapshot IDs must also match the ballot export, and the eligible repository sets must match exactly; case differences in ordinary GitHub names do not create separate repositories.

**Verified members (`members.json`)**

    {
      "schema": "nextcontribution.annual-repository-vote-members.v1",
      "year": 2026,
      "timezone": "Europe/Istanbul",
      "organization": "human-centered-computing",
      "snapshot_id": "members-2026-reviewed",
      "members": [
        {
          "github_user_id": 1001,
          "github_login": "synthetic-member",
          "github_account_type": "User",
          "membership_state": "active",
          "human_verified": true,
          "verified_person_key": "opaque-person-1"
        }
      ]
    }

The opaque person reference comes from the authorized verification process, which records one canonical GitHub account for each human. Do not put a name, email, government identifier or other direct personal identifier in that field. Duplicate identities, multiple accounts linked to the same verified person, bots, inactive membership, or an unverified human in this authoritative roster invalidate the roster. The calculator does not verify signatures, fetch GitHub membership, determine who controls an account, or establish whether an individual receipt is authentic. Receipt timestamps and identities must come from the separately authorized ballot process, not a voter's editable local clock or a self-asserted export.

**Eligible active repositories (`eligible.json`)**

    {
      "schema": "nextcontribution.annual-repository-vote-eligibility.v1",
      "year": 2026,
      "timezone": "Europe/Istanbul",
      "organization": "human-centered-computing",
      "snapshot_id": "active-repositories-2026-reviewed",
      "eligible_active_repositories": ["human-centered-computing/example"]
    }

Use the exact final reviewed active-repository set accepted by the annual effort calculation. Missing, extra or inactive repositories are not silently substituted; reconcile the sources before calculating.

**Ballot export (`ballots.json`)**

    {
      "schema": "nextcontribution.annual-repository-vote-ballots.v1",
      "year": 2026,
      "timezone": "Europe/Istanbul",
      "organization": "human-centered-computing",
      "eligibility_snapshot_id": "active-repositories-2026-reviewed",
      "membership_snapshot_id": "members-2026-reviewed",
      "eligible_active_repositories": ["human-centered-computing/example"],
      "ballots": [
        {
          "github_user_id": 1001,
          "github_login": "synthetic-member",
          "submitted_at": "2026-12-31T10:15:00+03:00",
          "answers": {"human-centered-computing/example": true}
        }
      ]
    }

In the source format true means Yes and false means No; any other value is invalid. A wrong identity, nonmember, invalid timestamp, late/early vote, inactive repository, omitted repository answer, or non-boolean answer eliminates that specific ballot. If more than one otherwise-valid submission survives for a member, **all disputed submissions for that member are excluded** rather than choosing which one prevails. A malformed document or mismatched roster/eligible-set snapshot blocks the tally. Output records counts by rejection reason, not individual ballot data. If no valid ballots remain, or every valid answer is No, no verified weight manifest is emitted.

## Finalization

On an authorized computer after closing, with Python 3.10+ and IANA timezone data:

    mkdir -p -m 700 "$HOME/.nextcontribution"
    python3 tools/annual_repository_vote.py --year 2026 \
      --members "$HOME/.nextcontribution/members.json" \
      --active-repositories "$HOME/.nextcontribution/eligible.json" \
      --ballots "$HOME/.nextcontribution/ballots.json" \
      --output "$HOME/.nextcontribution/repository-weights-2026.json"

Use a private directory outside Git; the tool refuses real execution in CI and creates a new output file with permissions 0600. It never overwrites an earlier result. The manifest `nextcontribution.annual-repository-weights.v1` has one row for each approved repository. The **authoritative** weight is each repository's integer `yes_votes` divided by the manifest's integer `total_yes`. Equal Yes counts give exactly equal weights, and a repository with no Yes stays at zero. The `weight_basis_points` column is **display only**, marked by `weight_basis_points_display_only: true`; it uses largest-remainder formatting with canonical repository name as the display tie-breaker and totals **10,000**. For example, three equal Yes counts are each exactly one third even if displayed as 3,334 / 3,333 / 3,333 basis points. Never use those rounded fields for allocation. The calculator can consume the output, but this tool does not measure effort, evaluate benefit, issue coins, open a poll, fetch members or ask anyone to vote. Votes, memberships, small-cohort counts and final weights remain private unless separately authorized. Public test jobs use synthetic data only.
