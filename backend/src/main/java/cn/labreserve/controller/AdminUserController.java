package cn.labreserve.controller;

import cn.labreserve.common.config.AuthInterceptor;
import cn.labreserve.common.config.RequireRole;
import cn.labreserve.common.result.R;
import cn.labreserve.dto.UserRequests;
import cn.labreserve.entity.Role;
import cn.labreserve.entity.SysUser;
import cn.labreserve.service.UserService;
import cn.labreserve.vo.UserView;
import com.baomidou.mybatisplus.core.metadata.IPage;
import lombok.RequiredArgsConstructor;
import org.springframework.validation.annotation.Validated;
import org.springframework.web.bind.annotation.*;
import javax.validation.Valid;
import javax.validation.constraints.Max;
import javax.validation.constraints.Min;
import javax.validation.constraints.Size;

@RestController
@RequestMapping("/api/admin/users")
@RequireRole(Role.ADMIN)
@RequiredArgsConstructor
@Validated
public class AdminUserController {
    private final UserService users;

    @GetMapping
    public R<IPage<UserView>> list(@RequestParam(defaultValue = "1") @Min(1) @Max(Integer.MAX_VALUE) long page,
                                   @RequestParam(defaultValue = "10") @Min(1) @Max(100) long size,
                                   @RequestParam(required = false) @Size(max = 120) String keyword,
                                   @RequestParam(required = false) Role role,
                                   @RequestParam(required = false) Boolean enabled) {
        return R.ok(users.list(page, size, keyword, role, enabled));
    }

    @PostMapping
    public R<UserView> create(@Valid @RequestBody UserRequests.Create input) {
        return R.ok(users.create(input));
    }

    @PutMapping("/{id}")
    public R<UserView> edit(@PathVariable String id, @Valid @RequestBody UserRequests.Profile input,
                            @RequestAttribute(AuthInterceptor.CURRENT_USER) SysUser actor) {
        return R.ok(users.edit(id, actor.getId(), input));
    }

    @PatchMapping("/{id}/status")
    public R<Void> status(@PathVariable String id, @Valid @RequestBody UserRequests.Status input,
                          @RequestAttribute(AuthInterceptor.CURRENT_USER) SysUser actor) {
        users.setEnabled(id, actor.getId(), input.getEnabled());
        return R.ok(null);
    }

    @PostMapping("/{id}/reset-password")
    public R<Void> reset(@PathVariable String id, @Valid @RequestBody UserRequests.ResetPassword input) {
        users.resetPassword(id, input.getPassword());
        return R.ok(null);
    }

    @DeleteMapping("/{id}")
    public R<Void> delete(@PathVariable String id, @RequestAttribute(AuthInterceptor.CURRENT_USER) SysUser actor) {
        users.delete(id, actor.getId());
        return R.ok(null);
    }
}
