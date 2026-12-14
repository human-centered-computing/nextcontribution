package org.hcc.nextcontribution.security;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.config.annotation.web.configurers.AbstractHttpConfigurer;
import org.springframework.security.config.http.SessionCreationPolicy;
import org.springframework.security.oauth2.core.*;
import org.springframework.security.oauth2.jwt.*;
import org.springframework.security.web.SecurityFilterChain;
import org.springframework.security.web.authentication.AnonymousAuthenticationFilter;

@Configuration
public class SecurityConfig {
    @Bean
    SecurityFilterChain security(HttpSecurity http, AccessPolicy policy, InstitutionBoundary boundary,
            @Value("${nextcontribution.security.issuer-uri:}") String issuer,
            @Value("${nextcontribution.security.jwk-set-uri:}") String jwks) throws Exception {
        String identityOrigin="";
        if(!issuer.isBlank()) {
            var uri=java.net.URI.create(issuer);
            if(!java.util.List.of("https","http").contains(uri.getScheme())||uri.getHost()==null)
                throw new IllegalStateException("Invalid NextID issuer URI");
            identityOrigin=uri.getScheme()+"://"+uri.getAuthority();
        }
        final String connectOrigin=identityOrigin;
        http.csrf(AbstractHttpConfigurer::disable)
            .sessionManagement(s -> s.sessionCreationPolicy(SessionCreationPolicy.STATELESS))
            .headers(h -> h.contentSecurityPolicy(c -> c.policyDirectives("default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self' "+connectOrigin+"; object-src 'none'; base-uri 'self'; frame-ancestors 'self'")));
        if (policy.enabled()) {
            if (issuer.isBlank() || jwks.isBlank()) throw new IllegalStateException("NextID issuer and JWK URL required");
            NimbusJwtDecoder decoder = NimbusJwtDecoder.withJwkSetUri(jwks).build();
            decoder.setJwtValidator(new DelegatingOAuth2TokenValidator<>(JwtValidators.createDefaultWithIssuer(issuer), audienceValidator(), boundary::validate));
            http.authorizeHttpRequests(a -> a.requestMatchers("/api/v1/status", "/api/v1/session", "/api/v1/ui-config", "/actuator/health").permitAll()
                    .requestMatchers("/api/**").authenticated().anyRequest().permitAll())
                .addFilterBefore(new EnvelopeAuthenticationFilter(policy), AnonymousAuthenticationFilter.class)
                .oauth2ResourceServer(o -> o.jwt(j -> j.decoder(decoder)));
        } else http.authorizeHttpRequests(a -> a.anyRequest().permitAll());
        return http.build();
    }
    public static OAuth2TokenValidator<Jwt> audienceValidator() {
        return jwt -> jwt.getAudience() != null && jwt.getAudience().contains("nextcontribution-api")
            ? OAuth2TokenValidatorResult.success()
            : OAuth2TokenValidatorResult.failure(new OAuth2Error("invalid_token", "NextContribution audience required", null));
    }
}
