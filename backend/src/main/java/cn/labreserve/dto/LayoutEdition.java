package cn.labreserve.dto;

import lombok.Data;
import javax.validation.Valid;
import javax.validation.constraints.*;
import java.util.List;

@Data
public class LayoutEdition {
    private int revision;
    private Room published;
    private Room draft;

    @Data
    public static class Save {
        @NotNull @PositiveOrZero private Integer revision;
        @NotNull private Boolean publish;
        @NotNull @Valid private Room room;
    }

    @Data
    public static class Room {
        @NotNull @Valid private Layout layout;
        @NotNull private List<@NotNull @Valid DeviceData> devices;
        @NotNull private List<@NotBlank String> stored;
    }

    @Data
    public static class Layout {
        @NotBlank private String laboratoryId;
        @NotNull @Positive private Double width;
        @NotNull @Positive private Double depth;
        @NotNull private Double doorZ;
        @NotNull private List<@NotNull Double> windows;
        @NotNull private List<@NotNull @Valid Item> items;
    }

    public enum Kind { BENCH, DESK, CHAIR, CABINET, PLANT, WHITEBOARD, SINK, SHELF }

    @Data
    public static class Item {
        @NotBlank @Size(max = 64) private String id;
        @NotNull private Kind kind;
        @NotNull private Double x;
        @NotNull private Double z;
        private Double rotationY;
        @Positive private Double w;
        @Positive private Double d;
    }
}
