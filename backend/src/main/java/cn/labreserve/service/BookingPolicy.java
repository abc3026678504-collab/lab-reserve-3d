package cn.labreserve.service;

import lombok.Getter;
import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.stereotype.Component;
import org.springframework.validation.annotation.Validated;
import javax.validation.constraints.*;
import lombok.Setter;

@Component
@ConfigurationProperties(prefix="lab.booking")
@Validated @Getter @Setter
public class BookingPolicy {
    @Min(0) @Max(1440) private int cancellationMinutes = 30;
    @Min(0) @Max(1440) private int earlyCheckInMinutes = 15;
    @Min(0) @Max(1440) private int lateCheckInMinutes = 15;
}
