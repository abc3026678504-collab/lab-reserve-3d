package cn.labreserve.vo;

import lombok.Value;

@Value
public class LoginResult {
    String token;
    long expiresIn;
    UserView user;
}
