package cn.labreserve;

import cn.labreserve.common.exception.BizException;
import cn.labreserve.dto.WorkflowRequests.Booking;
import cn.labreserve.dto.WorkflowRequests.*;
import cn.labreserve.dto.DeviceData;
import cn.labreserve.service.*;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.transaction.annotation.Transactional;
import java.time.*;
import java.util.Collections;
import java.util.Map;
import java.util.UUID;
import static org.junit.jupiter.api.Assertions.*;

@SpringBootTest
@ActiveProfiles("integration")
@Transactional
class WorkflowIntegrationIT {
    private static final String STUDENT="stu-demo-01", DEVICE="dev-a201-p01";
    private final LocalDate date=LocalDate.of(2035,5,7);
    private final ZoneId zone=ZoneId.of("Asia/Shanghai");
    @Autowired JdbcTemplate jdbc;
    @Autowired WorkflowRecords records;
    @Autowired BookingPolicy policy;
    @Autowired LayoutService layouts;
    @Autowired DeviceCatalog devices;
    @Autowired DashboardService dashboard;
    @Autowired RepairService repairs;

    private DeviceData newDevice(boolean stored) {
        DeviceData device=devices.require(DEVICE);
        device.setId(UUID.randomUUID().toString());
        device.setCode(device.getId());
        device.setStored(stored);
        return layouts.create(device);
    }
    @Test void storedDeviceRetainsRunningStateButCannotAddCapacityOrAcceptBookings() {
        DashboardService.Summary before=dashboard.summary();
        DeviceData stored=newDevice(true);
        DashboardService.Summary after=dashboard.summary();
        assertEquals(before.getUtilization(),after.getUtilization());
        assertEquals(before.getDeviceStatus().get("DISABLED")+1,after.getDeviceStatus().get("DISABLED").intValue());
        assertEquals(DeviceData.Status.AVAILABLE,devices.require(stored.getId()).getStatus());
        Booking input=new Booking();
        input.setDeviceId(stored.getId());
        input.setDate(date);
        input.setSlotIds(Collections.singletonList("slot-2"));
        input.setPurpose("收纳设备");
        assertThrows(BizException.class,()->bookings("09:00").create(STUDENT,input));
    }
    @Test void repairRetainsAffectedBookingAndWaitsForLastTicketBeforeRestoringDevice() {
        DeviceData device=newDevice(false);
        Ticket input=new Ticket();
        input.setDeviceId(device.getId());
        input.setSeverity(Severity.MEDIUM);
        input.setTitle("读数异常");
        input.setDescription("开机后读数跳变");
        String first=repairs.create(STUDENT,input).get("id").toString();
        String second=repairs.create(STUDENT,input).get("id").toString();
        assertEquals(DeviceData.Status.AVAILABLE,devices.require(device.getId()).getStatus());
        jdbc.update("INSERT INTO reservation(id,applicant_id,device_id,booking_date,slot_id,purpose,status)" +
                " VALUES('affected',?,?,CURRENT_DATE()+INTERVAL 1 DAY,'slot-2','测试','APPROVED')",STUDENT,device.getId());
        Handling handling=new Handling();
        Map<String,Object> confirmed=repairs.handle(first,"adm-demo-01",TicketStatus.IN_PROGRESS,handling);
        assertEquals(Collections.singletonList("affected"),confirmed.get("affectedReservationIds"));
        assertEquals("CANCELLED",state("affected"));
        repairs.handle(second,"adm-demo-01",TicketStatus.IN_PROGRESS,handling);
        repairs.handle(first,"adm-demo-01",TicketStatus.RESOLVED,handling);
        assertEquals(DeviceData.Status.MAINTENANCE,devices.require(device.getId()).getStatus());
        repairs.handle(second,"adm-demo-01",TicketStatus.RESOLVED,handling);
        assertEquals(DeviceData.Status.AVAILABLE,devices.require(device.getId()).getStatus());
    }

