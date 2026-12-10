package cn.labreserve.service;

import cn.labreserve.dto.DeviceData;
import cn.labreserve.dto.WorkflowRequests.*;
import lombok.RequiredArgsConstructor;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.*;
import java.time.*;
import java.util.*;
import static cn.labreserve.service.DeviceCatalog.conflict;

@Service
@RequiredArgsConstructor
@Transactional(isolation=Isolation.READ_COMMITTED)
public class RepairService {
    private final WorkflowRecords records;
    private final JdbcTemplate jdbc;
    private final Clock clock;
    private final BookingPolicy policy;
    private final LayoutService layouts;
    private final AttachmentService files;

    public Map<String,Object> create(String user,Ticket input) {
        DeviceData device = records.lockDevice(input.getDeviceId());
        input.getAttachments().forEach(files::requireUploaded);
        String id = UUID.randomUUID().toString();
        LocalDateTime now = LocalDateTime.now(clock);
        jdbc.update("INSERT INTO repair_ticket(id,device_id,reporter_id,title,description,severity,status,attachments_json," +
                "affected_reservation_ids,created_at,updated_at) VALUES(?,?,?,?,?,?,'OPEN',?,'[]',?,?)",
                id,device.getId(),user,input.getTitle().trim(),input.getDescription().trim(),input.getSeverity().name(),
                records.encode(input.getAttachments()),now,now);
        event(id,now,"提交报修",null);
        return records.one(true,id);
    }
    public Map<String,Object> handle(String id,String admin,TicketStatus next,Handling input) {
        String device = records.deviceOf(true,id);
        records.lockDevice(device);
        String before = jdbc.queryForObject("SELECT status FROM repair_ticket WHERE id=? FOR UPDATE",String.class,id);
        LocalDateTime now = LocalDateTime.now(clock);
        String label;
        switch (next) {
            case IN_PROGRESS:
                require(before,"OPEN");
                confirm(id,device,admin,now,input.getStrategy());
                label="确认故障，开始维修";
                break;
            case RESOLVED:
                require(before,"IN_PROGRESS");
                label="维修完成";
                break;
            case CLOSED:
                if (!"OPEN".equals(before)) require(before,"RESOLVED");
                label="关闭工单";
                break;
            default: throw new IllegalArgumentException("未知工单操作");
        }
        jdbc.update("UPDATE repair_ticket SET status=?,updated_at=? WHERE id=?",next.name(),now,id);
        if (next==TicketStatus.RESOLVED && jdbc.queryForObject("SELECT COUNT(*) FROM repair_ticket WHERE device_id=?" +
                " AND status='IN_PROGRESS'",Integer.class,device)==0) changeStatus(device,DeviceData.Status.AVAILABLE,null);
        event(id,now,label,input.getNote());
        return records.one(true,id);
    }
    private void confirm(String ticket,String device,String admin,LocalDateTime now,Strategy strategy) {
        changeStatus(device,DeviceData.Status.MAINTENANCE,"维修工单 "+ticket);
        // 包含已开始但尚在签到窗内的批准预约，维护后不能再签到。
        List<String> ids = jdbc.queryForList("SELECT r.id FROM reservation r JOIN time_slot s ON s.id=r.slot_id" +
                " WHERE r.device_id=? AND r.status IN ('PENDING','APPROVED') AND TIMESTAMP(r.booking_date,s.end_time)>?" +
                " AND (TIMESTAMP(r.booking_date,s.start_time)>? OR (r.status='APPROVED' AND TIMESTAMP(r.booking_date,s.start_time)>=?))" +
                " ORDER BY r.id FOR UPDATE OF r",String.class,device,now,now,now.minusMinutes(policy.getLateCheckInMinutes()));
        boolean cancel = strategy==Strategy.CANCEL;
        String reason="设备转入维修，工单 "+ticket+"，管理员已"+(cancel ? "取消" : "拒绝")+"该预约";
        for (String id : ids) jdbc.update("UPDATE reservation SET status=?,reviewer_id=?,review_note=?,cancel_reason=? WHERE id=?",
                cancel ? "CANCELLED" : "REJECTED",admin,reason,cancel ? reason : null,id);
        jdbc.update("UPDATE repair_ticket SET affected_reservation_ids=? WHERE id=?",records.encode(ids),ticket);
    }
    private void changeStatus(String device,DeviceData.Status status,String reason) {
        DeviceData.StatusChange input=new DeviceData.StatusChange();
        input.setStatus(status);
        input.setStatusNote(reason);
        layouts.status(device,input);
    }
    private void require(String actual,String expected) {
        if (!expected.equals(actual)) throw conflict("工单当前状态不允许此操作");
    }
    private void event(String id,LocalDateTime at,String label,String note) {
        jdbc.update("INSERT INTO repair_timeline(ticket_id,event_at,label,note) VALUES(?,?,?,?)",id,at,label,note);
    }
}
