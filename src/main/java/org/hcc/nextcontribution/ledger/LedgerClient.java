package org.hcc.nextcontribution.ledger;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.net.URI;
import java.net.http.*;
import java.nio.file.*;
import java.security.*;
import java.security.spec.PKCS8EncodedKeySpec;
import java.time.Duration;
import java.util.*;
import org.springframework.stereotype.Component;

@Component
public class LedgerClient {
    public record Binding(String chainId,long applicationId,String publicKeyHex) { }
    public record Node(String url,String tokenFile) { }
    private final ObjectMapper mapper;
    private final LedgerProperties properties;
    private final Binding binding;
    private final PrivateKey key;
    private final List<Node> nodes;
    private final HttpClient http=HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(1)).followRedirects(HttpClient.Redirect.NEVER).build();
    public LedgerClient(ObjectMapper mapper,LedgerProperties properties) throws Exception {
        this.mapper=mapper;this.properties=properties;
        if (!properties.enabled()) {binding=null;key=null;nodes=List.of();return;}
        binding=mapper.readValue(Files.readString(Path.of(properties.bindingFile())),Binding.class);
        key=KeyFactory.getInstance("Ed25519").generatePrivate(new PKCS8EncodedKeySpec(Files.readAllBytes(Path.of(properties.signingKeyFile()))));
        nodes=List.of(mapper.readValue(Files.readString(Path.of(properties.nodesFile())),Node[].class));
        if (binding.applicationId()<1 || binding.chainId()==null || nodes.isEmpty() || nodes.size()>4) throw new IllegalArgumentException("Invalid ledger binding");
        // Verify key custody matches the operator-registered public key before accepting source writes.
        byte[] x509=HexFormat.of().parseHex("302a300506032b6570032100"+binding.publicKeyHex());
        PublicKey pub=KeyFactory.getInstance("Ed25519").generatePublic(new java.security.spec.X509EncodedKeySpec(x509));
        byte[] probe="nextcontribution-key-binding".getBytes(java.nio.charset.StandardCharsets.UTF_8);
        Signature sig=Signature.getInstance("Ed25519");sig.initSign(key);sig.update(probe);byte[] signed=sig.sign();sig.initVerify(pub);sig.update(probe);
        if (!sig.verify(signed)) throw new IllegalArgumentException("Registered ledger key mismatch");
        for (Node n:nodes) {URI u=URI.create(n.url());if (!Set.of("http","https").contains(u.getScheme()) || u.getHost()==null || u.getUserInfo()!=null || u.getQuery()!=null || u.getFragment()!=null) throw new IllegalArgumentException("Invalid node endpoint");}
    }
    public Binding binding() {return binding;}
    public String sign(String event,String commitment,long previous) throws Exception {
        return LedgerWire.sign(mapper,new LedgerWire.Payload(1,binding.chainId(),previous==0?"record":"revise",event,binding.applicationId(),"","",commitment,previous),key);
    }
    public JsonNode submit(String wire) {
        for (Node node:nodes) {
            try {
                String token=Files.readString(Path.of(node.tokenFile())).trim();
                if(token.length()<32) continue;
                HttpRequest request=HttpRequest.newBuilder(URI.create(node.url()+"/api/v1/submissions"))
                        .timeout(Duration.ofSeconds(2)).header("Content-Type","application/json").header("Authorization","Bearer "+token)
                        .POST(HttpRequest.BodyPublishers.ofString(wire)).build();
                HttpResponse<String> response=http.send(request,HttpResponse.BodyHandlers.ofString());
                if ((response.statusCode()==200 || response.statusCode()==202) && response.body().length()<65536) return mapper.readTree(response.body());
            } catch (InterruptedException ex) {Thread.currentThread().interrupt();break;}
            catch (Exception ignored) { /* No token, source snapshot or raw HTTP error is logged. */ }
        }
        return null;
    }
    public boolean matchesReceipt(JsonNode receipt,String wire) throws Exception {
        var payload=mapper.readValue(wire,LedgerWire.Transaction.class).payload();
        return receipt.path("version").asInt()==1 && receipt.path("chain_id").asText().equals(binding.chainId())
                && receipt.path("application_id").asLong()==binding.applicationId()
                && receipt.path("event_id").asText().equals(payload.eventId())
                && receipt.path("kind").asText().equals(payload.kind())
                && receipt.path("commitment").asText().equals(payload.commitment())
                && receipt.path("previous_tx_id").asLong()==payload.previousTxId()
                && receipt.path("payload_hash").asText().equals(LedgerWire.payloadHash(mapper,payload))
                && receipt.path("transaction_id").asLong()>0 && receipt.path("height").asLong()>0;
    }
}
