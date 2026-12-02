package org.hcc.nextcontribution;

import com.fasterxml.jackson.databind.*;
import com.fasterxml.jackson.datatype.jsr310.JavaTimeModule;
import com.sun.net.httpserver.HttpServer;
import java.net.InetSocketAddress;
import java.nio.file.*;
import java.nio.charset.StandardCharsets;
import java.security.*;
import java.util.*;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.atomic.*;
import org.hcc.nextcontribution.ledger.*;
import org.hcc.nextcontribution.model.ContributionModels.*;
import org.hcc.nextcontribution.service.ContributionRegistryService;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.test.context.*;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.support.TransactionTemplate;
import static org.assertj.core.api.Assertions.*;

@SpringBootTest
@ActiveProfiles("test")
class LedgerAnchoringTests {
    private static final ObjectMapper JSON=new ObjectMapper().registerModule(new JavaTimeModule());
    private static final String TOKEN="synthetic-node-token-32-characters-long";
    private static final Path DIR;
    private static final HttpServer NODE;
    private static final KeyPair KEY;
    private static final AtomicBoolean AVAILABLE=new AtomicBoolean(true), FORGE=new AtomicBoolean(false);
    private static final AtomicLong IDS=new AtomicLong(10);
    private static final Map<String,JsonNode> RECEIPTS=new ConcurrentHashMap<>();
    static {
        try {
            DIR=Files.createTempDirectory("nct-ledger-test-");KEY=KeyPairGenerator.getInstance("Ed25519").generateKeyPair();
            Files.write(DIR.resolve("key.pk8"),KEY.getPrivate().getEncoded());
            Files.writeString(DIR.resolve("binding.json"),JSON.writeValueAsString(new LedgerClient.Binding("test-chain",7,HexFormat.of().formatHex(Arrays.copyOfRange(KEY.getPublic().getEncoded(),12,44)))));
            Files.writeString(DIR.resolve("token"),TOKEN);
            NODE=HttpServer.create(new InetSocketAddress("127.0.0.1",0),0);
            NODE.createContext("/api/v1/submissions",exchange->{
                try {
                    if (!AVAILABLE.get()) {exchange.sendResponseHeaders(503,-1);return;}
                    if (!exchange.getRequestHeaders().getFirst("Authorization").equals("Bearer "+TOKEN)){exchange.sendResponseHeaders(401,-1);return;}
                    byte[] raw=exchange.getRequestBody().readAllBytes();String wire=new String(raw,StandardCharsets.UTF_8);
                    var tx=JSON.readValue(wire,LedgerWire.Transaction.class);
                    Signature verifier=Signature.getInstance("Ed25519");verifier.initVerify(KEY.getPublic());verifier.update(LedgerWire.domain("nextledger.tx.v1",JSON.writeValueAsBytes(tx.payload())));
                    if(!verifier.verify(HexFormat.of().parseHex(tx.signature())))throw new IllegalArgumentException("bad source signature");
                    JsonNode receipt=RECEIPTS.get(tx.payload().eventId());boolean pending=receipt==null;
                    if(pending){var r=JSON.createObjectNode();r.put("version",1);r.put("chain_id","test-chain");r.put("application_id",7);r.put("event_id",tx.payload().eventId());r.put("kind",tx.payload().kind());r.put("commitment",tx.payload().commitment());r.put("previous_tx_id",tx.payload().previousTxId());r.put("payload_hash",LedgerWire.payloadHash(JSON,tx.payload()));r.put("transaction_id",IDS.incrementAndGet());r.put("height",100);RECEIPTS.put(tx.payload().eventId(),r);receipt=r;}
                    var result=JSON.createObjectNode();result.put("id",LedgerWire.digest(raw));result.put("event_id",tx.payload().eventId());result.put("status",pending?"PENDING":"COMMITTED");
                    if(!pending){var returned=receipt.deepCopy();if(FORGE.get())((com.fasterxml.jackson.databind.node.ObjectNode)returned).put("commitment","wrong");result.set("receipt",returned);}
                    byte[] out=JSON.writeValueAsBytes(result);exchange.sendResponseHeaders(pending?202:200,out.length);exchange.getResponseBody().write(out);
                } catch(Exception ex){exchange.sendResponseHeaders(500,-1);}finally{exchange.close();}
            });NODE.start();
            Files.writeString(DIR.resolve("nodes.json"),JSON.writeValueAsString(List.of(new LedgerClient.Node("http://127.0.0.1:1",DIR.resolve("token").toString()),new LedgerClient.Node("http://127.0.0.1:"+NODE.getAddress().getPort(),DIR.resolve("token").toString()))));
        } catch(Exception ex){throw new ExceptionInInitializerError(ex);}
    }
    @DynamicPropertySource static void properties(DynamicPropertyRegistry r){
        r.add("spring.datasource.url",()->"jdbc:h2:mem:nct_ledger_integration;MODE=PostgreSQL;DB_CLOSE_DELAY=-1");
        r.add("nextcontribution.ledger.enabled",()->true);r.add("nextcontribution.ledger.worker-enabled",()->false);
        r.add("nextcontribution.ledger.binding-file",()->DIR.resolve("binding.json").toString());
        r.add("nextcontribution.ledger.nodes-file",()->DIR.resolve("nodes.json").toString());
        r.add("nextcontribution.ledger.signing-key-file",()->DIR.resolve("key.pk8").toString());
    }
    @Autowired ContributionRegistryService registry;
    @Autowired LedgerWorker worker;
    @Autowired LedgerOutbox outbox;
    @Autowired JdbcClient jdbc;
    @Autowired PlatformTransactionManager manager;
    private CreateContributionRequest request(String event){return new CreateContributionRequest(event,"synthetic-project",null,null,"source-r1","synthetic-uploader","HUMAN","Private synthetic contribution",List.of(new ContributorSegment("synthetic-person","HUMAN","DEVELOPER","Design",false,null,null)),false,null,null,null);}
    private ContributionRecord create(){return registry.recordContribution(request(UUID.randomUUID().toString()));}
    private void finalizePending(){for(int i=0;i<6;i++)worker.runOnce();}
    @Test void atomicOutboxSignsOnlyCommitmentAndDeduplicatesReplay() throws Exception {
        var req=request(UUID.randomUUID().toString());var record=registry.recordContribution(req);
        assertThat(record.ledgerAnchors()).hasSize(1);assertThat(record.ledgerAnchors().getFirst().status()).isEqualTo("PENDING");
        finalizePending();var anchor=outbox.list(record.contributionId()).getFirst();assertThat(anchor.status()).isEqualTo("COMMITTED");assertThat(anchor.proofVerified()).isFalse();
        String wire=jdbc.sql("SELECT transaction_json FROM ledger_outbox WHERE anchor_id=:id").param("id",anchor.anchorId()).query(String.class).single();
        assertThat(wire).doesNotContain("synthetic-person","Private synthetic contribution","source-r1","nonce","private_key");
        var replay=registry.recordContribution(req);assertThat(replay.duplicateSuppressed()).isTrue();assertThat(outbox.list(record.contributionId())).hasSize(1);
        assertThat(outbox.integrity(record.contributionId(),registry.getById(record.contributionId(),false)).get("integrityAnchored")).isEqualTo(true);
    }
    @Test void unavailableNodeRetainsStablePendingThenRecovers() {
        AVAILABLE.set(false);
        ContributionRecord record;
        try {record=create();worker.runOnce();var a=outbox.list(record.contributionId()).getFirst();assertThat(a.status()).isEqualTo("PENDING");assertThat(a.transactionId()).isNull();}
        finally {AVAILABLE.set(true);}
        finalizePending();assertThat(outbox.list(record.contributionId()).getFirst().status()).isEqualTo("COMMITTED");
    }
    @Test void correctionWaitsForPredecessorAndCreatesLinkedRevision() throws Exception {
        var record=create();registry.recordCorrectionOrAppeal(record.contributionId(),new CorrectionRequest("synthetic-person","APPEAL","Clarify work division","Human design, AI draft"));
        assertThat(outbox.list(record.contributionId())).hasSize(2);finalizePending();var anchors=outbox.list(record.contributionId());assertThat(anchors).allMatch(a->a.status().equals("COMMITTED"));
        JsonNode child=JSON.readTree(anchors.get(1).receiptJson());assertThat(child.path("kind").asText()).isEqualTo("revise");assertThat(child.path("previous_tx_id").asLong()).isEqualTo(anchors.getFirst().transactionId());
        assertThat(child.path("transaction_id").asLong()).isGreaterThan(anchors.getFirst().transactionId());
    }
    @Test void sourceRollbackDoesNotPublishAndSourceTamperingIsDetected() {
        String event=UUID.randomUUID().toString();
        assertThatThrownBy(()->new TransactionTemplate(manager).executeWithoutResult(s->{registry.recordContribution(request(event));throw new IllegalStateException("rollback");})).isInstanceOf(IllegalStateException.class);
        assertThat(jdbc.sql("SELECT COUNT(*) FROM contributions WHERE event_id=:event").param("event",event).query(Integer.class).single()).isZero();
        var record=create();finalizePending();jdbc.sql("UPDATE contributions SET title='tampered source' WHERE contribution_id=:id").param("id",record.contributionId()).update();
        assertThat(outbox.integrity(record.contributionId(),registry.getById(record.contributionId(),false)).get("currentSnapshotMatches")).isEqualTo(false);
    }
    @Test void forgedCommittedReceiptIsNotCredited() {
        var record=create();worker.runOnce();FORGE.set(true);
        try {worker.runOnce();assertThat(outbox.list(record.contributionId()).getFirst().status()).isEqualTo("REJECTED");assertThat(outbox.list(record.contributionId()).getFirst().transactionId()).isNull();}
        finally {FORGE.set(false);}
    }
}
