package cn.labreserve.common.config;

import com.baomidou.mybatisplus.annotation.DbType;
import com.baomidou.mybatisplus.core.handlers.MetaObjectHandler;
import com.baomidou.mybatisplus.extension.plugins.MybatisPlusInterceptor;
import com.baomidou.mybatisplus.extension.plugins.inner.OptimisticLockerInnerInterceptor;
import com.baomidou.mybatisplus.extension.plugins.inner.PaginationInnerInterceptor;
import org.apache.ibatis.reflection.MetaObject;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;
import java.time.Clock;
import java.time.LocalDateTime;
import java.time.ZoneId;

@Configuration
public class BackendConfig {
    @Bean
    public Clock businessClock() {
        return Clock.system(ZoneId.of("Asia/Shanghai"));
    }

    @Bean
    public BCryptPasswordEncoder passwordEncoder() {
        return new BCryptPasswordEncoder();
    }

    @Bean
    public MybatisPlusInterceptor mybatisPlusInterceptor() {
        MybatisPlusInterceptor interceptor = new MybatisPlusInterceptor();
        interceptor.addInnerInterceptor(new OptimisticLockerInnerInterceptor());
        interceptor.addInnerInterceptor(new PaginationInnerInterceptor(DbType.MYSQL));
        return interceptor;
    }

    @Bean
    public MetaObjectHandler timestamps(Clock clock) {
        return new MetaObjectHandler() {
            public void insertFill(MetaObject meta) {
                LocalDateTime now = LocalDateTime.now(clock);
                strictInsertFill(meta, "createdAt", LocalDateTime.class, now);
                strictInsertFill(meta, "updatedAt", LocalDateTime.class, now);
            }

            public void updateFill(MetaObject meta) {
                setFieldValByName("updatedAt", LocalDateTime.now(clock), meta);
            }
        };
    }
}
