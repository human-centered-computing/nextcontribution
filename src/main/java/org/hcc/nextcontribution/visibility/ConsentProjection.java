package org.hcc.nextcontribution.visibility;

import java.util.HashMap;
import java.util.Map;
import java.util.Objects;
import java.util.Optional;
import java.util.UUID;

/** Offline domain policy. No transport, identity verification, or account integration. */
public final class ConsentProjection {
    private ConsentProjection() {}

    public enum Decision { AFFIRMATIVE, DECLINED, WITHDRAWN }
    public enum Audience { PARTICIPATING_INSTITUTION_NETWORK }
    public enum Category { DESIGN, IMPLEMENTATION, REVIEW }
    public enum Participation { HUMAN, AI_ASSISTED }

    /** Closed content shape: no names, contact, project, raw evidence, or free text. */
    public record Display(Category category, Participation participation) {
        public Display {
            Objects.requireNonNull(category);
            Objects.requireNonNull(participation);
        }
    }

    public record Institution(UUID id) {
        public Institution { Objects.requireNonNull(id); }
    }

    /** Internal-only record reference. It never enters a display-only message. */
    public record SourceRecord(Institution source, UUID recordId, Display display) {
        public SourceRecord {
            Objects.requireNonNull(source);
            Objects.requireNonNull(recordId);
            Objects.requireNonNull(display);
        }
    }

    public record InternalConsent(Institution source, UUID recordId, Decision decision) {
        public InternalConsent {
            Objects.requireNonNull(source);
            Objects.requireNonNull(recordId);
            Objects.requireNonNull(decision);
        }
    }

    public record ExternalConsent(Institution source, UUID recordId, Decision decision,
                                  Audience audience, Display approvedDisplay) {
        public ExternalConsent {
            Objects.requireNonNull(source);
            Objects.requireNonNull(recordId);
            Objects.requireNonNull(decision);
            Objects.requireNonNull(audience);
            Objects.requireNonNull(approvedDisplay);
        }
    }

    /** Fixture snapshot only. The caller must supply already verified participants. */
    public record VerifiedParticipants(Map<Institution, Boolean> members) {
        public VerifiedParticipants { members = Map.copyOf(members); }

        boolean permits(Institution source, Institution recipient) {
            return !source.equals(recipient)
                    && Boolean.TRUE.equals(members.get(source))
                    && Boolean.TRUE.equals(members.get(recipient));
        }
    }

    /** Opaque and recipient-specific. Do not substitute a contribution, account, or project ID. */
    public record ShareKey(Institution source, Institution recipient, UUID shareId) {
        public ShareKey {
            Objects.requireNonNull(source);
            Objects.requireNonNull(recipient);
            Objects.requireNonNull(shareId);
            if (source.equals(recipient)) throw new IllegalArgumentException("Cross-institution recipient required");
        }
    }

    public sealed interface DisplayMessage permits Show, Withdraw {
        ShareKey key();
        long revision();
    }

    public record Show(ShareKey key, long revision, Display display) implements DisplayMessage {
        public Show {
            checkRevision(key, revision);
            Objects.requireNonNull(display);
        }
    }

    public record Withdraw(ShareKey key, long revision) implements DisplayMessage {
        public Withdraw { checkRevision(key, revision); }
    }

    private static void checkRevision(ShareKey key, long revision) {
        Objects.requireNonNull(key);
        if (revision <= 0) throw new IllegalArgumentException("Positive revision required");
    }

    public static Optional<Display> internal(SourceRecord record, InternalConsent consent) {
        Objects.requireNonNull(record);
        if (consent != null && consent.decision() == Decision.AFFIRMATIVE
                && consent.source().equals(record.source()) && consent.recordId().equals(record.recordId())) {
            return Optional.of(record.display());
        }
        return Optional.empty();
    }

    /** Source-side projection from two distinct current consent records. Never sends the message. */
    public static Optional<Show> external(
            SourceRecord record, InternalConsent internalConsent, ExternalConsent externalConsent,
            VerifiedParticipants participants, ShareKey key, long revision) {
        checkRevision(key, revision);
        Objects.requireNonNull(participants);
        if (internal(record, internalConsent).isEmpty() || externalConsent == null
                || externalConsent.decision() != Decision.AFFIRMATIVE
                || !externalConsent.source().equals(record.source())
                || !externalConsent.recordId().equals(record.recordId())
                || externalConsent.audience() != Audience.PARTICIPATING_INSTITUTION_NETWORK
                || !externalConsent.approvedDisplay().equals(record.display())
                || !key.source().equals(record.source())
                || key.shareId().equals(record.recordId())
                || !participants.permits(key.source(), key.recipient())) {
            return Optional.empty();
        }
        return Optional.of(new Show(key, revision, externalConsent.approvedDisplay()));
    }

    public enum Acceptance { APPLIED, NO_CHANGE, REJECTED }

    /**
     * Local recipient projection. Feed only objects from a trusted local boundary,
     * with the separately verified source identity. Not an authentication service.
     */
    public static final class RecipientState {
        private record State(long revision, Display display) {}

        private final Institution recipient;
        private final VerifiedParticipants participants;
        private final Map<ShareKey, State> entries = new HashMap<>();

        public RecipientState(Institution recipient, VerifiedParticipants participants) {
            this.recipient = Objects.requireNonNull(recipient);
            this.participants = Objects.requireNonNull(participants);
        }

        public synchronized Acceptance accept(Institution verifiedSource, DisplayMessage message) {
            Objects.requireNonNull(message);
            ShareKey key = message.key();
            if (!recipient.equals(key.recipient()) || !key.source().equals(verifiedSource)
                    || !participants.permits(key.source(), recipient)) {
                return Acceptance.REJECTED;
            }
            State previous = entries.get(key);
            if (previous != null && previous.revision() > message.revision()) return Acceptance.NO_CHANGE;

            if (message instanceof Withdraw) {
                if (previous != null && previous.revision() == message.revision() && previous.display() == null) {
                    return Acceptance.NO_CHANGE;
                }
                // At the same revision a verified withdrawal wins over display.
                entries.put(key, new State(message.revision(), null));
                return Acceptance.APPLIED;
            }
            // Tombstones are terminal per share ID. A fresh consent lifecycle needs
            // its own share ID; an ordinary refresh does not re-enable a withdrawal.
            if (previous != null && (previous.revision() == message.revision() || previous.display() == null)) {
                return Acceptance.NO_CHANGE;
            }
            entries.put(key, new State(message.revision(), ((Show) message).display()));
            return Acceptance.APPLIED;
        }

        public synchronized Optional<Display> visible(ShareKey key) {
            State current = entries.get(key);
            return current == null ? Optional.empty() : Optional.ofNullable(current.display());
        }
    }
}
