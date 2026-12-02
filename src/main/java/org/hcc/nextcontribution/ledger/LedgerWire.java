package org.hcc.nextcontribution.ledger;

import com.fasterxml.jackson.annotation.JsonProperty;
import com.fasterxml.jackson.annotation.JsonPropertyOrder;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.nio.charset.StandardCharsets;
import java.security.*;
import java.util.*;

/** Exact Go protocol encoding; source snapshots and their nonces remain off-chain. */
public final class LedgerWire {
    private LedgerWire() { }
    @JsonPropertyOrder({"version","chain_id","kind","event_id","application_id","name","public_key","commitment","previous_tx_id"})
    public record Payload(int version, @JsonProperty("chain_id") String chainId, String kind,
                          @JsonProperty("event_id") String eventId, @JsonProperty("application_id") long applicationId,
                          String name, @JsonProperty("public_key") String publicKey, String commitment,
                          @JsonProperty("previous_tx_id") long previousTxId) { }
    @JsonPropertyOrder({"payload","signature"})
    public record Transaction(Payload payload, String signature) { }
    public static String hex(byte[] bytes) { return HexFormat.of().formatHex(bytes); }
    public static String digest(byte[] bytes) {
        try { return hex(MessageDigest.getInstance("SHA-256").digest(bytes)); }
        catch (GeneralSecurityException ex) { throw new IllegalStateException(ex); }
    }
    public static byte[] domain(String name, byte[] bytes) {
        byte[] prefix=(name+"\0").getBytes(StandardCharsets.UTF_8);
        byte[] out=Arrays.copyOf(prefix,prefix.length+bytes.length);
        System.arraycopy(bytes,0,out,prefix.length,bytes.length); return out;
    }
    public static String commitment(String snapshot, String nonce) {
        byte[] salt=HexFormat.of().parseHex(nonce);
        if (salt.length!=32) throw new IllegalArgumentException("32-byte nonce required");
        byte[] content=snapshot.getBytes(StandardCharsets.UTF_8);
        byte[] data=Arrays.copyOf(salt,salt.length+content.length);
        System.arraycopy(content,0,data,salt.length,content.length);
        return digest(domain("nextledger.content.v1",data));
    }
    public static String payloadHash(ObjectMapper mapper, Payload payload) throws Exception {
        return digest(domain("nextledger.payload.v1",mapper.writeValueAsBytes(payload)));
    }
    public static String sign(ObjectMapper mapper, Payload payload, PrivateKey key) throws Exception {
        Signature signer=Signature.getInstance("Ed25519"); signer.initSign(key);
        signer.update(domain("nextledger.tx.v1",mapper.writeValueAsBytes(payload)));
        return mapper.writeValueAsString(new Transaction(payload,hex(signer.sign())));
    }
    /** Versioned sorted-object JSON snapshot; arrays retain source order. */
    public static String snapshot(ObjectMapper mapper, Object record) {
        try {
            var node=(com.fasterxml.jackson.databind.node.ObjectNode)mapper.valueToTree(record);
            node.remove(List.of("duplicateSuppressed","ledgerAnchors"));
            return mapper.writeValueAsString(new TreeMap<>(Map.of("schema","nextcontribution.snapshot.v1","record",sorted(node,mapper))));
        } catch (Exception ex) { throw new IllegalStateException("Snapshot encoding failed",ex); }
    }
    private static Object sorted(JsonNode node,ObjectMapper mapper) {
        if (node.isObject()) {var map=new TreeMap<String,Object>();node.fields().forEachRemaining(e->map.put(e.getKey(),sorted(e.getValue(),mapper)));return map;}
        if (node.isArray()) {var list=new ArrayList<Object>();node.forEach(n->list.add(sorted(n,mapper)));return list;}
        return mapper.convertValue(node,Object.class);
    }
}
