package cn.labreserve.common.config;

import cn.labreserve.common.exception.BizException;
import cn.labreserve.entity.SysUser;
import cn.labreserve.service.AuthService;
import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Component;
import org.springframework.web.cors.CorsUtils;
import org.springframework.web.method.HandlerMethod;
import org.springframework.web.servlet.HandlerInterceptor;
import javax.servlet.http.HttpServletRequest;
import javax.servlet.http.HttpServletResponse;

@Component
@RequiredArgsConstructor
public class AuthInterceptor implements HandlerInterceptor {
    public static final String CURRENT_USER = "authenticatedUser";
    private final AuthService auth;

    @Override
    public boolean preHandle(HttpServletRequest request, HttpServletResponse response, Object handler) {
        if (CorsUtils.isPreFlightRequest(request)) return true;
        SysUser user = auth.authenticate(request.getHeader("Authorization"));
        if (handler instanceof HandlerMethod) {
            HandlerMethod method = (HandlerMethod) handler;
            RequireRole role = method.getMethodAnnotation(RequireRole.class);
            if (role == null) role = method.getBeanType().getAnnotation(RequireRole.class);
            if (role != null && role.value() != user.getRole()) {
                throw new BizException(HttpStatus.FORBIDDEN, role.value() == cn.labreserve.entity.Role.ADMIN
                        ? "需要管理员权限" : "需要学生身份");
            }
        }
        request.setAttribute(CURRENT_USER, user);
        return true;
    }
}
