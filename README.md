[English](README.md) · [Türkçe](README.tr.md) · [Deutsch](README.de.md) · [العربية](README.ar.md) · [Kurmancî](README.ku.md) · [Español](README.es.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

# NextContribution

[Workflow and algorithm](docs/WORKFLOW.md)

**Every Effort Visible. Every Contribution Valued.**

## Working local module — 0.2.0-rc.1

NextContribution now runs as an independent contribution registry and a native page in the
same NextLife shell used by NextLog. Existing NextLife/NextID sessions supply automatic SSO.
English, Turkish, German and Arabic (RTL) are selectable. Record human/AI work segments,
separate effort/output/benefit, independently review attribution and append corrections/appeals.
Exact signed roles and subject-bound identities protect the institution API. NextDeveloper has
a separate ingestion-only credential. Private snapshots anchor to NextLedger without person scores.

[Architecture](docs/ARCHITECTURE.md) · [Release and operations](docs/RELEASE-0.2.0-rc.1.md) ·
[Roadmap](docs/ROADMAP.md) · [Live acceptance](docs/MODULE-ACCEPTANCE-2026-12-02.json).
Local candidate; production readiness and independent cryptographic proof verification remain open.

> This private repository is initialized from the Framework specification. Implementation, release and operational readiness require separate review. The original Framework material and history are preserved.
>
> [Source specification](https://github.com/human-centered-computing/nextlife-framework/blob/main/NextContribution/README.md) · [Planning and analysis](https://github.com/human-centered-computing/nextroadmap/tree/main/NextContribution)

> **Localization standard:** English is the canonical, default and fallback language; German, Turkish and Arabic are required selectable translations. Existing additional languages may be retained. See [HCC policy](https://github.com/human-centered-computing/.github/blob/main/POLICIES.md#10-multilingual-and-universal-design).

NextContribution is a NextLife initiative for recording, verifying, attributing, and appropriately recognizing human contributions across projects. It is designed to start within NextLife and eventually support deployment as an independent service.

## Repository and module dependencies

- **Independent product repository:** [NextContribution](https://github.com/human-centered-computing/nextcontribution)
- [Framework repository catalog](https://github.com/human-centered-computing/nextlife-framework/blob/main/README.md)

**Related modules and repositories (design references; not proof of runtime integration):**

- [NextDeveloper](https://github.com/human-centered-computing/nextdeveloper) · [Framework specification](https://github.com/human-centered-computing/nextlife-framework/blob/main/NextDeveloper/README.md)
- [NextCode](https://github.com/human-centered-computing/nextcode) · [Framework specification](https://github.com/human-centered-computing/nextlife-framework/blob/main/NextCode/README.md)
- [NextAudit](https://github.com/human-centered-computing/nextaudit) · [Framework specification](https://github.com/human-centered-computing/nextlife-framework/blob/main/NextAudit/README.md)
- [NextResult](https://github.com/human-centered-computing/nextresult) · [Framework specification](https://github.com/human-centered-computing/nextlife-framework/blob/main/NextResult/README.md)
- [NextID](https://github.com/human-centered-computing/nextid) · [Framework specification](https://github.com/human-centered-computing/nextlife-framework/blob/main/NextID/README.md)

## Scope

Contributions may include software development, ideas, architecture, research, scholarly work, book and content authorship, design, translation, editing, testing, and review. The person who uploads a file to GitHub or GitLab is not necessarily its author.

## Original framework architecture — retained design baseline

- **Contribution service:** A provider-independent registry of projects, people, roles, evidence, and reviewed contributions.
- **Sources:** GitHub, self-hosted GitLab, and potentially other project or institutional systems.
- **System of record:** A proposed PostgreSQL database, with access controls and audit history.
- **Review:** Contribution declarations and evidence are checked by authorized reviewers. Corrections and disputes require traceable decisions.
- **Future blockchain verification:** Approved record hashes and verification timestamps may be anchored to a blockchain. Confidential content and personal data should not be written directly on-chain.

## Principles

1. **Recognition:** Meaningful work extends beyond code commits.
2. **Evidence-based credit:** Version history may support attribution but does not by itself establish conceptual authorship or legal ownership.
3. **Distinct roles:** Project originators, authors, maintainers, and later contributors are recorded separately.
4. **Privacy:** Private-project contribution records are not published automatically.
5. **Accountability:** Corrections leave an understandable, auditable trail.
6. **Independence:** The contribution system must not depend on any single code-hosting provider.

## Initial roadmap

1. Define the contribution data model and declaration/review workflow in NextLife.
2. Prototype GitHub integration and generation of reviewed contribution summaries.
3. Align with the existing story-level authorship registry in Human-Centered Universe.
4. Add local GitLab integration; evaluate blockchain integrity anchoring later.

## Existing records

NextLife already keeps its initial origin and contribution documents in [docs/attribution](https://github.com/human-centered-computing/nextlife-framework/blob/main/docs/attribution/README.md). NextContribution will complement, rather than silently overwrite, those records.

**Status:** Executable local attribution pilot with optional NextLedger anchoring; see the dated implementation and acceptance above.

## NextDeveloper integration

The software factory captures human, AI-assisted and independently verified contributions, not a separate competing contribution ledger. Record technical, design, knowledge, collaboration, sustainability and human-impact evidence; distinguish attribution from upload identity. Contributors may inspect and contest evaluations. No automatic ranking or consequential personnel decision based solely on telemetry. GitHub is the first source adapter, with local adapters evaluated later.

### Institution-bound deployments (opt-in)

Each institution must provision its own private NextContribution database or
schema and database credentials. Do not point different deployments at the same
Compose volume, database, or schema. Set `NEXTCONTRIBUTION_INSTITUTION_ID` to
that installation's stable identifier, enable OIDC, and configure the exact
trusted HTTPS issuer and its trusted JWK endpoint. The issuer must include
`nextcontribution-api` in the audience and an exact string `institution_id`
in the **access token** for authorized sessions. Do not allow users or
federated identity providers to edit that claim. Configure NextRole permissions
as before; matching a tenant is not a permission grant. Do not expose or
automatically publish records or summaries from this database.

Start the new mode on a fresh database. The service stores the institutional
identifier and issuer in Flyway-managed database state and refuses to start
on a mismatch or if institution mode is removed from a bound database. It
does not automatically claim a registry containing records or previously
started in legacy mode, even if it is empty. To migrate
existing data or change issuer, plan an explicit institution-reviewed
migration with a trusted source and a fresh destination. Never run legacy
versions and institution mode against the same database or restore a bound
database into the legacy application. Legacy unbound local profiles remain
unchanged and are not a supported isolation boundary for institutions.

Keep the separate unsigned factory credential and ledger anchoring disabled
in this mode until their institutional isolation is independently verified.
This does not add per-project visibility or cross-institution access. Use
independent credentials, backup/restore boundaries and private networking;
the application binding is not a substitute for database access control.

This boundary does not record or infer consent. An institution must establish
its basis for internal contribution recording and obtain separate approval
before sharing outside it. A future approved distribution feature should
send only a purpose-limited display copy to permitted institutions and
audiences, never forward the source registry, evidence, or credentials.
This profile does not distribute any record.
