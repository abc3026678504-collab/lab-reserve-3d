package cn.labreserve.controller;

import cn.labreserve.common.config.RequireRole;
import cn.labreserve.common.result.R;
import cn.labreserve.dto.DeviceData;
import cn.labreserve.dto.LayoutEdition;
import cn.labreserve.entity.Role;
import cn.labreserve.service.DeviceCatalog;
import cn.labreserve.service.LayoutService;
import com.baomidou.mybatisplus.core.metadata.IPage;
import lombok.RequiredArgsConstructor;
import org.springframework.validation.annotation.Validated;
import org.springframework.web.bind.annotation.*;
import javax.validation.Valid;
import javax.validation.constraints.*;

@Validated
@RestController
@RequestMapping("/api/admin")
@RequireRole(Role.ADMIN)
@RequiredArgsConstructor
public class AdminLabController {
    private final DeviceCatalog devices;
    private final LayoutService layouts;

    @GetMapping("/devices")
    public R<IPage<DeviceData>> list(@RequestParam(defaultValue = "1") @Min(1) @Max(Integer.MAX_VALUE) long page,
            @RequestParam(defaultValue = "10") @Min(1) @Max(100) long size,
            @RequestParam(required = false) String laboratoryId, @RequestParam(required = false) DeviceData.Status status,
            @RequestParam(required = false) @Size(max = 120) String keyword) {
        return R.ok(devices.page(page, size, laboratoryId, status, keyword));
    }

    @PostMapping("/devices")
    public R<DeviceData> create(@Valid @RequestBody DeviceData device) { return R.ok(layouts.create(device)); }

    @PutMapping("/devices/{id}")
    public R<DeviceData> edit(@PathVariable String id, @Valid @RequestBody DeviceData device) {
        return R.ok(layouts.edit(id, device));
    }

    @PatchMapping("/devices/{id}/status")
    public R<DeviceData> status(@PathVariable String id, @Valid @RequestBody DeviceData.StatusChange change) {
        return R.ok(layouts.status(id, change));
    }

    @DeleteMapping("/devices/{id}")
    public R<Void> delete(@PathVariable String id) {
        layouts.delete(id);
        return R.ok(null);
    }

    @GetMapping("/laboratories/{id}/edition")
    public R<LayoutEdition> edition(@PathVariable String id) { return R.ok(layouts.edition(id)); }

    @PutMapping("/laboratories/{id}/edition")
    public R<Integer> save(@PathVariable String id, @Valid @RequestBody LayoutEdition.Save input) {
        return R.ok(layouts.save(id, input));
    }
}
