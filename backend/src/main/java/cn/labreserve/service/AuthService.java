package cn.labreserve.service;

import cn.labreserve.common.exception.BizException;
import cn.labreserve.dto.UserRequests;
import cn.labreserve.entity.SysUser;
import cn.labreserve.mapper.UserMapper;
import cn.labreserve.vo.LoginResult;
import cn.labreserve.vo.UserView;
import com.baomidou.mybatisplus.core.toolkit.Wrappers;
import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;
import org.springframework.stereotype.Service;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.security.SecureRandom;
import java.time.Clock;
import java.time.Duration;
import java.time.LocalDateTime;
import java.util.Base64;

@Service
@RequiredArgsConstructor
public class AuthService {
    private static final Duration LIFETIME = Duration.ofHours(2);
    private final UserMapper users;
    private final BCryptPasswordEncoder encoder;
    private final Clock clock;
    private final SecureRandom random = new SecureRandom();

    public LoginResult login(UserRequests.Login request) {
        SysUser user = users.selectOne(Wrappers.<SysUser>lambdaQuery()
                .eq(SysUser::getUsername, request.getUsername()));
        if (user == null || !user.getEnabled() || request.getPassword().getBytes(StandardCharsets.UTF_8).length > 72
                || !encoder.matches(request.getPassword(), user.getPasswordHash())) {
            throw new BizException(HttpStatus.UNAUTHORIZED, "账号或密码错误，或账号已停用");
        }

        byte[] bytes = new byte[32];
        random.nextBytes(bytes);
        String token = Base64.getUrlEncoder().withoutPadding().encodeToString(bytes);
        // 防止校验密码期间管理员已经重置密码或停用账号。
        int changed = users.update(null, Wrappers.<SysUser>lambdaUpdate()
                .eq(SysUser::getId, user.getId()).eq(SysUser::getPasswordHash, user.getPasswordHash())
                .eq(SysUser::getRole, user.getRole()).eq(SysUser::getEnabled, true)
                .set(SysUser::getTokenHash, digest(token))
                .set(SysUser::getTokenExpiresAt, LocalDateTime.now(clock).plus(LIFETIME)));
        if (changed != 1) throw expired();
        return new LoginResult(token, LIFETIME.getSeconds(), UserView.from(user));
    }

    public SysUser authenticate(String header) {
        if (header == null || !header.matches("(?i:Bearer) [A-Za-z0-9_-]{43}")) throw expired();
        SysUser user = users.selectOne(Wrappers.<SysUser>lambdaQuery()
                .eq(SysUser::getTokenHash, digest(header.substring(7)))
                .eq(SysUser::getEnabled, true).gt(SysUser::getTokenExpiresAt, LocalDateTime.now(clock)));
        if (user == null) throw expired();
        return user;
    }

    public void logout(SysUser user) {
        users.update(null, Wrappers.<SysUser>lambdaUpdate().eq(SysUser::getId, user.getId())
                .eq(SysUser::getTokenHash, user.getTokenHash())
                .set(SysUser::getTokenHash, null).set(SysUser::getTokenExpiresAt, null));
    }

    private BizException expired() {
        return new BizException(HttpStatus.UNAUTHORIZED, "登录已失效，请重新登录");
    }

    private String digest(String token) {
        try {
            byte[] hash = MessageDigest.getInstance("SHA-256").digest(token.getBytes(StandardCharsets.US_ASCII));
            return Base64.getUrlEncoder().withoutPadding().encodeToString(hash);
        } catch (NoSuchAlgorithmException ex) {
            throw new IllegalStateException("SHA-256 unavailable", ex);
        }
    }
}
