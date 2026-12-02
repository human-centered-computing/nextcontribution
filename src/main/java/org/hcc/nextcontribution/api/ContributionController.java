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
    private final org.hcc.nextcontribution.security.AccessPolicy access;
    private final org.hcc.nextcontribution.ledger.LedgerProperties properties;
    private final org.hcc.nextcontribution.ledger.LedgerOutbox ledger;

    public ContributionController(ContributionRegistryService registry, org.hcc.nextcontribution.ledger.LedgerProperties properties, org.hcc.nextcontribution.ledger.LedgerOutbox ledger, org.hcc.nextcontribution.security.AccessPolicy access) {
        this.access=access;
        this.registry = registry;
        this.properties=properties;this.ledger=ledger;
    }

    @GetMapping("/status")
    public Map<String, Object> status() {
        return Map.of(
                "module", "nextcontribution",
                "status", "AVAILABLE_LOCAL_PILOT",
                "contractVersion", ContributionModels.CONTRACT_VERSION,
                "modeDisclosure", ContributionModels.MODE_DISCLOSURE,
                "scoringDisabled", true,
                "blockchainEnabled", properties.enabled(),
                "ledgerProofVerified", false,
                "ledgerMode", properties.enabled()?"NEXTLEDGER_LOCAL_SYNTHETIC_ANCHORING":"DISABLED",
                "productionDeploymentAuthorized", false
        );
    }

    @GetMapping("/session")
    public Map<String,Object> session() {
        if(!access.enabled())return Map.of("authenticated",false,"mode","LOCAL_DECLARED_IDENTITY","roles",List.of());
        try {var jwt=access.jwt();return Map.of("authenticated",true,"actorId",jwt.getSubject(),"roles",access.roles(),"mode","NEXTID_VERIFIED");}
        catch(org.springframework.web.server.ResponseStatusException e){return Map.of("authenticated",false,"mode","NEXTID_REQUIRED","roles",List.of());}
    }

    @GetMapping("/ui-config")
    public Map<String,Object> uiConfig() {
        return Map.of("oidcEnabled",access.enabled(),"issuer",publicIssuer,"clientId","nextcontribution-web");
    }
    @org.springframework.beans.factory.annotation.Value("${nextcontribution.security.issuer-uri:}")
    private String publicIssuer;

    @PostMapping("/contributions")
    @ResponseStatus(HttpStatus.CREATED)
    public ContributionRecord create(@Valid @RequestBody CreateContributionRequest request) {
        access.require("create");access.identity(request.uploaderActorId(),request.uploaderActorType());
        return registry.recordContribution(request);
    }

    @PostMapping("/contributions/envelopes")
    public EnvelopeReceipt ingestEnvelope(@Valid @RequestBody NextDeveloperEnvelopeRequest envelope) {
        access.envelope();
        return registry.recordNextDeveloperEnvelope(envelope);
    }

    @GetMapping("/contributions")
    public List<ContributionRecord> list() {
        access.require("view");
        return registry.listAll();
    }

    @GetMapping("/contributions/{contributionId}")
    public ContributionRecord get(@PathVariable String contributionId) {
        access.require("view");
        return registry.getById(contributionId, false);
    }

    @GetMapping("/contributions/{contributionId}/ledger")
    public Map<String,Object> ledgerStatus(@PathVariable String contributionId) {
        access.require("view");
        var record=registry.getById(contributionId,false);
        return Map.of("anchors",ledger.list(contributionId),"integrity",ledger.integrity(contributionId,record));
    }

    @PostMapping("/contributions/{contributionId}/reviews")
    public ContributionRecord review(
            @PathVariable String contributionId,
            @Valid @RequestBody ReviewRequest request
    ) {
        access.require("review");access.identity(request.reviewerActorId(),request.reviewerActorType());
        return registry.submitIndependentReview(contributionId, request);
    }

    @PostMapping("/contributions/{contributionId}/corrections")
    public ContributionRecord correctOrAppeal(
            @PathVariable String contributionId,
            @Valid @RequestBody CorrectionRequest request
    ) {
        access.require("update");access.identity(request.requesterActorId(),"HUMAN");
        access.owner(registry.getById(contributionId,false));
        return registry.recordCorrectionOrAppeal(contributionId, request);
    }
}
