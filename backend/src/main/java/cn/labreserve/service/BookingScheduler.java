package cn.labreserve.service;

import lombok.RequiredArgsConstructor;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.scheduling.annotation.*;
import org.springframework.stereotype.Component;

@Component
@EnableScheduling
@ConditionalOnProperty(name="lab.scheduling-enabled",havingValue="true",matchIfMissing=true)
@RequiredArgsConstructor
public class BookingScheduler {
    private final ReservationMaintenance maintenance;
    @Scheduled(cron="0 * * * * *",zone="Asia/Shanghai")
    public void tick() { maintenance.advance(); }
}
