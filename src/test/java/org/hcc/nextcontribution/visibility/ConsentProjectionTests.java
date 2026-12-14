package org.hcc.nextcontribution.visibility;

import java.util.Map;
import java.util.UUID;
import org.junit.jupiter.api.Test;

import static org.hcc.nextcontribution.visibility.ConsentProjection.*;
import static org.junit.jupiter.api.Assertions.*;

class ConsentProjectionTests {
    // Neutral fixtures; no real institution or account is enrolled by this prototype.
    private final Institution first = new Institution(new UUID(0, 1));
    private final Institution second = new Institution(new UUID(0, 2));
    private final Institution third = new Institution(new UUID(0, 3));
    private final VerifiedParticipants members =
            new VerifiedParticipants(Map.of(first, true, second, true, third, false));
    private final Display display = new Display(Category.DESIGN, Participation.HUMAN);
    private final SourceRecord record = new SourceRecord(first, new UUID(1, 1), display);
    private final InternalConsent inside = new InternalConsent(first, record.recordId(), Decision.AFFIRMATIVE);
    private final ExternalConsent outside = new ExternalConsent(first, record.recordId(), Decision.AFFIRMATIVE,
            Audience.PARTICIPATING_INSTITUTION_NETWORK, display);
    private final ShareKey key = new ShareKey(first, second, new UUID(2, 1));

    @Test void internalRequiresAnAffirmativeBoundConsent() {
        assertEquals(display, internal(record, inside).orElseThrow());
        assertTrue(internal(record, null).isEmpty());
        for (Decision refusal : new Decision[]{Decision.DECLINED, Decision.WITHDRAWN}) {
            assertTrue(internal(record, new InternalConsent(first, record.recordId(), refusal)).isEmpty());
        }
        assertTrue(internal(record, new InternalConsent(second, record.recordId(), Decision.AFFIRMATIVE)).isEmpty());
        assertTrue(internal(record, new InternalConsent(first, key.shareId(), Decision.AFFIRMATIVE)).isEmpty());
    }

    @Test void externalRequiresBothConsentsAndTheExactApprovedDisplay() {
        assertTrue(external(record, inside, null, members, key, 1).isEmpty());
        assertTrue(external(record, null, outside, members, key, 1).isEmpty());
        for (Decision refusal : new Decision[]{Decision.DECLINED, Decision.WITHDRAWN}) {
            var denied = new ExternalConsent(first, record.recordId(), refusal,
                    Audience.PARTICIPATING_INSTITUTION_NETWORK, display);
            assertTrue(external(record, inside, denied, members, key, 1).isEmpty());
        }
        var other = new Display(Category.REVIEW, Participation.HUMAN);
        var wrongProjection = new ExternalConsent(first, record.recordId(), Decision.AFFIRMATIVE,
                Audience.PARTICIPATING_INSTITUTION_NETWORK, other);
        assertTrue(external(record, inside, wrongProjection, members, key, 1).isEmpty());
        var wrongRecord = new ExternalConsent(first, key.shareId(), Decision.AFFIRMATIVE,
                Audience.PARTICIPATING_INSTITUTION_NETWORK, display);
        assertTrue(external(record, inside, wrongRecord, members, key, 1).isEmpty());
        assertEquals(new Show(key, 1, display), external(record, inside, outside, members, key, 1).orElseThrow());
    }

    @Test void requiresASeparateVerifiedRecipientAndOpaqueShare() {
        assertThrows(IllegalArgumentException.class, () -> new ShareKey(first, first, new UUID(2, 1)));
        assertTrue(external(record, inside, outside, members, new ShareKey(first, third, key.shareId()), 1).isEmpty());
        assertTrue(external(record, inside, outside, members, new ShareKey(first, second, record.recordId()), 1).isEmpty());
        var routed = new RecipientState(second, members);
        var show = external(record, inside, outside, members, key, 1).orElseThrow();
        assertEquals(Acceptance.REJECTED, routed.accept(third, show));
        assertEquals(Acceptance.REJECTED, new RecipientState(third, members).accept(first, show));
        assertEquals(Acceptance.REJECTED, new RecipientState(second,
                new VerifiedParticipants(Map.of(first, true, second, false))).accept(first, show));
        assertTrue(routed.visible(key).isEmpty());
    }

    @Test void duplicatesAndOldRevisionsDoNotReplaceOrWithdrawNewerState() {
        var state = new RecipientState(second, members);
        assertEquals(Acceptance.APPLIED, state.accept(first, new Show(key, 4, display)));
        assertEquals(Acceptance.NO_CHANGE, state.accept(first, new Show(key, 4,
                new Display(Category.REVIEW, Participation.HUMAN))));
        assertEquals(Acceptance.NO_CHANGE, state.accept(first, new Withdraw(key, 3)));
        assertEquals(display, state.visible(key).orElseThrow());
    }

    @Test void withdrawnShareCannotBeResurrectedEvenByOutOfOrderDelivery() {
        var state = new RecipientState(second, members);
        assertEquals(Acceptance.APPLIED, state.accept(first, new Withdraw(key, 3)));
        assertEquals(Acceptance.NO_CHANGE, state.accept(first, new Show(key, 2, display)));
        assertEquals(Acceptance.NO_CHANGE, state.accept(first, new Show(key, 3, display)));
        assertEquals(Acceptance.NO_CHANGE, state.accept(first, new Show(key, 4, display)));
        assertTrue(state.visible(key).isEmpty());
        var separate = new ShareKey(first, second, new UUID(2, 2));
        assertEquals(Acceptance.APPLIED, state.accept(first,
                external(record, inside, outside, members, separate, 1).orElseThrow()));
        assertTrue(state.visible(key).isEmpty());
    }

    @Test void verifiedWithdrawalWinsAConflictingSameRevisionWithoutRedisplay() {
        var state = new RecipientState(second, members);
        assertEquals(Acceptance.APPLIED, state.accept(first, new Show(key, 4, display)));
        assertEquals(Acceptance.APPLIED, state.accept(first, new Withdraw(key, 4)));
        assertEquals(Acceptance.NO_CHANGE, state.accept(first, new Show(key, 4, display)));
        assertEquals(Acceptance.NO_CHANGE, state.accept(first, new Show(key, 5, display)));
        assertTrue(state.visible(key).isEmpty());
    }

    @Test void appliedWithdrawalRemovesCurrentDisplayAndHasNoContent() {
        var state = new RecipientState(second, members);
        state.accept(first, new Show(key, 1, display));
        assertEquals(Acceptance.APPLIED, state.accept(first, new Withdraw(key, 2)));
        assertEquals(Acceptance.NO_CHANGE, state.accept(first, new Withdraw(key, 2)));
        assertTrue(state.visible(key).isEmpty());
        assertArrayEquals(new String[]{"key", "revision"},
                java.util.Arrays.stream(Withdraw.class.getRecordComponents()).map(c -> c.getName()).toArray(String[]::new));
        assertArrayEquals(new String[]{"category", "participation"},
                java.util.Arrays.stream(Display.class.getRecordComponents()).map(c -> c.getName()).toArray(String[]::new));
    }
}
