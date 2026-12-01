package org.hcc.nextcontribution.api;

import jakarta.validation.Valid;
import java.util.List;
import java.util.Map;
import org.hcc.nextcontribution.model.ContributionModels;
import org.hcc.nextcontribution.model.ContributionModels.ContributionRecord;
import org.hcc.nextcontribution.model.ContributionModels.CorrectionRequest;
import org.hcc.nextcontribution.model.ContributionModels.CreateContributionRequest;
import org.hcc.nextcontribution.model.ContributionModels.EnvelopeReceipt;
import org.hcc.nextcontribution.model.ContributionModels.NextDeveloperEnvelopeRequest;
import org.hcc.nextcontribution.model.ContributionModels.ReviewRequest;
import org.hcc.nextcontribution.service.ContributionRegistryService;
import org.springframework.http.HttpStatus;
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
                "productionDeploymentAuthorized", false
        );
    }

    @PostMapping("/contributions")
    @ResponseStatus(HttpStatus.CREATED)
    public ContributionRecord create(@Valid @RequestBody CreateContributionRequest request) {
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
            @Valid @RequestBody ReviewRequest request
    ) {
        return registry.submitIndependentReview(contributionId, request);
    }

    @PostMapping("/contributions/{contributionId}/corrections")
    public ContributionRecord correctOrAppeal(
            @PathVariable String contributionId,
            @Valid @RequestBody CorrectionRequest request
    ) {
        return registry.recordCorrectionOrAppeal(contributionId, request);
    }
}
