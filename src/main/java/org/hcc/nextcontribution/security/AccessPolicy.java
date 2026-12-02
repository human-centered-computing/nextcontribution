package org.hcc.nextcontribution.security;

import java.nio.file.*;
import java.security.MessageDigest;
import java.util.*;
import org.hcc.nextcontribution.model.ContributionModels.ContributionRecord;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.stereotype.Component;
import org.springframework.web.server.ResponseStatusException;

/** Realm-local operation permissions. Body identities are never trusted in OIDC mode. */
@Component
public class AccessPolicy {
    private final boolean enabled;
    private final byte[] envelopeToken;
    public AccessPolicy(@Value("${nextcontribution.security.oidc-enabled:false}") boolean enabled,
            @Value("${nextcontribution.security.envelope-token-file:}") String tokenFile) throws Exception {
        this.enabled=enabled;
        envelopeToken=tokenFile.isBlank()?new byte[0]:Files.readString(Path.of(tokenFile)).trim().getBytes(java.nio.charset.StandardCharsets.UTF_8);
        if (envelopeToken.length>0 && envelopeToken.length<32) throw new IllegalStateException("Integration token too short");
    }
    public boolean enabled(){return enabled;}
    public boolean envelopeTokenMatches(String supplied){
        return supplied!=null && envelopeToken.length>0 && MessageDigest.isEqual(envelopeToken,supplied.getBytes(java.nio.charset.StandardCharsets.UTF_8));
    }
    public Jwt jwt(){
        var a=SecurityContextHolder.getContext().getAuthentication();
        if(a!=null && a.getPrincipal() instanceof Jwt j)return j;
        throw new ResponseStatusException(HttpStatus.UNAUTHORIZED,"NextID login required");
    }
    public List<String> roles(){
        Object realm=jwt().getClaim("realm_access");
        if(realm instanceof Map<?,?> m && m.get("roles") instanceof List<?> rs)
            return rs.stream().filter(String.class::isInstance).map(String.class::cast).toList();
        return List.of();
    }
    public void require(String operation){
        if(enabled && !roles().contains("nextcontribution."+operation))throw new ResponseStatusException(HttpStatus.FORBIDDEN,"NextContribution permission required: "+operation);
    }
    public void identity(String claimed,String type){
        if(enabled && (!List.of("nextcontribution-web","nextlife-web").contains(jwt().getClaimAsString("azp")) || !jwt().getSubject().equals(claimed)||!"HUMAN".equals(type)))
            throw new ResponseStatusException(HttpStatus.FORBIDDEN,"Actor must match verified NextID subject and HUMAN type");
    }
    public void owner(ContributionRecord r){
        if(enabled && !roles().contains("nextcontribution.review") && !r.uploaderActorId().equals(jwt().getSubject())
            && r.contributors().stream().noneMatch(c->c.actorId().equals(jwt().getSubject())))
            throw new ResponseStatusException(HttpStatus.FORBIDDEN,"Only contributors or reviewers may amend this record");
    }
    public void envelope(){
        if(enabled && !"nextdeveloper-envelope".equals(SecurityContextHolder.getContext().getAuthentication().getPrincipal()))
            throw new ResponseStatusException(HttpStatus.FORBIDDEN,"Dedicated factory credential required");
    }
}
