package cn.labreserve.controller;

import cn.labreserve.common.config.AuthInterceptor;
import cn.labreserve.common.result.R;
import cn.labreserve.dto.UserRequests;
import cn.labreserve.entity.SysUser;
import cn.labreserve.service.AuthService;
import cn.labreserve.vo.LoginResult;
import cn.labreserve.vo.UserView;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.*;
import javax.validation.Valid;

@RestController
@RequestMapping("/api/auth")
@RequiredArgsConstructor
public class AuthController {
    private final AuthService auth;

    @PostMapping("/login")
    public R<LoginResult> login(@Valid @RequestBody UserRequests.Login input) {
        return R.ok(auth.login(input));
    }

    @GetMapping("/me")
    public R<UserView> me(@RequestAttribute(AuthInterceptor.CURRENT_USER) SysUser user) {
        return R.ok(UserView.from(user));
    }

    @PostMapping("/logout")
    public R<Void> logout(@RequestAttribute(AuthInterceptor.CURRENT_USER) SysUser user) {
        auth.logout(user);
        return R.ok(null);
    }
}
