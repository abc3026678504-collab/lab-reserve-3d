package cn.labreserve.common.result;

import lombok.Value;

@Value
public class R<T> {
    int code;
    String message;
    T data;

    public static <T> R<T> ok(T data) {
        return new R<>(0, "成功", data);
    }

    public static R<Void> error(int code, String message) {
        return new R<>(code, message, null);
    }
}
