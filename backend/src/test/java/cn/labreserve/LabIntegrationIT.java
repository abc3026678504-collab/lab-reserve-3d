package cn.labreserve;

import cn.labreserve.common.exception.BizException;
import cn.labreserve.dto.DeviceData;
import cn.labreserve.dto.LayoutEdition;
import cn.labreserve.service.AvailabilityService;
import cn.labreserve.service.DeviceCatalog;
import cn.labreserve.service.LayoutService;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.transaction.annotation.Transactional;

import java.time.*;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.*;

@SpringBootTest
@ActiveProfiles("integration")
@Transactional
class LabIntegrationIT {
    private static final String LAB = "lab-a201";
    private static final String PRINTER = "dev-a201-p01";
    @Autowired private LayoutService layouts;
    @Autowired private DeviceCatalog devices;
    @Autowired private JdbcTemplate jdbc;

    @Test
    void draftSurvivesCatalogChangeAndRequiresCurrentRevisionToPublish() {
        LayoutEdition edition = layouts.edition(LAB);
        DeviceData template = devices.require(PRINTER);
        String id = UUID.randomUUID().toString();
        template.setId(id);
        template.setCode("TEST-" + id);
        template.setName("草稿设备");
        LayoutEdition.Room room = edition.getPublished();
        room.getDevices().add(template);
        LayoutEdition.Save save = new LayoutEdition.Save();
        save.setRoom(room);
        save.setRevision(edition.getRevision());
        save.setPublish(false);
        int draftRevision = layouts.save(LAB, save);
        assertFalse(layouts.published(LAB).getDevices().stream().anyMatch(d -> id.equals(d.getId())));

        DeviceData.StatusChange change = new DeviceData.StatusChange();
        change.setStatus(DeviceData.Status.MAINTENANCE);
        change.setStatusNote("校准");
        layouts.status(PRINTER, change);
        save.setPublish(true);
        save.setRevision(draftRevision);
        assertThrows(BizException.class, () -> layouts.save(LAB, save));
        LayoutEdition latest = layouts.edition(LAB);
        save.setRoom(latest.getDraft());
        save.setRevision(latest.getRevision());
        layouts.save(LAB, save);
        assertEquals("草稿设备", devices.require(id).getName());
        assertEquals(DeviceData.Status.MAINTENANCE, devices.require(PRINTER).getStatus());
        assertNull(layouts.edition(LAB).getDraft());
    }

    @Test
    void unfinishedWorkProtectsDevicesAndFailedWritesDoNotAdvanceRevision() {
        LayoutEdition edition = layouts.edition(LAB);
        LayoutEdition.Save save = new LayoutEdition.Save();
        save.setRevision(edition.getRevision());
        save.setRoom(edition.getPublished());
        save.setPublish(true);
        save.getRoom().getStored().add(PRINTER);
        assertTrue(assertThrows(BizException.class, () -> layouts.save(LAB, save)).getMessage().contains("预约"));
        assertTrue(assertThrows(BizException.class, () -> layouts.delete("dev-a201-p03")).getMessage().contains("报修"));
        assertEquals(edition.getRevision(), layouts.edition(LAB).getRevision());
        assertFalse(devices.require(PRINTER).isStored());
    }

    @Test
    void slotColorAndDetailAgreeAcrossCourseAndEndTimeBoundaries() {
        LocalDate date = jdbc.queryForObject("SELECT booking_date FROM reservation WHERE id='r-1001'",
                java.sql.Date.class).toLocalDate();
        LocalTime end = LocalTime.NOON;
        AvailabilityService before = at(date, end.minusNanos(1));
        assertEquals("IN_USE", before.occupancy(LAB, date, "slot-2").get(PRINTER));
        jdbc.update("INSERT INTO lab_schedule_block (laboratory_id,booking_date,slot_id,reason) VALUES (?,?,?,?)",
                LAB, java.sql.Date.valueOf(date), "slot-2", "实验课");
        assertEquals("实验课", before.deviceDay(PRINTER, date).getSlots().get(1).getNote());
        assertEquals("UNAVAILABLE", before.occupancy(LAB, date, "slot-2").get(PRINTER));
        AvailabilityService after = at(date, end);
        assertEquals("已过时段", after.deviceDay(PRINTER, date).getSlots().get(1).getNote());
        assertEquals("设备维护中", after.deviceDay("dev-a201-p03", date).getSlots().get(1).getNote());
    }

    private AvailabilityService at(LocalDate day, LocalTime time) {
        ZoneId zone = ZoneId.of("Asia/Shanghai");
        Clock clock = Clock.fixed(day.atTime(time).atZone(zone).toInstant(), zone);
        return new AvailabilityService(jdbc, clock, devices);
    }
}
