package cn.labreserve.mapper;

import cn.labreserve.dto.DeviceData;
import com.baomidou.mybatisplus.core.metadata.IPage;
import org.apache.ibatis.annotations.*;
import java.util.List;

public interface DeviceMapper {
    List<DeviceData> list(@Param("lab") String laboratoryId, @Param("placedOnly") boolean placedOnly);
    IPage<DeviceData> page(IPage<DeviceData> page, @Param("lab") String laboratoryId,
                           @Param("status") DeviceData.Status status, @Param("keyword") String keyword);
    DeviceData get(String id);
    int insert(DeviceData device);
    int update(DeviceData device);

    @Update("UPDATE device SET deleted=1 WHERE id=#{id} AND deleted=0")
    int delete(String id);

    @Select("SELECT COUNT(*) FROM device WHERE id=#{id}")
    int usedId(String id);

    @Select("SELECT id FROM device WHERE code=#{code}")
    String codeOwner(String code);

    @Select("SELECT EXISTS(SELECT 1 FROM reservation WHERE device_id=#{id} AND status IN ('PENDING','APPROVED','IN_USE'))")
    boolean hasActiveReservation(String id);

    @Select("SELECT EXISTS(SELECT 1 FROM repair_ticket WHERE device_id=#{id} AND status IN ('OPEN','IN_PROGRESS'))")
    boolean hasOpenTicket(String id);

    @Select("SELECT EXISTS(SELECT 1 FROM repair_ticket WHERE device_id=#{id} AND status='IN_PROGRESS')")
    boolean underRepair(String id);
}
