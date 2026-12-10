package cn.labreserve.common.exception;

import cn.labreserve.common.result.R;
import lombok.extern.slf4j.Slf4j;
import org.springframework.dao.DuplicateKeyException;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.http.converter.HttpMessageNotReadableException;
import org.springframework.validation.BindException;
import org.springframework.web.HttpRequestMethodNotSupportedException;
import org.springframework.web.HttpMediaTypeNotSupportedException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;
import org.springframework.web.method.annotation.MethodArgumentTypeMismatchException;

import javax.validation.ConstraintViolationException;

@Slf4j
@RestControllerAdvice
public class GlobalExceptionHandler {
    private ResponseEntity<R<Void>> error(HttpStatus status, String message) {
        return ResponseEntity.status(status).body(R.error(status.value(), message));
    }

    @ExceptionHandler(BizException.class)
    public ResponseEntity<R<Void>> business(BizException ex) {
        return error(ex.getStatus(), ex.getMessage());
    }

    @ExceptionHandler({BindException.class, ConstraintViolationException.class,
            MethodArgumentTypeMismatchException.class, HttpMessageNotReadableException.class,
            org.springframework.web.bind.MissingServletRequestParameterException.class,
            org.springframework.web.multipart.support.MissingServletRequestPartException.class})
    public ResponseEntity<R<Void>> invalidInput() {
        return error(HttpStatus.BAD_REQUEST, "请求参数不符合要求，请检查字段和取值");
    }

    @ExceptionHandler(DuplicateKeyException.class)
    public ResponseEntity<R<Void>> duplicateKey() {
        return error(HttpStatus.CONFLICT, "记录的唯一标识已被使用");
    }

    @ExceptionHandler(org.springframework.web.multipart.MaxUploadSizeExceededException.class)
    public ResponseEntity<R<Void>> uploadTooLarge() {
        return error(HttpStatus.PAYLOAD_TOO_LARGE, "图片不能超过 5 MB");
    }

    @ExceptionHandler(HttpRequestMethodNotSupportedException.class)
    public ResponseEntity<R<Void>> method() {
        return error(HttpStatus.METHOD_NOT_ALLOWED, "请求方法不支持");
    }

    @ExceptionHandler(HttpMediaTypeNotSupportedException.class)
    public ResponseEntity<R<Void>> mediaType() {
        return error(HttpStatus.UNSUPPORTED_MEDIA_TYPE, "请求内容格式不支持");
    }

    @ExceptionHandler(Exception.class)
    public ResponseEntity<R<Void>> unexpected(Exception ex) {
        log.error("处理请求失败", ex);
        return error(HttpStatus.INTERNAL_SERVER_ERROR, "服务暂时无法处理请求");
    }
}
