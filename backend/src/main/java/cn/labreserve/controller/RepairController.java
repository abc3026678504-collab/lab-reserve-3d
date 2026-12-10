package cn.labreserve.controller;

import cn.labreserve.common.config.*;
import cn.labreserve.common.result.R;
import cn.labreserve.dto.WorkflowRequests.*;
import cn.labreserve.entity.*;
import cn.labreserve.service.*;
import com.baomidou.mybatisplus.extension.plugins.pagination.Page;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.multipart.MultipartFile;
import javax.validation.Valid;
import java.io.IOException;
import java.util.*;

@RestController
@RequestMapping("/api")
@RequiredArgsConstructor
public class RepairController {
    private final RepairService repairs;
    private final WorkflowRecords records;
    private final AttachmentService files;
    private final DashboardService dashboard;

    @PostMapping("/files/upload")
    public R<Map<String,String>> upload(@RequestParam("file") MultipartFile file) throws IOException {
        return R.ok(Collections.singletonMap("url",files.save(file)));
    }
    @PostMapping("/repairs") @RequireRole(Role.STUDENT)
    public R<Map<String,Object>> create(@RequestAttribute(AuthInterceptor.CURRENT_USER) SysUser user,
            @Valid @RequestBody Ticket input) { return R.ok(repairs.create(user.getId(),input)); }

    @GetMapping("/my/repairs") @RequireRole(Role.STUDENT)
    public R<Page<Map<String,Object>>> mine(@RequestAttribute(AuthInterceptor.CURRENT_USER) SysUser user,
            @RequestParam(required=false) TicketStatus status,@Valid TicketListing options) {
        return R.ok(records.page(true,user.getId(),status,options));
    }
    @GetMapping("/admin/repairs") @RequireRole(Role.ADMIN)
    public R<Page<Map<String,Object>>> list(@RequestParam(required=false) TicketStatus status,@Valid TicketListing options) {
        return R.ok(records.page(true,null,status,options));
    }
    @PostMapping("/admin/repairs/{id}/confirm") @RequireRole(Role.ADMIN)
    public R<Map<String,Object>> confirm(@RequestAttribute(AuthInterceptor.CURRENT_USER) SysUser user,@PathVariable String id,
            @Valid @RequestBody(required=false) Handling input) {
        return R.ok(repairs.handle(id,user.getId(),TicketStatus.IN_PROGRESS,input==null ? new Handling() : input));
    }
    @PostMapping("/admin/repairs/{id}/resolve") @RequireRole(Role.ADMIN)
    public R<Map<String,Object>> resolve(@RequestAttribute(AuthInterceptor.CURRENT_USER) SysUser user,@PathVariable String id,
            @Valid @RequestBody(required=false) Handling input) {
        return R.ok(repairs.handle(id,user.getId(),TicketStatus.RESOLVED,input==null ? new Handling() : input));
    }
    @PostMapping("/admin/repairs/{id}/close") @RequireRole(Role.ADMIN)
    public R<Map<String,Object>> close(@RequestAttribute(AuthInterceptor.CURRENT_USER) SysUser user,@PathVariable String id,
            @Valid @RequestBody(required=false) Handling input) {
        return R.ok(repairs.handle(id,user.getId(),TicketStatus.CLOSED,input==null ? new Handling() : input));
    }
    @GetMapping("/admin/dashboard/summary") @RequireRole(Role.ADMIN)
    public R<DashboardService.Summary> summary() { return R.ok(dashboard.summary()); }
}
