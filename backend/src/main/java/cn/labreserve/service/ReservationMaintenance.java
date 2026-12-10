package cn.labreserve.service;

import lombok.RequiredArgsConstructor;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import java.time.*;
import java.util.*;

@Service
@RequiredArgsConstructor
public class ReservationMaintenance {
    private final JdbcTemplate jdbc;
    private final Clock clock;
    private final BookingPolicy policy;

    // 按主键短事务更新，重复扫描或与人工操作交错时只推进仍处于原状态的记录。
    public int advance() {
        LocalDateTime now = LocalDateTime.now(clock);
        List<Map<String,Object>> due = jdbc.queryForList("SELECT r.id,r.status FROM reservation r JOIN time_slot s ON s.id=r.slot_id" +
                " WHERE r.booking_date<=? AND ((r.status='PENDING' AND TIMESTAMP(r.booking_date,s.start_time)<=?)" +
                " OR (r.status='APPROVED' AND (TIMESTAMP(r.booking_date,s.start_time)<? OR TIMESTAMP(r.booking_date,s.end_time)<=?))" +
                " OR (r.status='IN_USE' AND TIMESTAMP(r.booking_date,s.end_time)<=?))",
                now.toLocalDate(), now, now.minusMinutes(policy.getLateCheckInMinutes()), now, now);
        int changed = 0;
        for (Map<String,Object> row : due) {
            String before = row.get("status").toString();
            boolean used = "IN_USE".equals(before);
            String reason = used ? "系统：使用时段已结束" : ("PENDING".equals(before) ? "系统：时段开始前未获批准" : "系统：超过签到截止时间");
            changed += jdbc.update("UPDATE reservation SET status=?,review_note=CONCAT_WS(' · ',NULLIF(LEFT(review_note,460),''),?)" +
                    " WHERE id=? AND status=?", used ? "COMPLETED" : "EXPIRED", reason, row.get("id"), before);
        }
        return changed;
    }
}
