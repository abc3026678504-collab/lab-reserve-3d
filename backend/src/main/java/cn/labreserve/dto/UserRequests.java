package cn.labreserve.dto;

import cn.labreserve.entity.Role;
import lombok.Getter;
import lombok.Setter;
import javax.validation.constraints.*;

public final class UserRequests {
    private UserRequests() {}

    @Getter @Setter
    public static class Profile {
        @NotBlank @Pattern(regexp = "[A-Za-z0-9_.-]{1,64}")
        private String username;
        @NotBlank @Size(max = 80)
        private String name;
        @NotBlank @Size(max = 120)
        private String affiliation;
        @NotNull
        private Role role;
    }

    @Getter @Setter
    public static class Create extends Profile {
        @NotBlank @Size(min = 6, max = 72)
        private String password;
        @NotNull
        private Boolean enabled = true;
    }

    @Getter @Setter
    public static class Status {
        @NotNull
        private Boolean enabled;
    }

    @Getter @Setter
    public static class ResetPassword {
        @NotBlank @Size(min = 6, max = 72)
        private String password;
    }

    @Getter @Setter
    public static class Login {
        @NotBlank @Size(max = 64)
        private String username;
        @NotBlank @Size(max = 72)
        private String password;
    }
}
