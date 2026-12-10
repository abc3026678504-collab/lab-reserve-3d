package cn.labreserve.service;

import cn.labreserve.common.exception.BizException;
import cn.labreserve.dto.UserRequests;
import cn.labreserve.entity.Role;
import cn.labreserve.entity.SysUser;
import cn.labreserve.mapper.UserMapper;
import cn.labreserve.vo.UserView;
import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.baomidou.mybatisplus.core.conditions.update.LambdaUpdateWrapper;
import com.baomidou.mybatisplus.core.metadata.IPage;
import com.baomidou.mybatisplus.core.toolkit.Wrappers;
import com.baomidou.mybatisplus.extension.plugins.pagination.Page;
import lombok.RequiredArgsConstructor;
import org.springframework.dao.DuplicateKeyException;
import org.springframework.http.HttpStatus;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.util.StringUtils;
import java.nio.charset.StandardCharsets;

@Service
@RequiredArgsConstructor
public class UserService {
    private final UserMapper users;
    private final BCryptPasswordEncoder encoder;

    public IPage<UserView> list(long page, long size, String keyword, Role role, Boolean enabled) {
        LambdaQueryWrapper<SysUser> query = Wrappers.<SysUser>lambdaQuery()
                .select(SysUser::getId, SysUser::getUsername, SysUser::getName, SysUser::getAffiliation,
                        SysUser::getRole, SysUser::getEnabled)
                .eq(role != null, SysUser::getRole, role).eq(enabled != null, SysUser::getEnabled, enabled);
        if (StringUtils.hasText(keyword)) {
            String term = keyword.trim();
            query.and(part -> part.like(SysUser::getUsername, term).or().like(SysUser::getName, term)
                    .or().like(SysUser::getAffiliation, term));
        }
        query.orderByDesc(SysUser::getCreatedAt).orderByAsc(SysUser::getId);
        return users.selectPage(new Page<>(page, size), query).convert(UserView::from);
    }

    public UserView create(UserRequests.Create input) {
        SysUser user = new SysUser();
        user.setUsername(input.getUsername());
        user.setName(input.getName().trim());
        user.setAffiliation(input.getAffiliation().trim());
        user.setRole(input.getRole());
        user.setEnabled(input.getEnabled());
        user.setPasswordHash(hashPassword(input.getPassword()));
        try {
            users.insert(user);
        } catch (DuplicateKeyException ex) {
            throw new BizException(HttpStatus.CONFLICT, "用户名已被使用");
        }
        return UserView.from(user);
    }

    @Transactional
    public UserView edit(String id, String actor, UserRequests.Profile input) {
        SysUser user = lockUser(id);
        LambdaUpdateWrapper<SysUser> update = forUser(id)
                .set(SysUser::getUsername, input.getUsername()).set(SysUser::getName, input.getName().trim())
                .set(SysUser::getAffiliation, input.getAffiliation().trim()).set(SysUser::getRole, input.getRole());
        if (user.getRole() != input.getRole()) {
            protectSelf(user.getId(), actor);
            revoke(update);
        }
        try {
            users.update(null, update);
        } catch (DuplicateKeyException ex) {
            throw new BizException(HttpStatus.CONFLICT, "用户名已被使用");
        }
        return UserView.from(users.selectById(id));
    }

    @Transactional
    public void setEnabled(String id, String actor, boolean enabled) {
        SysUser user = lockUser(id);
        LambdaUpdateWrapper<SysUser> update = forUser(id).set(SysUser::getEnabled, enabled);
        if (!enabled) {
            protectSelf(user.getId(), actor);
            revoke(update);
        }
        users.update(null, update);
    }

    @Transactional
    public void resetPassword(String id, String password) {
        lockUser(id);
        LambdaUpdateWrapper<SysUser> update = forUser(id).set(SysUser::getPasswordHash, hashPassword(password));
        revoke(update);
        users.update(null, update);
    }

    @Transactional
    public void delete(String id, String actor) {
        SysUser user = lockUser(id);
        protectSelf(user.getId(), actor);
        users.deleteById(user.getId());
    }

    private SysUser lockUser(String id) {
        SysUser user = users.selectOne(Wrappers.<SysUser>lambdaQuery().eq(SysUser::getId, id).last("FOR UPDATE"));
        if (user == null) throw missing();
        return user;
    }

    private LambdaUpdateWrapper<SysUser> forUser(String id) {
        return Wrappers.<SysUser>lambdaUpdate().eq(SysUser::getId, id);
    }

    private void revoke(LambdaUpdateWrapper<SysUser> update) {
        update.set(SysUser::getTokenHash, null).set(SysUser::getTokenExpiresAt, null);
    }

    private String hashPassword(String password) {
        if (password.getBytes(StandardCharsets.UTF_8).length > 72) {
            throw new BizException(HttpStatus.BAD_REQUEST, "密码的 UTF-8 长度不能超过 72 字节");
        }
        return encoder.encode(password);
    }

    private void protectSelf(String id, String actor) {
        if (id.equalsIgnoreCase(actor)) throw new BizException(HttpStatus.CONFLICT, "不能撤销当前账号的管理员权限");
    }

    private BizException missing() {
        return new BizException(HttpStatus.NOT_FOUND, "用户不存在");
    }
}
