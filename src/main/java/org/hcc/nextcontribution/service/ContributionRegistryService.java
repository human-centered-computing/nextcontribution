package org.hcc.nextcontribution.service;

import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.sql.Timestamp;
import java.time.Clock;
import java.time.Instant;
import java.util.List;
import java.util.Locale;
import java.util.Optional;
import java.util.UUID;
import org.hcc.nextcontribution.model.ContributionModels;
import org.hcc.nextcontribution.model.ContributionModels.ApprovalRecord;
import org.hcc.nextcontribution.model.ContributionModels.ApprovalRequest;
import org.hcc.nextcontribution.model.ContributionModels.ApprovalStatus;
import org.hcc.nextcontribution.model.ContributionModels.BenefitStatus;
import org.hcc.nextcontribution.model.ContributionModels.ContributionProfile;
import org.hcc.nextcontribution.model.ContributionModels.ContributionRecord;
import org.hcc.nextcontribution.model.ContributionModels.ContributionSummary;
import org.hcc.nextcontribution.model.ContributionModels.ContributionType;
import org.hcc.nextcontribution.model.ContributionModels.ContributorSegment;
import org.hcc.nextcontribution.model.ContributionModels.CorrectionRecord;
import org.hcc.nextcontribution.model.ContributionModels.CorrectionRequest;
import org.hcc.nextcontribution.model.ContributionModels.CreateContributionRequest;
import org.hcc.nextcontribution.model.ContributionModels.EffortProfile;
import org.hcc.nextcontribution.model.ContributionModels.EnvelopeReceipt;
import org.hcc.nextcontribution.model.ContributionModels.HumanBenefitProfile;
import org.hcc.nextcontribution.model.ContributionModels.NextDeveloperEnvelopeRequest;
import org.hcc.nextcontribution.model.ContributionModels.ReviewRecord;
import org.hcc.nextcontribution.model.ContributionModels.ReviewRequest;
import org.hcc.nextcontribution.model.ContributionModels.VerificationStatus;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

@Service
public class ContributionRegistryService {

    private final JdbcClient jdbc;
    private final ObjectMapper objectMapper;
    private final Clock clock;
    private final org.hcc.nextcontribution.ledger.LedgerOutbox ledger;

    public ContributionRegistryService(JdbcClient jdbc, ObjectMapper objectMapper, Clock clock, org.hcc.nextcontribution.ledger.LedgerOutbox ledger) {
        this.jdbc = jdbc;
        this.objectMapper = objectMapper;
        this.clock = clock;
        this.ledger = ledger;
    }

