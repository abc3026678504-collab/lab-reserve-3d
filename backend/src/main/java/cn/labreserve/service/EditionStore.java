package cn.labreserve.service;

import cn.labreserve.common.exception.BizException;
import cn.labreserve.dto.LayoutEdition;
import cn.labreserve.dto.LayoutEdition.Room;
import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Repository;
import java.util.List;

@Repository
@RequiredArgsConstructor
public class EditionStore {
    private final JdbcTemplate jdbc;
    private final ObjectMapper json;

    public LayoutEdition read(String id, boolean lock) {
        String sql = "SELECT revision,published_json,draft_json FROM lab_layout_edition WHERE laboratory_id=?" +
                (lock ? " FOR UPDATE" : "");
        List<LayoutEdition> rows = jdbc.query(sql, (rs, i) -> {
            LayoutEdition edition = new LayoutEdition();
            edition.setRevision(rs.getInt("revision"));
            edition.setPublished(decode(rs.getString("published_json")));
            edition.setDraft(decode(rs.getString("draft_json")));
            return edition;
        }, id);
        if (rows.isEmpty()) throw new BizException(HttpStatus.NOT_FOUND, "实验室不存在");
        return rows.get(0);
    }

    public void save(LayoutEdition edition) {
        String id = edition.getPublished().getLayout().getLaboratoryId();
        int changed = jdbc.update("UPDATE lab_layout_edition SET revision=revision+1,published_json=?,draft_json=? " +
                        "WHERE laboratory_id=? AND revision=?", encode(edition.getPublished()),
                encode(edition.getDraft()), id, edition.getRevision());
        if (changed != 1) throw stale();
        edition.setRevision(edition.getRevision() + 1);
    }

    public static BizException stale() {
        return new BizException(HttpStatus.CONFLICT, "布局版本已更新，请刷新后重新编辑");
    }

    private Room decode(String value) {
        try {
            return value == null ? null : json.readValue(value, Room.class);
        } catch (JsonProcessingException ex) {
            throw new IllegalStateException("数据库布局无法读取", ex);
        }
    }

    private String encode(Room room) {
        try {
            return room == null ? null : json.writeValueAsString(room);
        } catch (JsonProcessingException ex) {
            throw new IllegalStateException("布局无法序列化", ex);
        }
    }
}
