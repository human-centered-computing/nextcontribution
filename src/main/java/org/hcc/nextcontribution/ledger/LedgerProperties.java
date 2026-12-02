package org.hcc.nextcontribution.ledger;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;

@Component
public record LedgerProperties(
        @Value("${nextcontribution.ledger.enabled:false}") boolean enabled,
        @Value("${nextcontribution.ledger.binding-file:/run/nextledger/binding.json}") String bindingFile,
        @Value("${nextcontribution.ledger.nodes-file:/run/nextledger/nodes.json}") String nodesFile,
        @Value("${nextcontribution.ledger.signing-key-file:/run/nextledger/source.pk8}") String signingKeyFile) { }
