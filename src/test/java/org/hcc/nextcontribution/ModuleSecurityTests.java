package org.hcc.nextcontribution;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.jwt;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;
import static org.junit.jupiter.api.Assertions.*;
import java.time.Instant;
import java.util.*;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.http.MediaType;
import org.springframework.security.oauth2.jwt.Jwt;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.hcc.nextcontribution.security.SecurityConfig;
@SpringBootTest(properties={"nextcontribution.security.oidc-enabled=true","nextcontribution.security.issuer-uri=https://identity.invalid/realms/test","nextcontribution.security.jwk-set-uri=https://identity.invalid/certs","spring.datasource.url=jdbc:h2:mem:nct_security;MODE=PostgreSQL;DB_CLOSE_DELAY=-1"})
@AutoConfigureMockMvc @ActiveProfiles("test")
class ModuleSecurityTests {
 @Autowired MockMvc mvc;@Autowired ObjectMapper mapper;
 private org.springframework.test.web.servlet.request.RequestPostProcessor actor(String id,String...roles){return jwt().jwt(j->j.subject(id).claim("azp","nextcontribution-web").claim("realm_access",Map.of("roles",Arrays.stream(roles).map(r->"nextcontribution."+r).toList())));}
 private Map<String,Object> payload(String actor){return Map.of("eventId",UUID.randomUUID().toString(),"projectId","synthetic-security","title","Synthetic security fixture","uploaderActorId",actor,"uploaderActorType","HUMAN","contributors",List.of(Map.of("actorId",actor,"actorType","HUMAN","role","author","workSegment","test","humanAuthorshipDeclared",true)),"aiAssisted",false);}
 @Test void protectsReadsAndMutations()throws Exception{
  mvc.perform(get("/api/v1/contributions")).andExpect(status().isUnauthorized());
  mvc.perform(get("/api/v1/contributions").with(actor("viewer"))).andExpect(status().isForbidden());
  mvc.perform(get("/api/v1/contributions").with(actor("viewer","view"))).andExpect(status().isOk());
  mvc.perform(post("/api/v1/contributions").with(actor("intruder","create")).contentType(MediaType.APPLICATION_JSON).content(mapper.writeValueAsBytes(payload("victim")))).andExpect(status().isForbidden());
 }
 @Test void bindsReviewerAndCorrectionIdentity()throws Exception{
  var res=mvc.perform(post("/api/v1/contributions").with(actor("author","create")).contentType(MediaType.APPLICATION_JSON).content(mapper.writeValueAsBytes(payload("author")))).andExpect(status().isCreated()).andReturn();
  String id=mapper.readTree(res.getResponse().getContentAsString()).get("contributionId").asText();
  var review=Map.of("reviewerActorId","author","reviewerActorType","HUMAN","outcome","VERIFIED","rationale","Synthetic check");
  mvc.perform(post("/api/v1/contributions/"+id+"/reviews").with(actor("author","review")).contentType(MediaType.APPLICATION_JSON).content(mapper.writeValueAsBytes(review))).andExpect(status().isForbidden());
  mvc.perform(post("/api/v1/contributions/"+id+"/reviews").with(actor("reviewer","review")).contentType(MediaType.APPLICATION_JSON).content(mapper.writeValueAsBytes(review))).andExpect(status().isForbidden());
  mvc.perform(post("/api/v1/contributions/"+id+"/reviews").with(actor("reviewer","review")).contentType(MediaType.APPLICATION_JSON).content(mapper.writeValueAsBytes(Map.of("reviewerActorId","reviewer","reviewerActorType","HUMAN","outcome","VERIFIED","rationale","Synthetic independent check")))).andExpect(status().isOk()).andExpect(jsonPath("$.verificationStatus").value("INDEPENDENTLY_VERIFIED"));
  mvc.perform(post("/api/v1/contributions/"+id+"/corrections").with(actor("outsider","update")).contentType(MediaType.APPLICATION_JSON).content(mapper.writeValueAsBytes(Map.of("requesterActorId","outsider","correctionType","APPEAL","description","Synthetic")))).andExpect(status().isForbidden());
  mvc.perform(post("/api/v1/contributions/"+id+"/corrections").with(actor("author","update")).contentType(MediaType.APPLICATION_JSON).content(mapper.writeValueAsBytes(Map.of("requesterActorId","author","correctionType","APPEAL","description","Synthetic")))).andExpect(status().isOk()).andExpect(jsonPath("$.verificationStatus").value("CONTESTED_APPEAL_OPEN"));
 }
 @Test void factoryCredentialCannotRead()throws Exception{
  mvc.perform(get("/api/v1/contributions").header("X-NCT-Factory-Token","wrong")).andExpect(status().isUnauthorized());
 }
 @Test void audienceValidation(){
  var now=Instant.now();
  assertTrue(SecurityConfig.audienceValidator().validate(Jwt.withTokenValue("synthetic").header("alg","RS256").subject("test").issuedAt(now).expiresAt(now.plusSeconds(60)).audience(List.of("other")).build()).hasErrors());
  assertFalse(SecurityConfig.audienceValidator().validate(Jwt.withTokenValue("synthetic").header("alg","RS256").subject("test").issuedAt(now).expiresAt(now.plusSeconds(60)).audience(List.of("nextcontribution-api")).build()).hasErrors());
 }
 @Test void servesPortal()throws Exception{
  mvc.perform(get("/")).andExpect(status().isOk());
  for(String lang:List.of("en","tr","de","ar"))mvc.perform(get("/i18n/"+lang+".json")).andExpect(status().isOk());
 }
 @Test void humanApprovalRequiresRoleAndVerifiedIndependentActor()throws Exception{
  var created=mvc.perform(post("/api/v1/contributions").with(actor("approval-author","create")).contentType(MediaType.APPLICATION_JSON).content(mapper.writeValueAsBytes(payload("approval-author")))).andExpect(status().isCreated()).andReturn();
  String id=mapper.readTree(created.getResponse().getContentAsString()).get("contributionId").asText();
  String path="/api/v1/contributions/"+id+"/approvals";
  var request=Map.of("approverActorId","independent-approver","approverActorType","HUMAN","approverName","Synthetic reviewer","decision","APPROVE","rationale","Synthetic independent acceptance");
  mvc.perform(post(path).with(actor("independent-approver","view")).contentType(MediaType.APPLICATION_JSON).content(mapper.writeValueAsBytes(request))).andExpect(status().isForbidden());
  mvc.perform(post(path).with(actor("impersonator","review")).contentType(MediaType.APPLICATION_JSON).content(mapper.writeValueAsBytes(request))).andExpect(status().isForbidden());
  var self=Map.of("approverActorId","approval-author","approverActorType","HUMAN","decision","APPROVE","rationale","Synthetic self approval");
  mvc.perform(post(path).with(actor("approval-author","review")).contentType(MediaType.APPLICATION_JSON).content(mapper.writeValueAsBytes(self))).andExpect(status().isForbidden());
  mvc.perform(post(path).with(actor("independent-approver","review")).contentType(MediaType.APPLICATION_JSON).content(mapper.writeValueAsBytes(request))).andExpect(status().isOk()).andExpect(jsonPath("$.approvalStatus").value("HUMAN_APPROVED"));
 }
}
