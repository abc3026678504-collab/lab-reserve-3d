package cn.labreserve.mapper;

import cn.labreserve.dto.DeviceData.Specification;
import com.fasterxml.jackson.databind.JavaType;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.apache.ibatis.type.BaseTypeHandler;
import org.apache.ibatis.type.JdbcType;

import java.io.IOException;
import java.sql.*;
import java.util.List;

public abstract class JsonListHandler<T> extends BaseTypeHandler<List<T>> {
    private static final ObjectMapper JSON = new ObjectMapper();
    private final JavaType type;

    protected JsonListHandler(Class<T> itemType) {
        type = JSON.getTypeFactory().constructCollectionType(List.class, itemType);
    }

    public void setNonNullParameter(PreparedStatement ps, int i, List<T> value, JdbcType jdbcType) throws SQLException {
        try {
            ps.setString(i, JSON.writeValueAsString(value));
        } catch (IOException ex) {
            throw new SQLException("无法序列化设备资料", ex);
        }
    }

    private List<T> parse(String json) throws SQLException {
        try {
            return JSON.readValue(json, type);
        } catch (IOException ex) {
            throw new SQLException("无法读取设备资料", ex);
        }
    }

    public List<T> getNullableResult(ResultSet rs, String name) throws SQLException { return parse(rs.getString(name)); }
    public List<T> getNullableResult(ResultSet rs, int index) throws SQLException { return parse(rs.getString(index)); }
    public List<T> getNullableResult(CallableStatement cs, int index) throws SQLException { return parse(cs.getString(index)); }

    public static class Specifications extends JsonListHandler<Specification> {
        public Specifications() { super(Specification.class); }
    }
    public static class Instructions extends JsonListHandler<String> {
        public Instructions() { super(String.class); }
    }
}
