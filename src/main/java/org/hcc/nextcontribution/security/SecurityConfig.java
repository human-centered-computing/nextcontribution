package org.hcc.nextcontribution.security;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.HttpMethod;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.config.annotation.web.configurers.AbstractHttpConfigurer;
import org.springframework.security.config.http.SessionCreationPolicy;
import org.springframework.security.oauth2.core.DelegatingOAuth2TokenValidator;
import org.springframework.security.oauth2.core.OAuth2TokenValidator;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.security.oauth2.jwt.JwtDecoder;
import org.springframework.security.oauth2.jwt.JwtIssuerValidator;
import org.springframework.security.oauth2.jwt.JwtTimestampValidator;
import org.springframework.security.oauth2.jwt.NimbusJwtDecoder;
import org.springframework.security.web.SecurityFilterChain;

/**
 * Security filter chain supporting both:
 * 1. NextLife / NextID OIDC JWT Resource Server mode (NEXTCONTRIBUTION_OIDC_ENABLED=true)
 *    for authenticated human governance & approval workflows in the NextLife UI.
 *    Internal service-to-service envelope ingestion (/api/v1/contributions/envelopes) remains
 *    reachable only on the internal Docker ingress network (explicitly blocked at the UI Nginx proxy).
 * 2. Standalone / test mode (NEXTCONTRIBUTION_OIDC_ENABLED=false).
 */
@Configuration
public class SecurityConfig {

    @Value("${nextcontribution.security.oidc-enabled:false}")
    private boolean oidcEnabled;

    @Value("${nextcontribution.security.issuer-uri:}")
    private String issuerUri;

    @Value("${nextcontribution.security.jwk-set-uri:}")
    private String jwkSetUri;

    @Bean
    public SecurityFilterChain securityFilterChain(HttpSecurity http) throws Exception {
        http
                .csrf(AbstractHttpConfigurer::disable)
                .sessionManagement(sm -> sm.sessionCreationPolicy(SessionCreationPolicy.STATELESS));

        if (oidcEnabled) {
            http
                    .authorizeHttpRequests(auth -> auth
                            .requestMatchers(
                                    "/actuator/health",
                                    "/actuator/info",
                                    "/api/v1/status"
                            ).permitAll()
                            .requestMatchers(HttpMethod.POST, "/api/v1/contributions/envelopes").permitAll()
                            .anyRequest().authenticated()
                    )
                    .oauth2ResourceServer(oauth2 -> oauth2.jwt(jwt -> jwt.decoder(buildJwtDecoder())));
        } else {
            http.authorizeHttpRequests(auth -> auth.anyRequest().permitAll());
        }

        return http.build();
    }

    private JwtDecoder buildJwtDecoder() {
        String effectiveJwkUri = (jwkSetUri != null && !jwkSetUri.isBlank())
                ? jwkSetUri
                : issuerUri.replaceAll("/+$", "") + "/protocol/openid-connect/certs";
        NimbusJwtDecoder decoder = NimbusJwtDecoder.withJwkSetUri(effectiveJwkUri).build();
        if (issuerUri != null && !issuerUri.isBlank()) {
            OAuth2TokenValidator<Jwt> validator = new DelegatingOAuth2TokenValidator<>(
                    new JwtTimestampValidator(),
                    new JwtIssuerValidator(issuerUri)
            );
            decoder.setJwtValidator(validator);
        }
        return decoder;
    }
}
