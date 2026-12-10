package cn.labreserve.service;

import cn.labreserve.common.exception.BizException;
import lombok.RequiredArgsConstructor;
import lombok.Value;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import java.time.*;
import java.time.format.DateTimeFormatter;
import java.util.*;
import java.util.stream.Collectors;
import java.util.stream.IntStream;

@Service
@RequiredArgsConstructor
@Transactional(readOnly = true)
public class AvailabilityService {
    static final int WINDOW_DAYS = 7;
    private final JdbcTemplate jdbc;
    private final Clock clock;
    private final DeviceCatalog devices;

    public List<Map<String, Object>> laboratories() {
        return jdbc.queryForList("SELECT id,name,building,room,description,open_hours AS openHours," +
                "manager_name AS managerName FROM laboratory ORDER BY room,id");
    }

    public List<Map<String, Object>> slots() {
        return jdbc.queryForList("SELECT id,TIME_FORMAT(start_time,'%H:%i') AS startTime," +
                "TIME_FORMAT(end_time,'%H:%i') AS endTime FROM time_slot ORDER BY start_time,id");
    }

    @Value
    public static class BookingDates {
        String timezone;
        String serverTime;
        List<LocalDate> dates;
    }

    public BookingDates dates() {
        ZonedDateTime now = ZonedDateTime.now(clock);
        List<LocalDate> dates = IntStream.range(0, WINDOW_DAYS).mapToObj(now.toLocalDate()::plusDays)
                .collect(Collectors.toList());
        return new BookingDates(clock.getZone().getId(), now.format(DateTimeFormatter.ISO_OFFSET_DATE_TIME), dates);
    }

    @Value
    public static class Slot {
        String slotId;
        String status;
        String note;
    }

    @Value
    public static class DeviceDay {
        String deviceId;
        LocalDate date;
        List<Slot> slots;
    }

    @Value
    private static class DeviceSlot {
        String deviceId;
        Slot slot;
    }

    public DeviceDay deviceDay(String deviceId, LocalDate date) {
        String id = devices.require(deviceId).getId();
        List<Slot> slots = rows(date, "d.id=?", id).stream().map(DeviceSlot::getSlot).collect(Collectors.toList());
        return new DeviceDay(id, date, slots);
    }

    public Map<String, String> occupancy(String lab, LocalDate date, String slotId) {
        if (jdbc.queryForObject("SELECT COUNT(*) FROM laboratory WHERE id=?", Integer.class, lab) == 0) {
            throw new BizException(HttpStatus.NOT_FOUND, "实验室不存在");
        }
        if (jdbc.queryForObject("SELECT COUNT(*) FROM time_slot WHERE id=?", Integer.class, slotId) == 0) {
            throw new BizException(HttpStatus.NOT_FOUND, "时段不存在");
        }
        Map<String, String> statuses = new LinkedHashMap<>();
        for (DeviceSlot row : rows(date, "d.laboratory_id=? AND d.`stored`=0 AND s.id=?", lab, slotId)) {
            statuses.put(row.deviceId, row.slot.status);
        }
        return statuses;
    }

    // 两个入口共用同一查询和优先级，避免场景颜色与设备详情不同步。
    private List<DeviceSlot> rows(LocalDate date, String scope, Object... parameters) {
        LocalDateTime now = LocalDateTime.now(clock);
        List<Object> args = new ArrayList<>();
        args.add(java.sql.Date.valueOf(date));
        args.add(java.sql.Date.valueOf(date));
        Collections.addAll(args, parameters);
        String sql = "SELECT d.id,d.status,d.`stored`,s.id AS slot_id,s.start_time,s.end_time,b.reason," +
                " MAX(CASE r.status WHEN 'IN_USE' THEN 2 WHEN 'PENDING' THEN 1 WHEN 'APPROVED' THEN 1 ELSE 0 END) active_rank" +
                " FROM device d CROSS JOIN time_slot s LEFT JOIN lab_schedule_block b ON b.laboratory_id=d.laboratory_id" +
                " AND b.booking_date=? AND b.slot_id=s.id LEFT JOIN reservation r ON r.device_id=d.id AND r.slot_id=s.id" +
                " AND r.booking_date=? AND r.status IN ('IN_USE','PENDING','APPROVED') WHERE d.deleted=0 AND " + scope +
                " GROUP BY d.id,d.status,d.`stored`,s.id,s.start_time,s.end_time,b.reason ORDER BY d.id,s.start_time";
        return jdbc.query(sql, (rs, i) -> {
            Slot slot = classify(rs.getString("slot_id"), rs.getString("status"), rs.getBoolean("stored"),
                    date.atTime(rs.getTime("start_time").toLocalTime()), date.atTime(rs.getTime("end_time").toLocalTime()),
                    now, rs.getString("reason"), rs.getInt("active_rank"));
            return new DeviceSlot(rs.getString("id"), slot);
        }, args.toArray());
    }

    private Slot classify(String id, String deviceStatus, boolean stored, LocalDateTime start, LocalDateTime end,
                          LocalDateTime now, String course, int activeRank) {
        if (stored) return new Slot(id, "UNAVAILABLE", "设备已收纳");
        if ("MAINTENANCE".equals(deviceStatus)) return new Slot(id, "UNAVAILABLE", "设备维护中");
        if ("DISABLED".equals(deviceStatus)) return new Slot(id, "UNAVAILABLE", "设备已停用");
        if (!end.isAfter(now)) return new Slot(id, "UNAVAILABLE", "已过时段");
        if (!end.toLocalDate().isBefore(now.toLocalDate().plusDays(WINDOW_DAYS))) return new Slot(id, "UNAVAILABLE", "未开放预约");
        if (course != null) return new Slot(id, "UNAVAILABLE", course);
        if (activeRank == 2) return new Slot(id, "IN_USE", "使用中");
        if (activeRank == 1) return new Slot(id, "RESERVED", "已有预约");
        if (!start.isAfter(now)) return new Slot(id, "UNAVAILABLE", "时段已开始");
        return new Slot(id, "AVAILABLE", null);
    }
}
