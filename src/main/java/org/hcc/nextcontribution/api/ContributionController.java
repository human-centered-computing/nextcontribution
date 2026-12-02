package org.hcc.nextcontribution.api;

import jakarta.validation.Valid;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import org.hcc.nextcontribution.model.ContributionModels;
import org.hcc.nextcontribution.model.ContributionModels.ApprovalRequest;
import org.hcc.nextcontribution.model.ContributionModels.ContributionRecord;
import org.hcc.nextcontribution.model.ContributionModels.ContributionSummary;
import org.hcc.nextcontribution.model.ContributionModels.CorrectionRequest;
import org.hcc.nextcontribution.model.ContributionModels.CreateContributionRequest;
import org.hcc.nextcontribution.model.ContributionModels.EnvelopeReceipt;
import org.hcc.nextcontribution.model.ContributionModels.NextDeveloperEnvelopeRequest;
import org.hcc.nextcontribution.model.ContributionModels.ReviewRequest;
import org.hcc.nextcontribution.service.ContributionRegistryService;
import org.springframework.http.HttpStatus;
import org.springframework.security.core.Authentication;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/v1")
public class ContributionController {

    private final ContributionRegistryService registry;

    public ContributionController(ContributionRegistryService registry) {
        this.registry = registry;
    }

    @GetMapping("/status")
    public Map<String, Object> status() {
        return Map.of(
                "module", "nextcontribution",
                "status", "AVAILABLE_LOCAL_PILOT",
                "contractVersion", ContributionModels.CONTRACT_VERSION,
                "modeDisclosure", ContributionModels.MODE_DISCLOSURE,
                "scoringDisabled", true,
                "blockchainEnabled", false,
                "approvalWorkflowEnabled", true,
                "productionDeploymentAuthorized", false
        );
    }

    @GetMapping("/me")
    public Map<String, Object> me(Authentication authentication) {
        Jwt jwt = extractJwt(authentication);
        if (jwt == null) {
            return Map.of(
                    "authenticated", false,
                    "actorId", "local-pilot-operator",
                    "displayName", "Local Pilot Operator",
                    "actorType", "HUMAN"
            );
        }
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("authenticated", true);
        out.put("actorId", actorIdFromJwt(jwt));
        out.put("displayName", displayNameFromJwt(jwt));
        out.put("email", jwt.getClaimAsString("email"));
        out.put("actorType", "HUMAN");
        return out;
    }

    @GetMapping("/contributions/summary")
    public ContributionSummary summary() {
        return registry.summarize();
    }

    @PostMapping("/contributions")
    @ResponseStatus(HttpStatus.CREATED)
    public ContributionRecord create(
            @Valid @RequestBody CreateContributionRequest request,
            Authentication authentication
    ) {
        Jwt jwt = extractJwt(authentication);
        if (jwt != null) {
            // Bind uploader identity to the verified Keycloak human when OIDC JWT is present
            String uploaderId = actorIdFromJwt(jwt);
            request = new CreateContributionRequest(
                    request.eventId(),
                    request.projectId(),
                    request.taskId(),
                    request.artifactId(),
                    request.revisionId(),
                    uploaderId,
                    "HUMAN",
                    request.title(),
                    request.contributors(),
                    request.aiAssisted(),
                    request.effort(),
                    request.contribution(),
                    request.humanBenefit()
            );
        }
        return registry.recordContribution(request);
    }

    @PostMapping("/contributions/envelopes")
    public EnvelopeReceipt ingestEnvelope(@Valid @RequestBody NextDeveloperEnvelopeRequest envelope) {
        return registry.recordNextDeveloperEnvelope(envelope);
    }

    @GetMapping("/contributions")
    public List<ContributionRecord> list() {
        return registry.listAll();
    }

    @GetMapping("/contributions/{contributionId}")
    public ContributionRecord get(@PathVariable String contributionId) {
        return registry.getById(contributionId, false);
    }

    @PostMapping("/contributions/{contributionId}/reviews")
    public ContributionRecord review(
            @PathVariable String contributionId,
            @Valid @RequestBody ReviewRequest request,
            Authentication authentication
    ) {
        Jwt jwt = extractJwt(authentication);
        if (jwt != null) {
            request = new ReviewRequest(
                    actorIdFromJwt(jwt),
                    "HUMAN",
                    request.outcome(),
                    request.rationale()
            );
        }
        return registry.submitIndependentReview(contributionId, request);
    }

    @PostMapping("/contributions/{contributionId}/corrections")
    public ContributionRecord correctOrAppeal(
            @PathVariable String contributionId,
            @Valid @RequestBody CorrectionRequest request,
            Authentication authentication
    ) {
        Jwt jwt = extractJwt(authentication);
        if (jwt != null) {
            request = new CorrectionRequest(
                    actorIdFromJwt(jwt),
                    request.correctionType(),
                    request.description(),
                    request.updatedHumanAiDivision()
            );
        }
        return registry.recordCorrectionOrAppeal(contributionId, request);
    }

    @PostMapping("/contributions/{contributionId}/approvals")
    public ContributionRecord approveOrReject(
            @PathVariable String contributionId,
            @Valid @RequestBody ApprovalRequest request,
            Authentication authentication
    ) {
        Jwt jwt = extractJwt(authentication);
        if (jwt != null) {
            request = new ApprovalRequest(
                    actorIdFromJwt(jwt),
                    "HUMAN",
                    displayNameFromJwt(jwt),
                    request.decision(),
                    request.rationale()
            );
        }
        return registry.submitHumanApproval(contributionId, request);
    }

    private Jwt extractJwt(Authentication authentication) {
        if (authentication != null && authentication.getPrincipal() instanceof Jwt jwt) {
            return jwt;
        }
        return null;
    }

    private String actorIdFromJwt(Jwt jwt) {
        String preferred = jwt.getClaimAsString("preferred_username");
        return (preferred != null && !preferred.isBlank()) ? preferred : jwt.getSubject();
    }

    private String displayNameFromJwt(Jwt jwt) {
        String name = jwt.getClaimAsString("name");
        return (name != null && !name.isBlank()) ? name : actorIdFromJwt(jwt);
    }
}