    private Clock at(String time) { return Clock.fixed(date.atTime(LocalTime.parse(time)).atZone(zone).toInstant(),zone); }
    private ReservationService bookings(String time) { return new ReservationService(records,jdbc,at(time),policy); }
    private void fixture(String id,String slot,String status) {
        jdbc.update("INSERT INTO reservation(id,applicant_id,device_id,booking_date,slot_id,purpose,status)" +
                " VALUES(?,?,?,?,?,'时段边界验证',?)",id,STUDENT,DEVICE,date,slot,status);
    }
    private String state(String id) {
        return jdbc.queryForObject("SELECT status FROM reservation WHERE id=?",String.class,id);
    }
    @Test void cancellationThresholdIncludesThirtyMinutes() {
        fixture("boundary","slot-2","APPROVED");
        assertThrows(BizException.class,()->bookings("09:30:01").studentAction("boundary",STUDENT,false));
        bookings("09:30:00").studentAction("boundary",STUDENT,false);
        assertEquals("CANCELLED",state("boundary"));
    }
    @Test void bothEndsOfCheckInWindowAreInclusive() {
        for (String time:new String[]{"09:45:00","10:15:00"}) {
            fixture(time,"slot-2","APPROVED");
            assertThrows(BizException.class,()->bookings("09:44:59").studentAction(time,STUDENT,true));
            assertThrows(BizException.class,()->bookings("10:15:01").studentAction(time,STUDENT,true));
            bookings(time).studentAction(time,STUDENT,true);
            assertEquals("IN_USE",state(time));
        }
    }

    @Test void earlyCheckInImmediatelyAppearsOnDashboard() {
        String time = "09:55:00.800";
        DashboardService current = new DashboardService(jdbc, at(time), records);
        fixture("early-checkin", "slot-2", "APPROVED");
        int before = current.summary().getInUseNow();
        bookings(time).studentAction("early-checkin", STUDENT, true);
        assertEquals(before + 1, current.summary().getInUseNow());
    }

    @Test void maintenanceReplaysSafelyAndPreservesHistory() {
        fixture("pending","slot-2","PENDING");
        fixture("approved","slot-2","APPROVED");
        fixture("in-use","slot-2","IN_USE");
        advance("09:59:59");
        assertEquals("PENDING",state("pending"));
        advance("10:00:00");
        assertEquals("EXPIRED",state("pending"));
        advance("10:15:00");
        assertEquals("APPROVED",state("approved"));
        advance("10:15:01");
        assertEquals("EXPIRED",state("approved"));
        advance("11:59:59");
        assertEquals("IN_USE",state("in-use"));
        advance("12:00:00");
        assertEquals("COMPLETED",state("in-use"));
        assertEquals(0,advance("12:00:00"));
        assertTrue(jdbc.queryForObject("SELECT review_note FROM reservation WHERE id='approved'",String.class).contains("签到"));
    }
    private int advance(String time) { return new ReservationMaintenance(jdbc,at(time),policy).advance(); }

    @Test void bookingRejectsBothConflictsThenProgressesFromApprovalToCompletion() {
        Booking input = new Booking();
        input.setDeviceId(DEVICE);
        input.setDate(date);
        input.setSlotIds(Collections.singletonList("slot-2"));
        input.setPurpose("设备操作验收");
        ReservationService morning = bookings("09:00");
        String id = morning.create(STUDENT, input).get(0).get("id").toString();
        assertEquals("PENDING", state(id));
        assertEquals("该设备时段已被预约", assertThrows(BizException.class,
                () -> morning.create("stu-demo-02", input)).getMessage());
        input.setDeviceId(newDevice(false).getId());
        assertEquals("您在该时段已有其他预约", assertThrows(BizException.class,
                () -> morning.create(STUDENT, input)).getMessage());
        morning.review(id, "adm-demo-01", true, null);
        assertEquals("APPROVED", state(id));
        bookings("10:00").studentAction(id, STUDENT, true);
        assertEquals("IN_USE", state(id));
        advance("12:00");
        assertEquals("COMPLETED", state(id));
    }

    @Test void bookingClosesAtStartAndApprovalRechecksNewBlocks() {
        Booking input=new Booking();
        input.setDeviceId(DEVICE);
        input.setDate(date);
        input.setSlotIds(Collections.singletonList("slot-2"));
        input.setPurpose("边界验证");
        assertThrows(BizException.class,()->bookings("10:00:00").create(STUDENT,input));
        String id=bookings("09:59:59").create(STUDENT,input).get(0).get("id").toString();
        jdbc.update("INSERT INTO lab_schedule_block VALUES(?,?,?,?)","lab-a201",date,"slot-2","新增课程");
        assertThrows(BizException.class,()->bookings("09:59:59").review(id,"adm-demo-01",true,null));
        assertEquals("PENDING",state(id));
    }
}
