package org.hcc.nextcontribution.ledger;

import com.fasterxml.jackson.databind.ObjectMapper;
import java.sql.Timestamp;
import java.security.SecureRandom;
import java.time.Clock;
import java.util.*;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Component;

@Component
public class LedgerOutbox {
    public record AnchorView(String anchorId,int snapshotNumber,String eventId,String status,String commitment,
                             Long transactionId,String receiptJson,boolean proofVerified,String lastError) { }
    private final JdbcClient jdbc;
    private final ObjectMapper mapper;
    private final LedgerProperties properties;
    private final Clock clock;
    public LedgerOutbox(JdbcClient jdbc,ObjectMapper mapper,LedgerProperties properties,Clock clock) {
        this.jdbc=jdbc;this.mapper=mapper;this.properties=properties;this.clock=clock;
    }
    public void enqueue(String contributionId,Object record) {
        if (!properties.enabled()) return;
        var previous=jdbc.sql("SELECT anchor_id,snapshot_number FROM ledger_outbox WHERE contribution_id=:id ORDER BY snapshot_number DESC LIMIT 1")
                .param("id",contributionId).query((r,n)->Map.entry(r.getString(1),r.getInt(2))).optional();
        String snapshot=LedgerWire.snapshot(mapper,record);
        byte[] nonce=new byte[32],event=new byte[32];SecureRandom random=new SecureRandom();random.nextBytes(nonce);random.nextBytes(event);
        String salt=LedgerWire.hex(nonce),id="anchor-"+UUID.randomUUID();Timestamp now=Timestamp.from(clock.instant());
        jdbc.sql("""
                INSERT INTO ledger_outbox(anchor_id,contribution_id,snapshot_number,event_id,snapshot_json,nonce_hex,
                  commitment,previous_anchor_id,status,created_at,updated_at)
                VALUES(:id,:cid,:number,:event,:snapshot,:nonce,:commitment,:previous,'PENDING',:now,:now)
                """).param("id",id).param("cid",contributionId).param("number",previous.map(p->p.getValue()+1).orElse(1))
                .param("event",LedgerWire.hex(event)).param("snapshot",snapshot).param("nonce",salt)
                .param("commitment",LedgerWire.commitment(snapshot,salt)).param("previous",previous.map(Map.Entry::getKey).orElse(null)).param("now",now).update();
    }
    public List<AnchorView> list(String contributionId) {
        return jdbc.sql("SELECT * FROM ledger_outbox WHERE contribution_id=:cid ORDER BY snapshot_number")
                .param("cid",contributionId).query((r,n)->new AnchorView(r.getString("anchor_id"),r.getInt("snapshot_number"),r.getString("event_id"),r.getString("status"),r.getString("commitment"),r.getObject("transaction_id",Long.class),r.getString("receipt_json"),false,r.getString("last_error"))).list();
    }
    public Map<String,Object> integrity(String contributionId,Object currentRecord) {
        var last=jdbc.sql("SELECT snapshot_json,nonce_hex,commitment,status,transaction_id FROM ledger_outbox WHERE contribution_id=:cid ORDER BY snapshot_number DESC LIMIT 1")
                .param("cid",contributionId).query((r,n)-> {
                    boolean same=LedgerWire.commitment(LedgerWire.snapshot(mapper,currentRecord),r.getString("nonce_hex")).equals(r.getString("commitment"));
                    return Map.<String,Object>of("status",r.getString("status"),"currentSnapshotMatches",same,
                            "committed",r.getString("status").equals("COMMITTED"),"proofVerified",false,
                            "integrityAnchored",same && r.getString("status").equals("COMMITTED"));
                }).optional();
        return last.orElse(Map.of("status",properties.enabled()?"NO_ANCHOR":"DISABLED","currentSnapshotMatches",false,"committed",false,"proofVerified",false,"integrityAnchored",false));
    }
}
