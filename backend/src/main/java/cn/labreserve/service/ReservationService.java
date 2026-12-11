package cn.labreserve.service;

import cn.labreserve.common.exception.BizException;
import cn.labreserve.dto.DeviceData;
import cn.labreserve.dto.WorkflowRequests.Booking;
import lombok.RequiredArgsConstructor;
import lombok.Value;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.*;
import java.time.*;
import java.util.*;
import static cn.labreserve.service.DeviceCatalog.*;

@Service
@RequiredArgsConstructor
@Transactional(isolation=Isolation.READ_COMMITTED)
public class ReservationService {
    private final WorkflowRecords records;
    private final JdbcTemplate jdbc;
    private final Clock clock;
    private final BookingPolicy policy;

    @Value static class Window {
        LocalDateTime start;
        LocalDateTime end;
    }
    private Window window(LocalDate date, String slot) {
        List<Window> slots = jdbc.query("SELECT start_time,end_time FROM time_slot WHERE id=?", (rs,i) ->
                new Window(date.atTime(rs.getTime(1).toLocalTime()),date.atTime(rs.getTime(2).toLocalTime())), slot);
        if (slots.isEmpty()) throw invalid("时段不存在");
        return slots.get(0);
    }
    public List<Map<String,Object>> create(String student, Booking input) {
        DeviceData device = records.lockDevice(input.getDeviceId());
        lockStudent(student);
        Set<String> unique = new TreeSet<>(String.CASE_INSENSITIVE_ORDER);
        unique.addAll(input.getSlotIds());
        if (unique.size() != input.getSlotIds().size()) throw invalid("同一时段不能重复提交");
        LocalDateTime now = LocalDateTime.now(clock);
        List<Map<String,Object>> created = new ArrayList<>();
        for (String slot : input.getSlotIds()) {
            validate(device, student, input.getDate(), slot, "", now);
            String id = UUID.randomUUID().toString();
            jdbc.update("INSERT INTO reservation(id,applicant_id,device_id,booking_date,slot_id,purpose,status,created_at)" +
                    " VALUES(?,?,?,?,?,?,'PENDING',?)", id, student, device.getId(), input.getDate(), slot,
                    input.getPurpose().trim(),now);
            created.add(records.one(false,id));
        }
        return created;
    }
    private void lockStudent(String id) {
        jdbc.queryForObject("SELECT id FROM sys_user WHERE id=? FOR UPDATE", String.class,id);
    }
    private void validate(DeviceData device, String student, LocalDate date, String slot, String exclude, LocalDateTime now) {
        checkDevice(device);
        if (date.isBefore(now.toLocalDate()) || !date.isBefore(now.toLocalDate().plusDays(AvailabilityService.WINDOW_DAYS)) ||
                !window(date,slot).start.isAfter(now)) throw conflict("该时段已开始或尚未开放预约");
        if (jdbc.queryForObject("SELECT COUNT(*) FROM lab_schedule_block WHERE laboratory_id=? AND booking_date=? AND slot_id=?",
                Integer.class,device.getLaboratoryId(),date,slot)>0) throw conflict("该时段已安排课程或闭馆");
        List<String> active = jdbc.queryForList("SELECT device_id FROM reservation WHERE booking_date=? AND slot_id=? AND id<>?" +
                " AND status IN ('PENDING','APPROVED','IN_USE') AND (device_id=? OR applicant_id=?)",
                String.class,date,slot,exclude,device.getId(),student);
        if (active.contains(device.getId())) throw conflict("该设备时段已被预约");
        if (!active.isEmpty()) throw conflict("您在该时段已有其他预约");
    }
    private void checkDevice(DeviceData device) {
        if (device.isStored()) throw conflict("设备已收纳，无法预约或签到");
        if (device.getStatus()!=DeviceData.Status.AVAILABLE) throw conflict("设备当前不可用");
    }
    public Map<String,Object> review(String id, String admin, boolean approve, String note) {
        DeviceData device = records.lockDevice(records.deviceOf(false,id));
        String student = jdbc.queryForObject("SELECT applicant_id FROM reservation WHERE id=?",String.class,id);
        lockStudent(student);
        Map<String,Object> row = locked(id);
        requireStatus(row,"PENDING");
        if (approve) validate(device,student,date(row),row.get("slot_id").toString(),id,LocalDateTime.now(clock));
        jdbc.update("UPDATE reservation SET status=?,reviewer_id=?,review_note=? WHERE id=?",
                approve ? "APPROVED" : "REJECTED",admin,note,id);
        return records.one(false,id);
    }
    private Map<String,Object> locked(String id) {
        return jdbc.queryForMap("SELECT applicant_id,booking_date,slot_id,status FROM reservation WHERE id=? FOR UPDATE",id);
    }
    private LocalDate date(Map<String,Object> row) { return LocalDate.parse(row.get("booking_date").toString()); }
    private void requireStatus(Map<String,Object> row,String status) {
        if (!status.equals(row.get("status"))) throw conflict("预约当前状态不允许此操作");
    }
    public Map<String,Object> studentAction(String id, String student, boolean checkIn) {
        DeviceData device = records.lockDevice(records.deviceOf(false,id));
        Map<String,Object> row = locked(id);
        if (!student.equals(row.get("applicant_id"))) throw new BizException(HttpStatus.FORBIDDEN,"只能操作本人的预约");
        Window time = window(date(row),row.get("slot_id").toString());
        LocalDateTime now = LocalDateTime.now(clock);
        if (checkIn) {
            requireStatus(row,"APPROVED");
            checkDevice(device);
            if (now.isBefore(time.start.minusMinutes(policy.getEarlyCheckInMinutes())) ||
                    now.isAfter(time.start.plusMinutes(policy.getLateCheckInMinutes())) || !now.isBefore(time.end)) {
                throw conflict("当前不在签到时间窗内");
            }
            // checked_in_at stores whole seconds. MySQL would round a fractional value into the future.
            jdbc.update("UPDATE reservation SET status='IN_USE',checked_in_at=? WHERE id=?",now.withNano(0),id);
        } else {
            if (!"PENDING".equals(row.get("status"))) {
                requireStatus(row,"APPROVED");
                if (now.isAfter(time.start.minusMinutes(policy.getCancellationMinutes()))) throw conflict("已超过取消时限");
            }
            jdbc.update("UPDATE reservation SET status='CANCELLED',cancel_reason='学生主动取消' WHERE id=?",id);
        }
        return records.one(false,id);
    }
}
