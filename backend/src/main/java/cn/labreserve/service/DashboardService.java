package cn.labreserve.service;

import lombok.*;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import java.time.*;
import java.util.*;

@Service
@RequiredArgsConstructor
public class DashboardService {
    private final JdbcTemplate jdbc;
    private final Clock clock;

    @Data public static class Lab {
        private String laboratoryId;
        private String name;
        private int deviceCount;
        private int reserved;
        private int capacity;
        private Map<String,Integer> status = emptyDistribution();
    }
    @Value public static class Utilization { int reserved; int capacity; double rate; }
    @Value public static class Repairs { int open; int inProgress; }
    @Value public static class Summary {
        LocalDate date;
        Utilization utilization;
        int pendingReservations;
        Repairs activeRepairs;
        Map<String,Integer> deviceStatus;
        int inUseNow;
        List<Lab> labs;
    }
    private static Map<String,Integer> emptyDistribution() {
        Map<String,Integer> counts = new LinkedHashMap<>();
        for (String key: Arrays.asList("AVAILABLE","MAINTENANCE","DISABLED")) counts.put(key,0);
        return counts;
    }
    @Transactional(readOnly=true)
    public Summary summary() {
        LocalDateTime now=LocalDateTime.now(clock);
        LocalDate today=now.toLocalDate();
        int slots=jdbc.queryForObject("SELECT COUNT(*) FROM time_slot",Integer.class);
        List<Lab> labs=jdbc.query("SELECT l.id,CONCAT(l.name,' ',l.room) name,COUNT(d.id) device_count," +
                "COUNT(CASE WHEN d.`stored`=0 AND d.status='AVAILABLE' THEN 1 END) available," +
                "COUNT(CASE WHEN d.`stored`=0 AND d.status='MAINTENANCE' THEN 1 END) maintenance," +
                "COUNT(CASE WHEN d.`stored`=1 OR d.status='DISABLED' THEN 1 END) disabled," +
                "COALESCE(SUM(CASE WHEN d.`stored`=0 AND d.status='AVAILABLE' THEN busy.n ELSE 0 END),0) reserved" +
                " FROM laboratory l LEFT JOIN device d ON d.laboratory_id=l.id AND d.deleted=0" +
                " LEFT JOIN (SELECT device_id,COUNT(DISTINCT slot_id) n FROM reservation WHERE booking_date=?" +
                " AND status IN ('APPROVED','IN_USE','COMPLETED') GROUP BY device_id) busy ON busy.device_id=d.id" +
                " GROUP BY l.id,l.name,l.room ORDER BY l.room,l.id",(rs,i)->{
            Lab lab=new Lab();
            lab.setLaboratoryId(rs.getString("id"));
            lab.setName(rs.getString("name"));
            lab.setDeviceCount(rs.getInt("device_count"));
            lab.setCapacity(rs.getInt("available")*slots);
            lab.setReserved(rs.getInt("reserved"));
            for (String key:lab.status.keySet()) lab.status.put(key,rs.getInt(key));
            return lab;
        },today);
        int reserved=0,capacity=0;
        Map<String,Integer> counts=emptyDistribution();
        for (Lab lab:labs) {
            reserved+=lab.reserved;
            capacity+=lab.capacity;
            lab.status.forEach((key,value)->counts.merge(key,value,Integer::sum));
        }
        int pending=jdbc.queryForObject("SELECT COUNT(*) FROM reservation WHERE status='PENDING'",Integer.class);
        int inUse=jdbc.queryForObject("SELECT COUNT(*) FROM reservation r JOIN time_slot s ON r.slot_id=s.id" +
                " WHERE r.status='IN_USE' AND r.booking_date=? AND COALESCE(r.checked_in_at,TIMESTAMP(r.booking_date,s.start_time))<=?" +
                " AND TIMESTAMP(r.booking_date,s.end_time)>?",Integer.class,today,now,now);
        Repairs repairs=jdbc.queryForObject("SELECT COUNT(CASE WHEN status='OPEN' THEN 1 END)," +
                "COUNT(CASE WHEN status='IN_PROGRESS' THEN 1 END) FROM repair_ticket",(rs,i)->new Repairs(rs.getInt(1),rs.getInt(2)));
        return new Summary(today,new Utilization(reserved,capacity,capacity==0 ? 0d : (double)reserved/capacity),
                pending,repairs,counts,inUse,labs);
    }
}
