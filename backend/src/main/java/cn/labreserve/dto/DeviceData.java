package cn.labreserve.dto;

import lombok.Data;
import javax.validation.Valid;
import javax.validation.constraints.*;
import java.util.List;

@Data
public class DeviceData {
    public enum Status { AVAILABLE, MAINTENANCE, DISABLED }
    public enum ModelKind { PRINTER, RESIN_PRINTER, WORKSTATION, LASER_CUTTER, SCANNER, CNC,
        OSCILLOSCOPE, SOLDERING, SIGNAL_GENERATOR, POWER_SUPPLY, LOGIC_ANALYZER,
        MICROSCOPE, STEREOSCOPE, BALANCE, PH_METER, STIRRER, REFRACTOMETER, COLORIMETER, OPTICAL_BENCH, LUX_METER }

    @Pattern(regexp = "[a-zA-Z0-9_-]{1,64}")
    private String id;
    @NotBlank @Size(max = 64)
    private String laboratoryId;
    @NotBlank @Size(max = 64)
    private String code;
    @NotBlank @Size(max = 100)
    private String name;
    @NotBlank @Size(max = 80)
    private String category;
    @NotBlank @Size(max = 120)
    private String model;
    @NotNull
    private ModelKind modelKind;
    @NotNull @Size(max = 4000)
    private String description;
    @NotNull @Size(max = 64)
    private List<@NotNull @Valid Specification> specifications;
    @NotNull @Size(max = 64)
    private List<@NotBlank @Size(max = 500) String> instructions;
    @NotNull
    private Status status;
    @Size(max = 255)
    private String statusNote;
    @Size(max = 160)
    private String locationLabel;
    private boolean stored;
    @Valid @NotNull
    private Position position;

    @Data
    public static class Specification {
        @NotBlank @Size(max = 100)
        private String label;
        @NotNull @Size(max = 500)
        private String value;
    }

    @Data
    public static class Position {
        @NotNull private Double x;
        @NotNull @PositiveOrZero private Double y;
        @NotNull private Double z;
        @NotNull private Double rotationY;
    }

    @Data
    public static class StatusChange {
        @NotNull private Status status;
        @Size(max = 255) private String statusNote;
    }
}
