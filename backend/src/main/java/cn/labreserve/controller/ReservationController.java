package cn.labreserve.controller;

import cn.labreserve.common.config.*;
import cn.labreserve.common.result.R;
import cn.labreserve.dto.WorkflowRequests.*;
import cn.labreserve.entity.*;
import cn.labreserve.service.*;
import com.baomidou.mybatisplus.extension.plugins.pagination.Page;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.*;
import javax.validation.Valid;
import java.util.*;

@RestController
@RequestMapping("/api")
@RequiredArgsConstructor
public class ReservationController {
    private final ReservationService reservations;
    private final WorkflowRecords records;

    @PostMapping("/reservations") @RequireRole(Role.STUDENT)
    public R<List<Map<String,Object>>> create(@RequestAttribute(AuthInterceptor.CURRENT_USER) SysUser user,
            @Valid @RequestBody Booking booking) { return R.ok(reservations.create(user.getId(),booking)); }

    @GetMapping("/my/reservations") @RequireRole(Role.STUDENT)
    public R<Page<Map<String,Object>>> mine(@RequestAttribute(AuthInterceptor.CURRENT_USER) SysUser user,
            @RequestParam(required=false) BookingStatus status,@Valid BookingListing options) {
        return R.ok(records.page(false,user.getId(),status,options));
    }

    @GetMapping("/admin/reservations") @RequireRole(Role.ADMIN)
    public R<Page<Map<String,Object>>> list(@RequestParam(required=false) BookingStatus status,@Valid BookingListing options) {
        return R.ok(records.page(false,null,status,options));
    }

    @PostMapping("/admin/reservations/{id}/approve") @RequireRole(Role.ADMIN)
    public R<Map<String,Object>> approve(@RequestAttribute(AuthInterceptor.CURRENT_USER) SysUser user,
            @PathVariable String id,@Valid @RequestBody(required=false) Review input) {
        return R.ok(reservations.review(id,user.getId(),true,input==null ? null : input.getReviewNote()));
    }
    @PostMapping("/admin/reservations/{id}/reject") @RequireRole(Role.ADMIN)
    public R<Map<String,Object>> reject(@RequestAttribute(AuthInterceptor.CURRENT_USER) SysUser user,
            @PathVariable String id,@Valid @RequestBody(required=false) Review input) {
        return R.ok(reservations.review(id,user.getId(),false,input==null ? null : input.getReviewNote()));
    }
    @PostMapping("/reservations/{id}/cancel") @RequireRole(Role.STUDENT)
    public R<Map<String,Object>> cancel(@RequestAttribute(AuthInterceptor.CURRENT_USER) SysUser user,@PathVariable String id) {
        return R.ok(reservations.studentAction(id,user.getId(),false));
    }
    @PostMapping("/reservations/{id}/check-in") @RequireRole(Role.STUDENT)
    public R<Map<String,Object>> checkIn(@RequestAttribute(AuthInterceptor.CURRENT_USER) SysUser user,@PathVariable String id) {
        return R.ok(reservations.studentAction(id,user.getId(),true));
    }
}
