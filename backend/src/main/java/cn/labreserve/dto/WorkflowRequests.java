package cn.labreserve.dto;

import lombok.Data;
import java.time.LocalDate;
import java.util.Collections;
import java.util.List;
import javax.validation.constraints.*;

public final class WorkflowRequests {
    private WorkflowRequests() {}
    public enum BookingStatus { PENDING, APPROVED, IN_USE, COMPLETED, CANCELLED, REJECTED, EXPIRED }
    public enum TicketStatus { OPEN, IN_PROGRESS, RESOLVED, CLOSED }
    public enum Severity { LOW, MEDIUM, HIGH }
    public enum Strategy { CANCEL, REJECT }

    @Data public static class Booking {
        @NotBlank @Size(max=64) private String deviceId;
        @NotNull private LocalDate date;
        @NotEmpty @Size(max=32) private List<@NotBlank @Size(max=64) String> slotIds;
        @NotBlank @Size(max=500) private String purpose;
    }
    @Data public static class Review {
        @Size(max=500) private String reviewNote;
    }
    @Data public static class Ticket {
        @NotBlank @Size(max=64) private String deviceId;
        @NotBlank @Size(max=160) private String title;
        @NotBlank @Size(max=4000) private String description;
        @NotNull private Severity severity;
        @NotNull @Size(max=6) private List<@NotBlank @Size(max=128) String> attachments = Collections.emptyList();
    }
    @Data public static class Handling {
        @NotNull private Strategy strategy = Strategy.CANCEL;
        @Size(max=500) private String note;
    }
    @Data public static class Listing<S extends Enum<S>> {
        private List<S> statuses;
        private boolean inUseNow;
        @Min(1) private int page = 1;
        @Min(1) @Max(100) private int size = 10;
        @Size(max=120) private String keyword;
    }
    public static class BookingListing extends Listing<BookingStatus> {}
    public static class TicketListing extends Listing<TicketStatus> {}
}
