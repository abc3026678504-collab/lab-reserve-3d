package cn.labreserve.service;

import cn.labreserve.common.exception.BizException;
import cn.labreserve.dto.DeviceData;
import cn.labreserve.dto.LayoutEdition.Layout;
import cn.labreserve.mapper.DeviceMapper;
import com.baomidou.mybatisplus.core.metadata.IPage;
import com.baomidou.mybatisplus.extension.plugins.pagination.Page;
import lombok.RequiredArgsConstructor;
import org.springframework.dao.DuplicateKeyException;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.util.StringUtils;
import java.util.List;

@Service
@RequiredArgsConstructor
public class DeviceCatalog {
    private final DeviceMapper mapper;

    public DeviceData require(String id) {
        DeviceData device = mapper.get(id);
        if (device == null) throw new BizException(HttpStatus.NOT_FOUND, "设备不存在");
        return device;
    }

    public List<DeviceData> list(String lab, boolean placedOnly) {
        return mapper.list(lab, placedOnly);
    }

    public IPage<DeviceData> page(long page, long size, String lab, DeviceData.Status status, String keyword) {
        return mapper.page(new Page<>(page, size), lab, status, keyword == null ? null : keyword.trim());
    }

    public void checkIdentity(DeviceData device, boolean isNew) {
        if (isNew && mapper.usedId(device.getId()) != 0) throw conflict("设备标识已被使用");
        String owner = mapper.codeOwner(device.getCode());
        if (owner != null && !owner.equals(device.getId())) throw conflict("设备编号已被使用");
    }

    public void checkRemovable(String id) {
        if (mapper.hasActiveReservation(id)) throw conflict("设备有关联的未完成预约，暂时无法收纳或删除");
        if (mapper.hasOpenTicket(id)) throw conflict("设备有未结报修工单，暂时无法收纳或删除");
    }

    public void validate(DeviceData device, Layout room) {
        DeviceData.Position p = device.getPosition();
        if (!room.getLaboratoryId().equals(device.getLaboratoryId())) throw invalid("设备所属实验室不符");
        if (!inside(p.getX(), p.getZ(), room) || !Double.isFinite(p.getY()) || !Double.isFinite(p.getRotationY())) {
            throw invalid("设备坐标超出实验室范围或角度无效");
        }
        if (device.getStatus() != DeviceData.Status.AVAILABLE && !StringUtils.hasText(device.getStatusNote())) {
            throw invalid("请填写维护或停用原因");
        }
    }

    static boolean inside(double x, double z, Layout room) {
        return Math.abs(x) <= room.getWidth() / 2 && Math.abs(z) <= room.getDepth() / 2;
    }

    public void write(DeviceData device, boolean isNew) {
        if (!isNew && device.getStatus() != DeviceData.Status.MAINTENANCE && mapper.underRepair(device.getId())) {
            throw conflict("设备仍有维修中的工单，请先完成维修");
        }
        try {
            if (isNew) mapper.insert(device);
            else mapper.update(device);
        } catch (DuplicateKeyException ex) {
            if (isNew && mapper.usedId(device.getId()) != 0) throw conflict("设备标识已被使用");
            throw conflict("设备编号已被使用");
        }
    }

    public void delete(String id) {
        checkRemovable(id);
        mapper.delete(id);
    }

    static BizException conflict(String message) { return new BizException(HttpStatus.CONFLICT, message); }
    static BizException invalid(String message) { return new BizException(HttpStatus.BAD_REQUEST, message); }
}
