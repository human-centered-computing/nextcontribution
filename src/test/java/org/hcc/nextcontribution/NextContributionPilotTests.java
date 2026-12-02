package org.hcc.nextcontribution;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.MediaType;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.web.servlet.MockMvc;

@SpringBootTest
@AutoConfigureMockMvc
@ActiveProfiles("test")
class NextContributionPilotTests {

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private ObjectMapper objectMapper;

    @Test
    void nctA01FourRequiredScenariosDeduplicationIndependentReviewAndAppeal() throws Exception {
        // 1. Idea without commits (uploader != contributor, visibility before scoring)
        String ideaPayload = objectMapper.writeValueAsString(Map.ofEntries(
                Map.entry("eventId", "evt-idea-001"),
                Map.entry("projectId", "proj-harran-pilot"),
                Map.entry("uploaderActorId", "human-coordinator-1"),
                Map.entry("uploaderActorType", "HUMAN"),
                Map.entry("title", "Accessibility simplification idea for student feedback flow"),
                Map.entry("contributors", List.of(Map.of(
                        "actorId", "human-student-1",
                        "actorType", "HUMAN",
                        "role", "IDEATOR",
                        "workSegment", "Original accessibility workflow proposal (no Git commits)",
                        "humanAuthorshipDeclared", true
                ))),
                Map.entry("aiAssisted", false),
                Map.entry("effort", Map.of(
                        "declaredDurationNaturalUnit", "45 minutes (voluntarily declared)",
                        "workNature", "Qualitative domain analysis and UX ideation",
                        "difficultyAndObstacles", "Identifying screen-reader blockers",
                        "expertiseApplied", "Lived student workflow experience",
                        "responsibilityAssumed", "Shared initial proposal",
                        "humanAiWorkDivision", "100% human ideation"
                )),
                Map.entry("contribution", Map.of(
                        "contributionType", "IDEA_WITHOUT_COMMIT",
                        "problemSolvingContext", "Eliminates multi-step form barrier",
                        "qualityAndVerifiabilityContext", "Backed by reproducible walkthrough note",
                        "maintainabilityAndSharingContext", "Shared in NextRoadmap",
                        "groupedCommitRefs", List.of(),
                        "evidenceRefs", List.of("nextroadmap:note:a11y-idea-01")
                )),
                Map.entry("humanBenefit", Map.of(
                        "status", "EXPECTED",
                        "affectedPeople", "Students using assistive technologies",
                        "baseline", "Currently requires 6 form steps",
                        "expectedTarget", "Reduce to 2 clear steps",
                        "observedOutcome", "UNKNOWN (not yet observed)",
                        "potentialHarmsAndUncertainty", "Must be tested with actual affected users in NextResult"
                ))
        ));

        mockMvc.perform(post("/api/v1/contributions").contentType(MediaType.APPLICATION_JSON).content(ideaPayload))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.scoringDisabled").value(true))
                .andExpect(jsonPath("$.uploaderActorId").value("human-coordinator-1"))
                .andExpect(jsonPath("$.contributors[0].actorId").value("human-student-1"))
                .andExpect(jsonPath("$.contribution.contributionType").value("IDEA_WITHOUT_COMMIT"))
                .andExpect(jsonPath("$.duplicateSuppressed").value(false));

        // 2. Multi-commit contribution counted once via idempotent eventId replay
        String multiCommitPayload = objectMapper.writeValueAsString(Map.ofEntries(
                Map.entry("eventId", "evt-multicommit-001"),
                Map.entry("projectId", "proj-harran-pilot"),
                Map.entry("taskId", "task-mc-01"),
                Map.entry("revisionId", "rev-mc-final"),
                Map.entry("uploaderActorId", "human-dev-1"),
                Map.entry("uploaderActorType", "HUMAN"),
                Map.entry("title", "Multi-commit NextDeveloper routing integration"),
                Map.entry("contributors", List.of(Map.of(
                        "actorId", "human-dev-1",
                        "actorType", "HUMAN",
                        "role", "DEVELOPER",
                        "workSegment", "Implemented 4 commits grouped into one feature contribution",
                        "humanAuthorshipDeclared", true
                ))),
                Map.entry("aiAssisted", false),
                Map.entry("contribution", Map.of(
                        "contributionType", "CODE_MULTI_COMMIT",
                        "problemSolvingContext", "Unified routing policy",
                        "qualityAndVerifiabilityContext", "All automated tests pass",
                        "maintainabilityAndSharingContext", "Documented in NextConfig",
                        "groupedCommitRefs", List.of("sha-111", "sha-222", "sha-333", "sha-444"),
                        "evidenceRefs", List.of("pr:nextconfig#7")
                ))
        ));

        String firstResp = mockMvc.perform(post("/api/v1/contributions")
                        .contentType(MediaType.APPLICATION_JSON).content(multiCommitPayload))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.duplicateSuppressed").value(false))
                .andReturn().getResponse().getContentAsString();
        String firstId = objectMapper.readTree(firstResp).get("contributionId").asText();

        String replayResp = mockMvc.perform(post("/api/v1/contributions")
                        .contentType(MediaType.APPLICATION_JSON).content(multiCommitPayload))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.duplicateSuppressed").value(true))
                .andReturn().getResponse().getContentAsString();
        assertThat(objectMapper.readTree(replayResp).get("contributionId").asText()).isEqualTo(firstId);

        // 3. Review/test contribution
        String reviewContribPayload = objectMapper.writeValueAsString(Map.ofEntries(
                Map.entry("eventId", "evt-review-contrib-001"),
                Map.entry("projectId", "proj-harran-pilot"),
                Map.entry("uploaderActorId", "human-sec-reviewer-1"),
                Map.entry("uploaderActorType", "HUMAN"),
                Map.entry("title", "Independent security snapshot review and regression testing"),
                Map.entry("contributors", List.of(Map.of(
                        "actorId", "human-sec-reviewer-1",
                        "actorType", "HUMAN",
                        "role", "SECURITY_SPECIALIST",
                        "workSegment", "Executed repository_guard.py and reviewed auth gates",
                        "humanAuthorshipDeclared", true
                ))),
                Map.entry("aiAssisted", false),
                Map.entry("contribution", Map.of(
                        "contributionType", "REVIEW_OR_TEST",
                        "problemSolvingContext", "Caught port collision before rollout",
                        "qualityAndVerifiabilityContext", "Reproducible command log",
                        "maintainabilityAndSharingContext", "Recorded in NextRoadmap",
                        "groupedCommitRefs", List.of(),
                        "evidenceRefs", List.of("guard:0-findings")
                ))
        ));
        mockMvc.perform(post("/api/v1/contributions").contentType(MediaType.APPLICATION_JSON).content(reviewContribPayload))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.contribution.contributionType").value("REVIEW_OR_TEST"));

        // 4. Human-AI shared contribution + independent review (rejecting self & AI) + correction/appeal
        String envelopePayload = objectMapper.writeValueAsString(Map.ofEntries(
                Map.entry("evidenceId", "ev-nd-001"),
                Map.entry("eventId", "evt-hybrid-001"),
                Map.entry("taskId", "task-hybrid-01"),
                Map.entry("projectId", "proj-harran-pilot"),
                Map.entry("artifactId", "art-01"),
                Map.entry("revisionId", "rev-hybrid-01"),
                Map.entry("uploaderActorId", "human-dev-1"),
                Map.entry("uploaderActorType", "HUMAN"),
                Map.entry("aiAssisted", true),
                Map.entry("classification", "INTERNAL"),
                Map.entry("securityPolicyRevision", "policy-2026-12-01"),
                Map.entry("contributorSegments", List.of(
                        Map.of("actorId", "human-dev-1", "actorType", "HUMAN", "role", "DEVELOPER",
                                "workSegment", "Architecture and verification", "humanAuthorshipDeclared", true),
                        Map.of("actorId", "ai-worker-codex-sim", "actorType", "AI_WORKLOAD", "role", "DEVELOPER",
                                "workSegment", "Test scaffolding", "humanAuthorshipDeclared", false,
                                "aiProvider", "mock-codex", "aiModelVersion", "mock-codex-sim-1.0")
                ))
        ));
        String envResp = mockMvc.perform(post("/api/v1/contributions/envelopes")
                        .contentType(MediaType.APPLICATION_JSON).content(envelopePayload))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.duplicateSuppressed").value(false))
                .andReturn().getResponse().getContentAsString();
        JsonNode envNode = objectMapper.readTree(envResp);
        String hybridId = envNode.get("receiptId").asText();

        // Self-review must be rejected (403)
        mockMvc.perform(post("/api/v1/contributions/" + hybridId + "/reviews")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(Map.of(
                                "reviewerActorId", "human-dev-1",
                                "reviewerActorType", "HUMAN",
                                "outcome", "VERIFIED",
                                "rationale", "Self approval attempt"))))
                .andExpect(status().isForbidden());

