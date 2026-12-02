package org.hcc.nextcontribution.model;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotEmpty;
import java.time.Instant;
import java.util.List;

/**
 * NCT-A01 Visibility-Before-Scoring attribution contracts.
 * Explicitly separates effort (input), contribution (output), and human benefit (outcome),
 * distinguishes uploader from contributor(s) and AI assistance, and prohibits numerical person scores.
 */
public final class ContributionModels {

    public static final String CONTRACT_VERSION = "nct-v1-pilot";
    public static final String MODE_DISCLOSURE = "OFF_CHAIN_POSTGRES_REGISTRY_VISIBILITY_BEFORE_SCORING_NO_NUMERICAL_SCORES";

    private ContributionModels() {
    }

    public enum ContributionType {
        IDEA_WITHOUT_COMMIT,
        CODE_MULTI_COMMIT,
        REVIEW_OR_TEST,
        HUMAN_AI_COLLABORATION,
        RESEARCH_OR_DESIGN,
        DOCUMENTATION
    }

    public enum VerificationStatus {
        DECLARED_UNVERIFIED,
        INDEPENDENTLY_VERIFIED,
        CORRECTION_REQUESTED,
        CONTESTED_APPEAL_OPEN
    }

    public enum ApprovalStatus {
        PENDING_APPROVAL,
        HUMAN_APPROVED,
        CORRECTION_REQUESTED,
        REJECTED
    }

    public enum BenefitStatus {
        EXPECTED,
        OBSERVED,
        INDEPENDENTLY_VERIFIED,
        UNKNOWN,
        NOT_APPLICABLE
    }

    public record ContributorSegment(
            @NotBlank String actorId,
            @NotBlank @jakarta.validation.constraints.Pattern(regexp="HUMAN|AI|AI_WORKLOAD|SERVICE|SYSTEM") String actorType,
            @NotBlank String role,
            @NotBlank String workSegment,
            boolean humanAuthorshipDeclared,
            String aiProvider,
            String aiModelVersion
    ) {
    }

    public record EffortProfile(
            String declaredDurationNaturalUnit,
            String workNature,
            String difficultyAndObstacles,
            String expertiseApplied,
            String responsibilityAssumed,
            String humanAiWorkDivision
    ) {
    }

    public record ContributionProfile(
            ContributionType contributionType,
            String problemSolvingContext,
            String qualityAndVerifiabilityContext,
            String maintainabilityAndSharingContext,
            List<String> groupedCommitRefs,
            List<String> evidenceRefs
    ) {
        public ContributionProfile {
            groupedCommitRefs = groupedCommitRefs == null ? List.of() : List.copyOf(groupedCommitRefs);
            evidenceRefs = evidenceRefs == null ? List.of() : List.copyOf(evidenceRefs);
        }
    }

    public record HumanBenefitProfile(
            BenefitStatus status,
            String affectedPeople,
            String baseline,
            String expectedTarget,
            String observedOutcome,
            String potentialHarmsAndUncertainty
    ) {
    }

    public record CreateContributionRequest(
            @NotBlank String eventId,
            @NotBlank String projectId,
            String taskId,
            String artifactId,
            String revisionId,
            @NotBlank String uploaderActorId,
            @NotBlank String uploaderActorType,
            @NotBlank String title,
            @NotEmpty @jakarta.validation.Valid List<ContributorSegment> contributors,
            boolean aiAssisted,
            EffortProfile effort,
            ContributionProfile contribution,
            HumanBenefitProfile humanBenefit
    ) {
    }

    public record ReviewRequest(
            @NotBlank String reviewerActorId,
            @NotBlank String reviewerActorType,
            @NotBlank String outcome,
            @NotBlank String rationale
    ) {
    }

    public record CorrectionRequest(
            @NotBlank String requesterActorId,
            @NotBlank String correctionType,
            @NotBlank String description,
            String updatedHumanAiDivision
    ) {
    }

    public record ApprovalRequest(
            String approverActorId,
            String approverActorType,
            String approverName,
            @NotBlank String decision,
            @NotBlank String rationale
    ) {
    }

    public record ApprovalRecord(
            String approvalId,
            String approverActorId,
            String approverName,
            String decision,
            String rationale,
            Instant decidedAt
    ) {
    }

    public record ContributionSummary(
            long total,
            long pendingApproval,
            long humanApproved,
            long correctionRequested,
            long rejected,
            long independentlyVerified,
            long contestedAppeal,
            long aiAssisted,
            long humanOnly
    ) {
    }

    public record ReviewRecord(
            String reviewId,
            String reviewerActorId,
            String outcome,
            String rationale,
            Instant reviewedAt
    ) {
    }

    public record CorrectionRecord(
            String correctionId,
            String requesterActorId,
            String correctionType,
            String description,
            String updatedHumanAiDivision,
            Instant recordedAt
    ) {
    }

    public record ContributionRecord(
            String contributionId,
            String eventId,
            String projectId,
            String taskId,
            String artifactId,
            String revisionId,
            String uploaderActorId,
            String uploaderActorType,
            String title,
            List<ContributorSegment> contributors,
            boolean aiAssisted,
            EffortProfile effort,
            ContributionProfile contribution,
            HumanBenefitProfile humanBenefit,
            VerificationStatus verificationStatus,
            ApprovalStatus approvalStatus,
            boolean scoringDisabled,
            String modeDisclosure,
            boolean duplicateSuppressed,
            List<ReviewRecord> reviews,
            List<CorrectionRecord> corrections,
            List<ApprovalRecord> approvals,
            Instant recordedAt,
            List<org.hcc.nextcontribution.ledger.LedgerOutbox.AnchorView> ledgerAnchors
    ) {
    }

    public record NextDeveloperEnvelopeRequest(
            @NotBlank String evidenceId,
            @NotBlank String eventId,
            @NotBlank String taskId,
            @NotBlank String projectId,
            String artifactId,
            String revisionId,
            @NotBlank String uploaderActorId,
            @NotBlank String uploaderActorType,
            @NotEmpty @jakarta.validation.Valid List<ContributorSegment> contributorSegments,
            boolean aiAssisted,
            String classification,
            String securityPolicyRevision
    ) {
    }

    public record EnvelopeReceipt(
            String receiptId,
            String evidenceId,
            String eventId,
            String status,
            String modeDisclosure,
            boolean duplicateSuppressed,
            Instant recordedAt
    ) {
    }
}
