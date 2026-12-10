package cn.labreserve.controller;

import cn.labreserve.common.result.R;
import cn.labreserve.dto.DeviceData;
import cn.labreserve.dto.LayoutEdition.Room;
import cn.labreserve.service.AvailabilityService;
import cn.labreserve.service.DeviceCatalog;
import cn.labreserve.service.LayoutService;
import lombok.RequiredArgsConstructor;
import org.springframework.format.annotation.DateTimeFormat;
import org.springframework.web.bind.annotation.*;
import java.time.LocalDate;
import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api")
@RequiredArgsConstructor
public class LabController {
    private final AvailabilityService availability;
    private final DeviceCatalog devices;
    private final LayoutService layouts;

    @GetMapping("/laboratories")
    public R<List<Map<String,Object>>> laboratories() { return R.ok(availability.laboratories()); }

    @GetMapping("/time-slots")
    public R<List<Map<String,Object>>> slots() { return R.ok(availability.slots()); }

    private final cn.labreserve.service.BookingPolicy bookingPolicy;

    @GetMapping("/booking-policy")
    public R<cn.labreserve.service.BookingPolicy> policy() { return R.ok(bookingPolicy); }

    @GetMapping("/booking-dates")
    public R<AvailabilityService.BookingDates> dates() { return R.ok(availability.dates()); }

    @GetMapping("/devices")
    public R<List<DeviceData>> devices(@RequestParam(required = false) String laboratoryId,
                                       @RequestParam(defaultValue = "false") boolean placedOnly) {
        return R.ok(devices.list(laboratoryId, placedOnly));
    }

    @GetMapping("/devices/{id}")
    public R<DeviceData> device(@PathVariable String id) { return R.ok(devices.require(id)); }

    @GetMapping("/laboratories/{id}/layout")
    public R<Room> layout(@PathVariable String id) { return R.ok(layouts.published(id)); }

    @GetMapping("/devices/{id}/availability")
    public R<AvailabilityService.DeviceDay> day(@PathVariable String id,
            @RequestParam @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate date) {
        return R.ok(availability.deviceDay(id, date));
    }

    @GetMapping("/laboratories/{id}/occupancy")
    public R<Map<String,String>> occupancy(@PathVariable String id, @RequestParam String slotId,
            @RequestParam @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate date) {
        return R.ok(availability.occupancy(id, date, slotId));
    }
}