        // AI review must be rejected (403)
        mockMvc.perform(post("/api/v1/contributions/" + hybridId + "/reviews")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(Map.of(
                                "reviewerActorId", "ai-auditor-sim",
                                "reviewerActorType", "AI_WORKLOAD",
                                "outcome", "VERIFIED",
                                "rationale", "AI verification attempt"))))
                .andExpect(status().isForbidden());

        // Independent human review succeeds
        mockMvc.perform(post("/api/v1/contributions/" + hybridId + "/reviews")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(Map.of(
                                "reviewerActorId", "human-auditor-1",
                                "reviewerActorType", "HUMAN",
                                "outcome", "VERIFIED",
                                "rationale", "Verified human/AI work division against exact commit evidence."))))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.verificationStatus").value("INDEPENDENTLY_VERIFIED"))
                .andExpect(jsonPath("$.reviews.length()").value(1));

        // Contributor correction / appeal preserves history
        mockMvc.perform(post("/api/v1/contributions/" + hybridId + "/corrections")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(Map.of(
                                "requesterActorId", "human-dev-1",
                                "correctionType", "APPEAL",
                                "description", "Clarify that human author also wrote all security boundary tests.",
                                "updatedHumanAiDivision", "Human wrote architecture + security tests; AI drafted boilerplate only."))))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.verificationStatus").value("CONTESTED_APPEAL_OPEN"))
                .andExpect(jsonPath("$.corrections.length()").value(1));

        // Human approval workflow: AI and self-approval must be rejected (403); independent human approval succeeds
        mockMvc.perform(post("/api/v1/contributions/" + hybridId + "/approvals")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(Map.of(
                                "approverActorId", "ai-approver-sim",
                                "approverActorType", "AI_WORKLOAD",
                                "decision", "APPROVE",
                                "rationale", "AI cannot approve"))))
                .andExpect(status().isForbidden());

        mockMvc.perform(post("/api/v1/contributions/" + hybridId + "/approvals")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(Map.of(
                                "approverActorId", "human-dev-1",
                                "approverActorType", "HUMAN",
                                "decision", "APPROVE",
                                "rationale", "Self approval attempt"))))
                .andExpect(status().isForbidden());

        mockMvc.perform(post("/api/v1/contributions/" + hybridId + "/approvals")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(Map.of(
                                "approverActorId", "human-approver-1",
                                "approverActorType", "HUMAN",
                                "approverName", "Institution Approver",
                                "decision", "APPROVE",
                                "rationale", "Verified human/AI work division and independent audit trail."))))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.approvalStatus").value("HUMAN_APPROVED"))
                .andExpect(jsonPath("$.approvals.length()").value(1))
                .andExpect(jsonPath("$.approvals[0].decision").value("APPROVE"));

        // Verify list has exactly 4 deduplicated records and summary reports counts accurately
        mockMvc.perform(get("/api/v1/contributions"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.length()").value(4));

        mockMvc.perform(get("/api/v1/contributions/summary"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.total").value(4))
                .andExpect(jsonPath("$.humanApproved").value(1))
                .andExpect(jsonPath("$.pendingApproval").value(3));
    }
}
