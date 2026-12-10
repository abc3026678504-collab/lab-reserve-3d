package cn.labreserve.service;

import cn.labreserve.dto.DeviceData;
import cn.labreserve.dto.LayoutEdition;
import cn.labreserve.dto.LayoutEdition.*;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ObjectNode;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Isolation;
import org.springframework.transaction.annotation.Transactional;
import java.util.*;
import java.util.function.Function;
import java.util.stream.Collectors;
import static cn.labreserve.service.DeviceCatalog.*;

@Service
@RequiredArgsConstructor
@Transactional(isolation = Isolation.READ_COMMITTED)
public class LayoutService {
    private final EditionStore editions;
    private final DeviceCatalog catalog;
    private final ObjectMapper json;

    public LayoutEdition edition(String id) {
        return editions.read(id, false);
    }

    public Room published(String id) {
        Room room = edition(id).getPublished();
        room.getDevices().removeIf(d -> room.getStored().contains(d.getId()));
        room.getStored().clear();
        return room;
    }

    public int save(String id, Save request) {
        LayoutEdition edition = editions.read(id, true);
        if (edition.getRevision() != request.getRevision()) throw EditionStore.stale();
        Room current = edition.getPublished();
        Room next = request.getRoom();
        validateLayout(current.getLayout(), next.getLayout());
        Map<String, DeviceData> live = index(current);
        Set<String> seen = new TreeSet<>(String.CASE_INSENSITIVE_ORDER);
        Set<String> codes = new TreeSet<>(String.CASE_INSENSITIVE_ORDER);
        Set<String> stored = new HashSet<>(next.getStored());
        Set<String> objectIds = next.getLayout().getItems().stream().map(Item::getId).collect(Collectors.toSet());
        for (DeviceData d : next.getDevices()) {
            if (d.getId() == null || !seen.add(d.getId()) || !objectIds.add(d.getId())) throw invalid("布局物件标识缺失或重复");
            if (!codes.add(d.getCode().trim())) throw conflict("设备编号已被使用");
            DeviceData before = live.get(d.getId());
            // 维修和启停通过设备业务入口处理，布局编辑不能覆盖设备运行状态。
            if (before != null) {
                if (!before.getCode().equals(d.getCode())) throw invalid("请通过设备台账编辑设备编号");
                d.setStatus(before.getStatus());
                d.setStatusNote(before.getStatusNote());
            } else {
                d.setStatus(DeviceData.Status.AVAILABLE);
                d.setStatusNote(null);
                catalog.checkIdentity(d, true);
            }
            d.setStored(stored.contains(d.getId()));
            catalog.validate(d, next.getLayout());
            if (d.isStored() && before != null && !before.isStored()) catalog.checkRemovable(d.getId());
        }
        if (!seen.containsAll(live.keySet())) throw invalid("布局不能移除台账设备，请使用收纳操作");
        if (stored.size() != next.getStored().size() ||
                next.getDevices().stream().filter(DeviceData::isStored).count() != stored.size()) {
            throw invalid("收纳列表含未知或重复设备");
        }
        if (request.getPublish()) {
            for (DeviceData d : next.getDevices()) {
                DeviceData old = live.get(d.getId());
                if (!d.equals(old)) catalog.write(d, old == null);
            }
            edition.setPublished(next);
            edition.setDraft(null);
        } else {
            edition.setDraft(next);
        }
        editions.save(edition);
        return edition.getRevision();
    }

    private void validateLayout(Layout fixed, Layout next) {
        if (!fixed.getLaboratoryId().equals(next.getLaboratoryId()) || !fixed.getWidth().equals(next.getWidth()) ||
                !fixed.getDepth().equals(next.getDepth()) || !fixed.getWindows().equals(next.getWindows()) ||
                !fixed.getDoorZ().equals(next.getDoorZ())) throw invalid("实验室边界与门窗应使用预设值");
        Set<String> ids = new HashSet<>();
        for (Item item : next.getItems()) {
            if (!ids.add(item.getId()) || !inside(item.getX(), item.getZ(), fixed) ||
                    !finite(item.getRotationY()) || !finite(item.getW()) || !finite(item.getD())) {
                throw invalid("家具标识重复或位置尺寸无效");
            }
        }
    }

