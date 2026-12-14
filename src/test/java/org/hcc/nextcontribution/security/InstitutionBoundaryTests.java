package org.hcc.nextcontribution.security;

import static org.junit.jupiter.api.Assertions.*;

import java.time.Instant;
import java.util.List;
import java.util.UUID;

import org.flywaydb.core.Flyway;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.jdbc.datasource.DataSourceTransactionManager;
import org.springframework.jdbc.datasource.DriverManagerDataSource;
import org.springframework.security.oauth2.jwt.Jwt;

class InstitutionBoundaryTests {
    private static final String ISSUER = "https://identity.example.invalid/realms/a";
    private static final String OTHER_ISSUER = "https://identity.example.invalid/realms/b";
    private JdbcClient jdbc;
    private DataSourceTransactionManager transactions;

    @BeforeEach void database() {
        var ds = new DriverManagerDataSource("jdbc:h2:mem:" + UUID.randomUUID()
                + ";MODE=PostgreSQL;DB_CLOSE_DELAY=-1", "sa", "");
        Flyway.configure().dataSource(ds).load().migrate();
        jdbc = JdbcClient.create(ds);
        transactions = new DataSourceTransactionManager(ds);
    }

    private InstitutionBoundary boundary(String id, String issuer) {
        return mode(id, issuer, true, "http://internal-fixture.invalid/certs", "", false);
    }

    private InstitutionBoundary mode(String id, String issuer, boolean oidc, String jwks, String factory, boolean ledger) {
        return new InstitutionBoundary(jdbc, transactions, id, oidc, issuer, jwks, factory, ledger);
    }

    private Jwt jwt(Object institution, List<String> audience) {
        var b = Jwt.withTokenValue("test-claims").header("alg", "RS256").subject("synthetic-user")
                .issuedAt(Instant.now()).expiresAt(Instant.now().plusSeconds(300));
        if (institution != null) b.claim("institution_id", institution);
        if (audience != null) b.audience(audience);
        return b.build();
    }

    @Test void exactStringClaimOnly() {
        var boundary = boundary("fixture-a", ISSUER);
        assertFalse(boundary.validate(jwt("fixture-a", null)).hasErrors());
        for (Object bad : List.of("fixture-b", "FIXTURE-A", "fixture-a ", List.of("fixture-a"), true, 42)) {
            assertTrue(boundary.validate(jwt(bad, null)).hasErrors());
        }
        assertTrue(boundary.validate(jwt(null, null)).hasErrors());
        assertTrue(SecurityConfig.audienceValidator().validate(jwt("fixture-a", null)).hasErrors());
    }

    @Test void persistsOneExactInstitutionAndIssuerAndRefusesDowngrade() {
        boundary("fixture-a", ISSUER);
        boundary("fixture-a", ISSUER);
        assertThrows(IllegalStateException.class, () -> boundary("fixture-b", ISSUER));
        assertThrows(IllegalStateException.class, () -> boundary("fixture-a", OTHER_ISSUER));
        assertThrows(IllegalStateException.class, () -> mode("", "", false, "", "", false));
    }

    @Test void willNotImplicitlyAdoptLegacyRecords() {
        jdbc.sql("""
            INSERT INTO contributions
              (contribution_id,event_id,project_id,uploader_actor_id,uploader_actor_type,title,contributors_json,
               ai_assisted,effort_json,contribution_json,benefit_json,verification_status,recorded_at)
            VALUES
              ('fixture-c','fixture-e','fixture-p','fixture-u','HUMAN','synthetic','[]',
               FALSE,'{}','{}','{}','DECLARED_UNVERIFIED',CURRENT_TIMESTAMP)
            """).update();
        assertThrows(IllegalStateException.class, () -> boundary("fixture-a", ISSUER));
        assertEquals(1L, jdbc.sql("SELECT COUNT(*) FROM contributions").query(Long.class).single());
        mode("", "", false, "", "", false);
    }

    @Test void unboundLegacyStartupPreventsLaterInstitutionClaimEvenWhenEmpty() {
        var legacy = mode("", "", false, "", "", false);
        assertFalse(legacy.validate(jwt(null, null)).hasErrors());
        assertThrows(IllegalStateException.class, () -> boundary("fixture-a", ISSUER));
        mode("", "", false, "", "", false);
    }

    @Test void configurationFailsClosedWithoutTrustedIdentityOrWithUnscopedBridges() {
        assertThrows(IllegalStateException.class, () -> mode("fixture-a", ISSUER, false, "https://key.invalid/certs", "", false));
        assertThrows(IllegalStateException.class, () -> mode("fixture-a", ISSUER, true, "", "", false));
        assertThrows(IllegalStateException.class, () -> boundary("fixture-a", "http://identity.invalid"));
        assertThrows(IllegalStateException.class, () -> boundary("fixture-a", "https://user@identity.invalid"));
        assertThrows(IllegalStateException.class, () -> boundary("fixture-a", "https://identity.invalid/realm?select=x"));
        assertThrows(IllegalStateException.class, () -> boundary("fixture-a ", ISSUER));
        assertThrows(IllegalStateException.class, () -> mode("fixture-a", ISSUER, true, "https://key.invalid/certs", "./fixture-token-file", false));
        assertThrows(IllegalStateException.class, () -> mode("fixture-a", ISSUER, true, "https://key.invalid/certs", "", true));
    }
}
