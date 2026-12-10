package cn.labreserve.service;

import cn.labreserve.common.exception.BizException;
import cn.labreserve.dto.DeviceData;
import cn.labreserve.dto.WorkflowRequests.Listing;
import com.baomidou.mybatisplus.extension.plugins.pagination.Page;
import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.core.namedparam.*;
import org.springframework.stereotype.Service;
import java.time.Clock;
import java.time.LocalDateTime;
import org.springframework.transaction.annotation.Transactional;
import java.util.*;

@Service
@RequiredArgsConstructor
public class WorkflowRecords {
    private final JdbcTemplate jdbc;
    private final NamedParameterJdbcTemplate named;
    private final DeviceCatalog devices;
    private final ObjectMapper json;
    private final Clock clock;

    // 看板和使用中清单在同一时刻截止，包括定时任务尚未归档的那一分钟。
    private static final String IN_USE_NOW = "r.status='IN_USE' AND r.booking_date=DATE(:now)" +
            " AND COALESCE(r.checked_in_at,TIMESTAMP(r.booking_date,s.start_time))<=:now" +
            " AND TIMESTAMP(r.booking_date,s.end_time)>:now";

    int countInUseNow(LocalDateTime now) {
        return named.queryForObject("SELECT COUNT(*) FROM reservation r JOIN time_slot s ON s.id=r.slot_id WHERE " +
                IN_USE_NOW, new MapSqlParameterSource("now", now), Integer.class);
    }

    // 所有影响预约与维修的写入先锁定实验室，与布局发布使用同一行锁。
    DeviceData lockDevice(String id) {
        String lab = devices.require(id).getLaboratoryId();
        jdbc.queryForObject("SELECT laboratory_id FROM lab_layout_edition WHERE laboratory_id=? FOR UPDATE", String.class, lab);
        return devices.require(id);
    }
    String deviceOf(boolean ticket, String id) {
        String table = ticket ? "repair_ticket" : "reservation";
        List<String> ids = jdbc.queryForList("SELECT device_id FROM " + table + " WHERE id=?", String.class, id);
        if (ids.isEmpty()) throw new BizException(HttpStatus.NOT_FOUND, ticket ? "工单不存在" : "预约不存在");
        return ids.get(0);
    }

    private static final String BOOKING = "r.id,r.device_id deviceId,r.applicant_id applicantId,u.name applicantName," +
            "DATE_FORMAT(r.booking_date,'%Y-%m-%d') date,r.slot_id slotId,r.purpose,r.status,r.reviewer_id reviewerId," +
            "r.review_note reviewNote,r.cancel_reason cancelReason,DATE_FORMAT(r.checked_in_at,'%Y-%m-%d %H:%i') checkedInAt";
    private static final String TICKET = "r.id,r.device_id deviceId,r.reporter_id reporterId,u.name reporterName,r.title," +
            "r.description,r.severity,r.status,r.attachments_json attachments,r.affected_reservation_ids affectedReservationIds," +
            "DATE_FORMAT(r.updated_at,'%Y-%m-%d %H:%i') updatedAt";
    private static String source(boolean ticket) {
        return (ticket ? " FROM repair_ticket r JOIN sys_user u ON u.id=r.reporter_id" :
                " FROM reservation r JOIN sys_user u ON u.id=r.applicant_id JOIN time_slot s ON s.id=r.slot_id") +
                " JOIN device d ON d.id=r.device_id JOIN laboratory l ON l.id=d.laboratory_id";
    }
    private static String projection(boolean ticket) {
        return "SELECT " + (ticket ? TICKET : BOOKING + ",TIME_FORMAT(s.start_time,'%H:%i') startTime,TIME_FORMAT(s.end_time,'%H:%i') endTime") +
                ",d.name deviceName,d.code deviceCode,d.laboratory_id laboratoryId,l.name laboratoryName,l.room laboratoryRoom," +
                "d.deleted deviceDeleted,d.status deviceStatus,d.`stored` deviceStored,DATE_FORMAT(r.created_at,'%Y-%m-%d %H:%i') createdAt";
    }
    @Transactional(readOnly=true)
    public Page<Map<String,Object>> page(boolean ticket, String owner, Enum<?> status, Listing<?> options) {
        MapSqlParameterSource args = new MapSqlParameterSource();
        StringBuilder sql = new StringBuilder(source(ticket)).append(" WHERE 1=1");
        if (owner != null) {
            sql.append(" AND u.id=:owner");
            args.addValue("owner", owner);
        }
        if (status != null) {
            sql.append(" AND r.status=:status");
            args.addValue("status", status.name());
        }
        if (!ticket && options.isInUseNow()) {
            sql.append(" AND ").append(IN_USE_NOW);
            args.addValue("now", LocalDateTime.now(clock));
        }
        if (options.getStatuses() != null && !options.getStatuses().isEmpty()) {
            sql.append(" AND r.status IN (:states)");
            args.addValue("states", options.getStatuses().stream().map(Enum::name).collect(java.util.stream.Collectors.toList()));
        }
        if (options.getKeyword() != null && !options.getKeyword().trim().isEmpty()) {
            sql.append(" AND LOCATE(:term,CONCAT_WS(' ',r.id,d.name,d.code,u.name,")
                    .append(ticket ? "r.title,r.description" : "r.purpose").append("))>0");
            args.addValue("term", options.getKeyword().trim());
        }
        long count = named.queryForObject("SELECT COUNT(*)" + sql, args, Long.class);
        Page<Map<String,Object>> page = new Page<>(options.getPage(), options.getSize(), count);
        args.addValue("offset", page.offset()).addValue("size", options.getSize());
        List<Map<String,Object>> rows = named.queryForList(projection(ticket) + sql +
                " ORDER BY r.created_at DESC,r.id DESC LIMIT :size OFFSET :offset", args);
        if (ticket) decorateTickets(rows);
        page.setRecords(rows);
        return page;
    }

    Map<String,Object> one(boolean ticket, String id) {
        Map<String,Object> row = jdbc.queryForMap(projection(ticket) + source(ticket) + " WHERE r.id=?", id);
        if (ticket) decorateTickets(Collections.singletonList(row));
        return row;
    }
    private void decorateTickets(List<Map<String,Object>> rows) {
        if (rows.isEmpty()) return;
        Map<String,List<Map<String,Object>>> events = new HashMap<>();
        for (Map<String,Object> row : rows) {
            for (String field : Arrays.asList("attachments","affectedReservationIds")) {
                try {
                    row.put(field, json.readValue(row.get(field).toString(), new TypeReference<List<String>>() {}));
                } catch (java.io.IOException ex) { throw new IllegalStateException("工单关联数据格式错误", ex); }
            }
            List<Map<String,Object>> timeline = new ArrayList<>();
            events.put(row.get("id").toString(), timeline);
            row.put("timeline", timeline);
        }
        List<Map<String,Object>> history = named.queryForList("SELECT ticket_id,DATE_FORMAT(event_at,'%Y-%m-%d %H:%i') AS at," +
                "label,note FROM repair_timeline WHERE ticket_id IN (:ids) ORDER BY event_at,id",
                Collections.singletonMap("ids", events.keySet()));
        for (Map<String,Object> event : history) events.get(event.remove("ticket_id")).add(event);
    }
    String encode(List<String> values) {
        try { return json.writeValueAsString(values); }
        catch (java.io.IOException ex) { throw new IllegalStateException(ex); }
    }
}