    private boolean finite(Double value) { return value == null || Double.isFinite(value); }

    private Map<String, DeviceData> index(Room room) {
        return room.getDevices().stream().collect(Collectors.toMap(DeviceData::getId, Function.identity()));
    }

    public DeviceData create(DeviceData device) {
        LayoutEdition edition = editions.read(device.getLaboratoryId(), true);
        if (device.getId() == null) device.setId(UUID.randomUUID().toString());
        catalog.validate(device, edition.getPublished().getLayout());
        catalog.checkIdentity(device, true);
        if (edition.getDraft() != null && edition.getDraft().getDevices().stream().anyMatch(d ->
                d.getId().equalsIgnoreCase(device.getId()) || d.getCode().equalsIgnoreCase(device.getCode()))) {
            throw conflict("设备编号或标识与草稿冲突");
        }
        catalog.write(device, true);
        syncCatalog(edition, null, device);
        return device;
    }

    public DeviceData edit(String id, DeviceData device) {
        DeviceData existing = catalog.require(id);
        LayoutEdition edition = editions.read(existing.getLaboratoryId(), true);
        existing = catalog.require(id);
        if (device.getId() != null && !device.getId().equals(existing.getId())) throw invalid("设备标识不一致");
        device.setId(existing.getId());
        catalog.validate(device, edition.getPublished().getLayout());
        catalog.checkIdentity(device, false);
        if (device.isStored() && !existing.isStored()) catalog.checkRemovable(id);
        if (edition.getDraft() != null && edition.getDraft().getDevices().stream().anyMatch(d ->
                !d.getId().equals(device.getId()) && d.getCode().equalsIgnoreCase(device.getCode()))) {
            throw conflict("设备编号与草稿冲突");
        }
        catalog.write(device, false);
        syncCatalog(edition, existing, device);
        return device;
    }

    public DeviceData status(String id, DeviceData.StatusChange input) {
        LayoutEdition edition = editions.read(catalog.require(id).getLaboratoryId(), true);
        DeviceData previous = catalog.require(id);
        DeviceData device = json.convertValue(previous, DeviceData.class);
        device.setStatus(input.getStatus());
        device.setStatusNote(input.getStatusNote());
        catalog.validate(device, edition.getPublished().getLayout());
        catalog.write(device, false);
        syncCatalog(edition, previous, device);
        return device;
    }

    public void delete(String id) {
        LayoutEdition edition = editions.read(catalog.require(id).getLaboratoryId(), true);
        DeviceData previous = catalog.require(id);
        catalog.delete(previous.getId());
        syncCatalog(edition, previous, null);
    }

    private void syncCatalog(LayoutEdition edition, DeviceData old, DeviceData next) {
        replace(edition.getPublished(), old, next);
        Room draft = edition.getDraft();
        if (draft != null) {
            DeviceData merged = next;
            if (old != null && next != null) {
                // 只将台账实际修改的字段合入当前草稿，保留管理员未发布的位置和其他编辑。
                ObjectNode original = json.valueToTree(old);
                ObjectNode updated = json.valueToTree(next);
                ObjectNode work = json.valueToTree(index(draft).get(old.getId()));
                updated.fields().forEachRemaining(f -> {
                    if (!f.getValue().equals(original.get(f.getKey()))) work.set(f.getKey(), f.getValue());
                });
                merged = json.convertValue(work, DeviceData.class);
            }
            replace(draft, old, merged);
        }
        editions.save(edition);
    }

    private void replace(Room room, DeviceData old, DeviceData next) {
        if (old != null) {
            room.getDevices().removeIf(d -> d.getId().equals(old.getId()));
            room.getStored().remove(old.getId());
        }
        if (next != null) {
            room.getDevices().add(next);
            if (next.isStored()) room.getStored().add(next.getId());
        }
    }
}
