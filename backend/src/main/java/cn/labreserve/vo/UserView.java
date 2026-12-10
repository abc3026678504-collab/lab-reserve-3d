package cn.labreserve.vo;

import cn.labreserve.entity.Role;
import cn.labreserve.entity.SysUser;
import lombok.Value;

@Value
public class UserView {
    String id;
    String username;
    String name;
    String affiliation;
    Role role;
    boolean enabled;

    public static UserView from(SysUser user) {
        return new UserView(user.getId(), user.getUsername(), user.getName(),
                user.getAffiliation(), user.getRole(), user.getEnabled());
    }
}