    @Transactional
    public ContributionRecord recordContribution(CreateContributionRequest req) {
        if(req.contributors().stream().anyMatch(c -> c.actorType().startsWith("AI") && c.humanAuthorshipDeclared()))
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST,"AI segments cannot declare human authorship");
        if(req.contributors().stream().anyMatch(c -> c.actorType().startsWith("AI")) && !req.aiAssisted())
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST,"AI segments require AI assistance disclosure");
        Optional<ContributionRecord> existing = findByEventId(req.eventId(), true);
        if (existing.isPresent()) {
            String prior=jdbc.sql("SELECT request_digest FROM contributions WHERE event_id=:event")
                    .param("event",req.eventId()).query((r,n)->r.getString(1)).single();
            if (prior!=null && !prior.equals(org.hcc.nextcontribution.ledger.LedgerWire.digest(toJson(req).getBytes(java.nio.charset.StandardCharsets.UTF_8))))
                throw new ResponseStatusException(HttpStatus.CONFLICT,"Event ID conflicts with the original contribution request");
            return existing.get();
        }

        String id = "nct-" + UUID.randomUUID();
        Instant now = clock.instant();

        EffortProfile effort = req.effort() != null ? req.effort() : new EffortProfile(
                "UNKNOWN (not declared)",
                "Not declared",
                "Not declared",
                "Not declared",
                "Not declared",
                req.aiAssisted() ? "AI-assisted (details in contributor segments)" : "Human-authored"
        );
        ContributionProfile contribution = req.contribution() != null ? req.contribution() : new ContributionProfile(
                req.aiAssisted() ? ContributionType.HUMAN_AI_COLLABORATION : ContributionType.CODE_MULTI_COMMIT,
                "Recorded via attribution envelope",
                "Pending independent review",
                "Pending sustainability review",
                req.revisionId() != null && !req.revisionId().isBlank() ? List.of(req.revisionId()) : List.of(),
                List.of()
        );
        HumanBenefitProfile benefit = req.humanBenefit() != null ? req.humanBenefit() : new HumanBenefitProfile(
                BenefitStatus.UNKNOWN,
                "Not specified yet",
                "Unknown",
                "Not specified yet",
                "Unknown (distinct from zero)",
                "Outcome measurement belongs to NextResult; unknown is distinct from zero."
        );

        jdbc.sql("""
                INSERT INTO contributions (
                    contribution_id, event_id, project_id, task_id, artifact_id, revision_id,
                    uploader_actor_id, uploader_actor_type, title, contributors_json, ai_assisted,
                    effort_json, contribution_json, benefit_json, verification_status, approval_status, recorded_at
                ) VALUES (
                    :id, :eventId, :projectId, :taskId, :artifactId, :revisionId,
                    :uploaderId, :uploaderType, :title, :contributorsJson, :aiAssisted,
                    :effortJson, :contributionJson, :benefitJson, :status, :approvalStatus, :recordedAt
                )
                """)
                .param("id", id)
                .param("eventId", req.eventId())
                .param("projectId", req.projectId())
                .param("taskId", req.taskId())
                .param("artifactId", req.artifactId())
                .param("revisionId", req.revisionId())
                .param("uploaderId", req.uploaderActorId())
                .param("uploaderType", req.uploaderActorType())
                .param("title", req.title())
                .param("contributorsJson", toJson(req.contributors()))
                .param("aiAssisted", req.aiAssisted())
                .param("effortJson", toJson(effort))
                .param("contributionJson", toJson(contribution))
                .param("benefitJson", toJson(benefit))
                .param("status", VerificationStatus.DECLARED_UNVERIFIED.name())
                .param("approvalStatus", ApprovalStatus.PENDING_APPROVAL.name())
                .param("recordedAt", Timestamp.from(now))
                .update();

        jdbc.sql("UPDATE contributions SET request_digest=:digest WHERE contribution_id=:id")
                .param("id",id).param("digest",org.hcc.nextcontribution.ledger.LedgerWire.digest(toJson(req).getBytes(java.nio.charset.StandardCharsets.UTF_8))).update();
        ledger.enqueue(id,getById(id,false));
        return getById(id, false);
    }

    @Transactional
    public EnvelopeReceipt recordNextDeveloperEnvelope(NextDeveloperEnvelopeRequest env) {
        CreateContributionRequest req = new CreateContributionRequest(
                env.eventId(),
                env.projectId(),
                env.taskId(),
                env.artifactId(),
                env.revisionId(),
                env.uploaderActorId(),
                env.uploaderActorType(),
                "NextDeveloper revision evidence " + env.taskId() + " (" + env.revisionId() + ")",
                env.contributorSegments(),
                env.aiAssisted(),
                new EffortProfile(
                        "UNKNOWN (not declared by automated envelope)",
                        "Software factory task segment",
                        "Recorded in NextDeveloper task spec",
                        "Role-scoped engineering",
                        "Accountable human preserved in NextDeveloper",
                        env.aiAssisted() ? "Human + AI segments declared separately" : "Human-only segments"
                ),
                new ContributionProfile(
                        env.aiAssisted() ? ContributionType.HUMAN_AI_COLLABORATION : ContributionType.CODE_MULTI_COMMIT,
                        "Linked to task " + env.taskId() + " and revision " + env.revisionId(),
                        "Subject to independent NextAudit/human verification",
                        "Policy revision " + env.securityPolicyRevision(),
                        env.revisionId() != null ? List.of(env.revisionId()) : List.of(),
                        List.of("nextdeveloper:evidence:" + env.evidenceId())
                ),
                new HumanBenefitProfile(
                        BenefitStatus.UNKNOWN,
                        "Tracked in NextDeveloper purpose / NextResult",
                        "Unknown",
                        "Expected benefit tracked separately; not claimed verified",
                        "Not yet observed (distinct from zero)",
                        "Completed software revision does not prove human benefit."
                )
        );
        ContributionRecord rec = recordContribution(req);
        return new EnvelopeReceipt(
                rec.contributionId(),
                env.evidenceId(),
                rec.eventId(),
                rec.verificationStatus().name(),
                ContributionModels.MODE_DISCLOSURE,
                rec.duplicateSuppressed(),
                rec.recordedAt()
        );
    }

    @Transactional
    public ContributionRecord submitIndependentReview(String contributionId, ReviewRequest req) {
        jdbc.sql("SELECT contribution_id FROM contributions WHERE contribution_id=:id FOR UPDATE").param("id",contributionId).query(String.class).optional();
        ContributionRecord record = getById(contributionId, false);
        String reviewerType = req.reviewerActorType().trim().toUpperCase(Locale.ROOT);
        if (!"HUMAN".equals(reviewerType)) {
            throw new ResponseStatusException(HttpStatus.FORBIDDEN,
                    "Only an independent HUMAN reviewer may verify contribution attribution.");
        }
        boolean isSelf = req.reviewerActorId().equals(record.uploaderActorId())
                || record.contributors().stream().anyMatch(c -> c.actorId().equals(req.reviewerActorId()));
        if (isSelf) {
            throw new ResponseStatusException(HttpStatus.FORBIDDEN,
                    "Self-review is prohibited: uploader or listed contributor cannot independently verify own record.");
        }

        String normalizedOutcome = req.outcome().trim().toUpperCase(Locale.ROOT);
        VerificationStatus nextStatus = switch (normalizedOutcome) {
            case "VERIFIED" -> VerificationStatus.INDEPENDENTLY_VERIFIED;
            case "CORRECTION_REQUESTED" -> VerificationStatus.CORRECTION_REQUESTED;
            default -> throw new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "Review outcome must be VERIFIED or CORRECTION_REQUESTED.");
        };

        Instant now = clock.instant();
        jdbc.sql("""
                INSERT INTO contribution_reviews (review_id, contribution_id, reviewer_actor_id, outcome, rationale, reviewed_at)
                VALUES (:reviewId, :cid, :reviewerId, :outcome, :rationale, :reviewedAt)
                """)
                .param("reviewId", "nct-rev-" + UUID.randomUUID())
                .param("cid", contributionId)
                .param("reviewerId", req.reviewerActorId())
                .param("outcome", normalizedOutcome)
                .param("rationale", req.rationale())
                .param("reviewedAt", Timestamp.from(now))
                .update();

        jdbc.sql("UPDATE contributions SET verification_status = :status WHERE contribution_id = :cid")
                .param("status", nextStatus.name())
                .param("cid", contributionId)
                .update();

        ledger.enqueue(contributionId,getById(contributionId,false));
        return getById(contributionId, false);
    }

    @Transactional
    public ContributionRecord recordCorrectionOrAppeal(String contributionId, CorrectionRequest req) {
        jdbc.sql("SELECT contribution_id FROM contributions WHERE contribution_id=:id FOR UPDATE").param("id",contributionId).query(String.class).optional();
        ContributionRecord record = getById(contributionId, false);
        Instant now = clock.instant();
        String type = req.correctionType().trim().toUpperCase(Locale.ROOT);
        if(!List.of("APPEAL","CORRECTION").contains(type))
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST,"Correction type must be CORRECTION or APPEAL");
        VerificationStatus nextStatus = "APPEAL".equals(type)
                ? VerificationStatus.CONTESTED_APPEAL_OPEN
                : VerificationStatus.CORRECTION_REQUESTED;

        jdbc.sql("""
                INSERT INTO contribution_corrections (
                    correction_id, contribution_id, requester_actor_id, correction_type,
                    description, updated_human_ai_division, recorded_at
                ) VALUES (:corrId, :cid, :requesterId, :type, :desc, :division, :recordedAt)
                """)
                .param("corrId", "nct-corr-" + UUID.randomUUID())
                .param("cid", contributionId)
                .param("requesterId", req.requesterActorId())
                .param("type", type)
                .param("desc", req.description())
                .param("division", req.updatedHumanAiDivision())
                .param("recordedAt", Timestamp.from(now))
                .update();

        if (req.updatedHumanAiDivision() != null && !req.updatedHumanAiDivision().isBlank()) {
            EffortProfile updatedEffort = new EffortProfile(
                    record.effort().declaredDurationNaturalUnit(),
                    record.effort().workNature(),
                    record.effort().difficultyAndObstacles(),
                    record.effort().expertiseApplied(),
                    record.effort().responsibilityAssumed(),
                    req.updatedHumanAiDivision()
            );
            jdbc.sql("UPDATE contributions SET effort_json = :effortJson, verification_status = :status WHERE contribution_id = :cid")
                    .param("effortJson", toJson(updatedEffort))
                    .param("status", nextStatus.name())
                    .param("cid", contributionId)
                    .update();
        } else {
            jdbc.sql("UPDATE contributions SET verification_status = :status WHERE contribution_id = :cid")
                    .param("status", nextStatus.name())
                    .param("cid", contributionId)
                    .update();
        }
        ledger.enqueue(contributionId,getById(contributionId,false));
        return getById(contributionId, false);
    }

    @Transactional
    public ContributionRecord submitHumanApproval(String contributionId, ApprovalRequest req) {
        ContributionRecord record = getById(contributionId, false);
        String approverType = req.approverActorType() == null ? "" : req.approverActorType().trim().toUpperCase(Locale.ROOT);
        if (!"HUMAN".equals(approverType)) {
            throw new ResponseStatusException(HttpStatus.FORBIDDEN,
                    "Only an authenticated HUMAN approver may issue a contribution approval decision.");
        }
        String approverId = req.approverActorId() == null ? "" : req.approverActorId().trim();
        if (approverId.isBlank()) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Approver actor ID is required.");
        }
        boolean isSelf = approverId.equals(record.uploaderActorId())
                || record.contributors().stream().anyMatch(c -> approverId.equals(c.actorId()));
        if (isSelf) {
            throw new ResponseStatusException(HttpStatus.FORBIDDEN,
                    "Self-approval is prohibited: uploader or listed contributor cannot approve their own contribution.");
        }

        String normalizedDecision = req.decision().trim().toUpperCase(Locale.ROOT);
        ApprovalStatus nextApprovalStatus = switch (normalizedDecision) {
            case "APPROVE" -> ApprovalStatus.HUMAN_APPROVED;
            case "REQUEST_CORRECTION" -> ApprovalStatus.CORRECTION_REQUESTED;
            case "REJECT" -> ApprovalStatus.REJECTED;
            default -> throw new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "Approval decision must be APPROVE, REQUEST_CORRECTION, or REJECT.");
        };

        Instant now = clock.instant();
        String approverName = (req.approverName() == null || req.approverName().isBlank()) ? approverId : req.approverName().trim();
        jdbc.sql("""
                INSERT INTO contribution_approvals (
                    approval_id, contribution_id, approver_actor_id, approver_name, decision, rationale, decided_at
                ) VALUES (
                    :approvalId, :cid, :approverId, :approverName, :decision, :rationale, :decidedAt
                )
                """)
                .param("approvalId", "nct-app-" + UUID.randomUUID())
                .param("cid", contributionId)
                .param("approverId", approverId)
                .param("approverName", approverName)
                .param("decision", normalizedDecision)
                .param("rationale", req.rationale().trim())
                .param("decidedAt", Timestamp.from(now))
                .update();

        if (nextApprovalStatus == ApprovalStatus.CORRECTION_REQUESTED
                && record.verificationStatus() != VerificationStatus.CONTESTED_APPEAL_OPEN) {
            jdbc.sql("UPDATE contributions SET approval_status = :approvalStatus, verification_status = :vStatus WHERE contribution_id = :cid")
                    .param("approvalStatus", nextApprovalStatus.name())
                    .param("vStatus", VerificationStatus.CORRECTION_REQUESTED.name())
                    .param("cid", contributionId)
                    .update();
        } else {
            jdbc.sql("UPDATE contributions SET approval_status = :approvalStatus WHERE contribution_id = :cid")
                    .param("approvalStatus", nextApprovalStatus.name())
                    .param("cid", contributionId)
                    .update();
        }

        return getById(contributionId, false);
    }

    public ContributionSummary summarize() {
        List<ContributionRecord> all = listAll();
        long pending = all.stream().filter(c -> c.approvalStatus() == ApprovalStatus.PENDING_APPROVAL).count();
        long approved = all.stream().filter(c -> c.approvalStatus() == ApprovalStatus.HUMAN_APPROVED).count();
        long correction = all.stream().filter(c -> c.approvalStatus() == ApprovalStatus.CORRECTION_REQUESTED
                || c.verificationStatus() == VerificationStatus.CORRECTION_REQUESTED).count();
        long rejected = all.stream().filter(c -> c.approvalStatus() == ApprovalStatus.REJECTED).count();
        long verified = all.stream().filter(c -> c.verificationStatus() == VerificationStatus.INDEPENDENTLY_VERIFIED).count();
        long contested = all.stream().filter(c -> c.verificationStatus() == VerificationStatus.CONTESTED_APPEAL_OPEN).count();
        long ai = all.stream().filter(ContributionRecord::aiAssisted).count();
        return new ContributionSummary(all.size(), pending, approved, correction, rejected, verified, contested, ai, all.size() - ai);
    }

    public ContributionRecord getById(String contributionId, boolean duplicateSuppressed) {
        return jdbc.sql("SELECT * FROM contributions WHERE contribution_id = :cid")
                .param("cid", contributionId)
                .query((rs, rowNum) -> mapRow(rs, duplicateSuppressed))
                .optional()
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND,
                        "Contribution record not found: " + contributionId));
    }

    public List<ContributionRecord> listAll() {
        return jdbc.sql("SELECT * FROM contributions ORDER BY recorded_at DESC")
                .query((rs, rowNum) -> mapRow(rs, false))
                .list();
    }

    private Optional<ContributionRecord> findByEventId(String eventId, boolean duplicateSuppressed) {
        return jdbc.sql("SELECT * FROM contributions WHERE event_id = :eventId")
                .param("eventId", eventId)
                .query((rs, rowNum) -> mapRow(rs, duplicateSuppressed))
                .optional();
    }

    private ContributionRecord mapRow(java.sql.ResultSet rs, boolean duplicateSuppressed) throws java.sql.SQLException {
        String id = rs.getString("contribution_id");
        List<ReviewRecord> reviews = jdbc.sql("""
                SELECT review_id, reviewer_actor_id, outcome, rationale, reviewed_at
                  FROM contribution_reviews WHERE contribution_id = :cid ORDER BY reviewed_at ASC, review_id ASC
                """)
                .param("cid", id)
                .query((r, n) -> new ReviewRecord(
                        r.getString("review_id"),
                        r.getString("reviewer_actor_id"),
                        r.getString("outcome"),
                        r.getString("rationale"),
                        r.getTimestamp("reviewed_at").toInstant()
                )).list();

        List<CorrectionRecord> corrections = jdbc.sql("""
                SELECT correction_id, requester_actor_id, correction_type, description, updated_human_ai_division, recorded_at
                  FROM contribution_corrections WHERE contribution_id = :cid ORDER BY recorded_at ASC, correction_id ASC
                """)
                .param("cid", id)
                .query((r, n) -> new CorrectionRecord(
                        r.getString("correction_id"),
                        r.getString("requester_actor_id"),
                        r.getString("correction_type"),
                        r.getString("description"),
                        r.getString("updated_human_ai_division"),
                        r.getTimestamp("recorded_at").toInstant()
                )).list();

        List<ApprovalRecord> approvals = jdbc.sql("""
                SELECT approval_id, approver_actor_id, approver_name, decision, rationale, decided_at
                  FROM contribution_approvals WHERE contribution_id = :cid ORDER BY decided_at ASC
                """)
                .param("cid", id)
                .query((r, n) -> new ApprovalRecord(
                        r.getString("approval_id"),
                        r.getString("approver_actor_id"),
                        r.getString("approver_name"),
                        r.getString("decision"),
                        r.getString("rationale"),
                        r.getTimestamp("decided_at").toInstant()
                )).list();

        String rawApprovalStatus = rs.getString("approval_status");
        ApprovalStatus approvalStatus = (rawApprovalStatus == null || rawApprovalStatus.isBlank())
                ? ApprovalStatus.PENDING_APPROVAL
                : ApprovalStatus.valueOf(rawApprovalStatus);

        return new ContributionRecord(
                id,
                rs.getString("event_id"),
                rs.getString("project_id"),
                rs.getString("task_id"),
                rs.getString("artifact_id"),
                rs.getString("revision_id"),
                rs.getString("uploader_actor_id"),
                rs.getString("uploader_actor_type"),
                rs.getString("title"),
                fromJson(rs.getString("contributors_json"), new TypeReference<List<ContributorSegment>>() {}),
                rs.getBoolean("ai_assisted"),
                fromJson(rs.getString("effort_json"), new TypeReference<EffortProfile>() {}),
                fromJson(rs.getString("contribution_json"), new TypeReference<ContributionProfile>() {}),
                fromJson(rs.getString("benefit_json"), new TypeReference<HumanBenefitProfile>() {}),
                VerificationStatus.valueOf(rs.getString("verification_status")),
                approvalStatus,
                true, // Visibility before scoring: numerical scoring disabled
                ContributionModels.MODE_DISCLOSURE,
                duplicateSuppressed,
                reviews,
                corrections,
                approvals,
                rs.getTimestamp("recorded_at").toInstant(),
                ledger.list(id)
        );
    }

    private String toJson(Object value) {
        try {
            return objectMapper.writeValueAsString(value);
        } catch (Exception ex) {
            throw new IllegalStateException("JSON serialization failed", ex);
        }
    }

    private <T> T fromJson(String json, TypeReference<T> ref) {
        try {
            return objectMapper.readValue(json, ref);
        } catch (Exception ex) {
            throw new IllegalStateException("JSON deserialization failed", ex);
        }
    }
}
