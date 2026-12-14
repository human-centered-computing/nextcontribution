package org.hcc.nextcontribution.security;

import java.net.URI;
import java.util.regex.Pattern;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.sql.init.dependency.DependsOnDatabaseInitialization;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.security.oauth2.core.OAuth2Error;
import org.springframework.security.oauth2.core.OAuth2TokenValidatorResult;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.stereotype.Component;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.support.TransactionTemplate;

/** Opt-in binding for one dedicated registry database per institution. */
@Component
@DependsOnDatabaseInitialization
public class InstitutionBoundary {
    private static final Pattern ID = Pattern.compile("[A-Za-z0-9][A-Za-z0-9._-]{0,127}");
    private final String institution;

    InstitutionBoundary(JdbcClient jdbc, PlatformTransactionManager transactions,
            @Value("${nextcontribution.security.institution-id:}") String institution,
            @Value("${nextcontribution.security.oidc-enabled:false}") boolean oidc,
            @Value("${nextcontribution.security.issuer-uri:}") String issuer,
            @Value("${nextcontribution.security.jwk-set-uri:}") String jwks,
            @Value("${nextcontribution.security.envelope-token-file:}") String factory,
            @Value("${nextcontribution.ledger.enabled:false}") boolean ledger) {
        this.institution = institution;
        if (enabled()) {
            if (!ID.matcher(institution).matches() || !oidc || !validIssuer(issuer) || jwks.isBlank()
                    || !factory.isBlank() || ledger) {
                throw new IllegalStateException("Institution mode requires signed NextID and no factory or ledger integration");
            }
        }
        new TransactionTemplate(transactions).executeWithoutResult(status -> bind(jdbc, institution, issuer));
    }

    private static boolean validIssuer(String value) {
        try {
            var uri = URI.create(value);
            return value.length() <= 2048 && "https".equals(uri.getScheme()) && uri.getHost() != null &&
                    uri.getRawUserInfo() == null && uri.getRawQuery() == null && uri.getRawFragment() == null;
        } catch (IllegalArgumentException e) {
            return false;
        }
    }

    static void bind(JdbcClient jdbc, String institution, String issuer) {
        var binding = jdbc.sql("""
                SELECT institution_id, issuer_uri, legacy_started FROM contribution_institution_binding
                WHERE slot=1 FOR UPDATE
                """).query((rs, n) -> new Binding(rs.getString(1), rs.getString(2), rs.getBoolean(3))).single();
        if (binding.institution() != null) {
            if (!binding.institution().equals(institution) || !binding.issuer().equals(issuer)) {
                throw new IllegalStateException("Contribution database institution or issuer binding does not match");
            }
        } else if (!institution.isEmpty()) {
            if (binding.legacyStarted() || jdbc.sql("SELECT COUNT(*) FROM contributions").query(Long.class).single() != 0) {
                throw new IllegalStateException("A fresh contribution database is required for institution mode");
            }
            jdbc.sql("""
                    UPDATE contribution_institution_binding SET institution_id=:institution, issuer_uri=:issuer WHERE slot=1
                    """).param("institution", institution).param("issuer", issuer).update();
        } else if (!binding.legacyStarted()) {
            jdbc.sql("UPDATE contribution_institution_binding SET legacy_started=TRUE WHERE slot=1").update();
        }
    }

    private boolean enabled() { return !institution.isEmpty(); }

    OAuth2TokenValidatorResult validate(Jwt jwt) {
        return !enabled() || institution.equals(jwt.getClaims().get("institution_id"))
                ? OAuth2TokenValidatorResult.success()
                : OAuth2TokenValidatorResult.failure(new OAuth2Error("invalid_token", "Institution claim rejected", null));
    }

    private record Binding(String institution, String issuer, boolean legacyStarted) {}
}
