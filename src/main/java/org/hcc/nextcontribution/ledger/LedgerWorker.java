package org.hcc.nextcontribution.ledger;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.sql.Timestamp;
import java.time.Clock;
import java.util.List;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.support.TransactionTemplate;

@Component
public class LedgerWorker {
    private final LedgerProperties properties;
    private final LedgerClient client;
    private final ObjectMapper mapper;
    private final JdbcClient jdbc;
    private final Clock clock;
    private final TransactionTemplate transaction;
    private final boolean schedulingEnabled;
    public LedgerWorker(LedgerProperties properties,LedgerClient client,ObjectMapper mapper,JdbcClient jdbc,
                        Clock clock,PlatformTransactionManager manager,
                        @Value("${nextcontribution.ledger.worker-enabled:true}") boolean schedulingEnabled) {
        this.properties=properties;this.client=client;this.mapper=mapper;this.jdbc=jdbc;this.clock=clock;
        this.transaction=new TransactionTemplate(manager);this.schedulingEnabled=schedulingEnabled;
    }
    @Scheduled(fixedDelayString="${nextcontribution.ledger.poll-ms:3000}")
    public void scheduled() {if(schedulingEnabled) runOnce();}
    public void runOnce() {
        if (!properties.enabled()) return;
        List<String> ids=jdbc.sql("SELECT a.anchor_id FROM ledger_outbox a WHERE a.status IN ('PENDING','SUBMITTED') AND (a.previous_anchor_id IS NULL OR EXISTS (SELECT 1 FROM ledger_outbox p WHERE p.anchor_id=a.previous_anchor_id AND p.status='COMMITTED')) ORDER BY a.created_at,a.snapshot_number LIMIT 10").query(String.class).list();
        for (String id:ids) transaction.executeWithoutResult(status->process(id));
    }
    private void process(String id) {
        var rows=jdbc.sql("SELECT * FROM ledger_outbox WHERE anchor_id=:id FOR UPDATE SKIP LOCKED").param("id",id)
                .query((r,n)->new Pending(r.getString("event_id"),r.getString("commitment"),r.getString("previous_anchor_id"),r.getString("transaction_json"),r.getString("status"))).list();
        if (rows.isEmpty() || !List.of("PENDING","SUBMITTED").contains(rows.getFirst().status())) return;
        Pending row=rows.getFirst();long previous=0;
        if (row.previous()!=null) {
            var predecessor=jdbc.sql("SELECT transaction_id FROM ledger_outbox WHERE anchor_id=:id AND status='COMMITTED'")
                    .param("id",row.previous()).query(Long.class).optional();
            if (predecessor.isEmpty()) return;
            previous=predecessor.get();
        }
        try {
            String wire=row.wire()==null?client.sign(row.event(),row.commitment(),previous):row.wire();
            String submission=LedgerWire.digest(wire.getBytes(java.nio.charset.StandardCharsets.UTF_8));
            JsonNode reply=client.submit(wire);String state="SUBMITTED",receipt=null,error=null;Long txId=null;
            if (reply==null) {state=row.status();error="Ledger endpoints unavailable or credentials rejected; retained for retry";}
            else if (!submission.equals(reply.path("id").asText()) || !row.event().equals(reply.path("event_id").asText())) {state="REJECTED";error="Ledger response did not match the queued transaction";}
            else if (reply.path("status").asText().equals("COMMITTED")) {
                JsonNode proof=reply.path("receipt");
                if (client.matchesReceipt(proof,wire)) {state="COMMITTED";receipt=mapper.writeValueAsString(proof);txId=proof.path("transaction_id").asLong();}
                else {state="REJECTED";error="Committed receipt fields did not match source commitment";}
            } else if(reply.path("status").asText().equals("REJECTED")) {state="REJECTED";error="Ledger application rejected the signed evidence";}
            jdbc.sql("""
                    UPDATE ledger_outbox SET transaction_json=:wire,submission_id=:submission,status=:state,
                      receipt_json=:receipt,transaction_id=:tx,last_error=:error,attempts=attempts+1,updated_at=:now
                    WHERE anchor_id=:id
                    """).param("wire",wire).param("submission",submission).param("state",state).param("receipt",receipt)
                    .param("tx",txId).param("error",error).param("now",Timestamp.from(clock.instant())).param("id",id).update();
        } catch (Exception ex) {
            jdbc.sql("UPDATE ledger_outbox SET last_error='Signing or response validation unavailable; retained for retry', attempts=attempts+1 WHERE anchor_id=:id").param("id",id).update();
        }
    }
    private record Pending(String event,String commitment,String previous,String wire,String status) { }
}
